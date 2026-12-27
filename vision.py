"""Rink registration and overhead color tracking. No camera access at import."""

import json

import cv2
import numpy as np

from players import L, W


def check_corners(points):
    p = np.asarray(points, np.float32)
    if (
        p.shape != (4, 2)
        or not np.isfinite(p).all()
        or not cv2.isContourConvex(p)
        or cv2.contourArea(p) < 0.15 * 1280 * 720
        or (p < -3).any()
        or (p > [1282, 722]).any()
        or max(p[0, 0], p[1, 0]) >= min(p[2, 0], p[3, 0])
        or max(p[0, 1], p[3, 1]) >= min(p[1, 1], p[2, 1])
    ):
        raise ValueError(
            "Mark the four inside corners in TL, BL, BR, TR order with the robot at left"
        )


RINK = np.float32([[0, 0], [0, W], [L, W], [L, 0]])


def markings(image):
    """Soft mask of the orange rink markings, used to align views precisely."""
    mask = cv2.inRange(
        cv2.cvtColor(image, cv2.COLOR_BGR2HSV), (9, 110, 80), (19, 255, 255)
    )
    return cv2.GaussianBlur(mask, (0, 0), 3).astype(np.float32) / 255


# ---------------------------------------------------------------- vision


class View:
    """Pixel <-> rink mapping, found from a reference photo with known rink corners."""

    def __init__(self, frame, folder):
        ref = cv2.imread(str(folder / "ref.jpg"))
        corners = np.float32(
            json.loads((folder / "ref.json").read_text())["corners"]
        )  # TL BL BR TR
        if ref is None or ref.shape != frame.shape or frame.shape != (720, 1280, 3):
            raise ValueError(
                "A 1280x720 reference and matching camera frame are required"
            )
        check_corners(corners)
        sift = cv2.SIFT_create(4000)
        ka, da = sift.detectAndCompute(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), None)
        kb, db = sift.detectAndCompute(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), None)
        if da is None or db is None or len(db) < 2:
            raise RuntimeError("Not enough rink features")
        pairs = cv2.BFMatcher().knnMatch(da, db, k=2)
        good = [m for m, n in pairs if m.distance < 0.75 * n.distance]
        if len(good) < 30:
            raise RuntimeError(f"Rink not recognised ({len(good)} matches)")
        src = np.float32([ka[m.queryIdx].pt for m in good])
        dst = np.float32([kb[m.trainIdx].pt for m in good])
        H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
        self.inliers = int(inl.sum()) if inl is not None else 0
        if H is None or self.inliers < 25:
            raise RuntimeError(f"Rink not recognised ({self.inliers} inliers)")
        self.corners = cv2.perspectiveTransform(corners[None], H)[0]
        # Feature matching is good to about ten pixels. Align the printed markings for the rest.
        rough = cv2.getPerspectiveTransform(self.corners, RINK)
        want = markings(
            cv2.warpPerspective(ref, cv2.getPerspectiveTransform(corners, RINK), (L, W))
        )
        have = markings(cv2.warpPerspective(frame, rough, (L, W)))
        clear = np.zeros((W, L), np.uint8)
        clear[:, 190:] = 255  # the arm covers the markings at the robot's end
        self.match, fine = cv2.findTransformECC(
            want,
            have,
            np.eye(3, dtype=np.float32),
            cv2.MOTION_HOMOGRAPHY,
            (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6),
            clear,
            5,
        )
        if (
            not self.match >= 0.7
        ):  # 0.86-0.99 with the whole table in view, about 0.8 with a corner outside the picture
            raise RuntimeError(f"Rink markings do not line up ({self.match:.2f})")
        self.corners = cv2.perspectiveTransform(
            RINK[None], np.linalg.inv(rough) @ fine.astype(np.float64)
        )[0]
        if (
            not cv2.isContourConvex(self.corners)
            or cv2.contourArea(self.corners) < 0.15 * frame.shape[0] * frame.shape[1]
        ):
            raise RuntimeError("Rink registration implausible")
        check_corners(self.corners)
        self.M = cv2.getPerspectiveTransform(self.corners, RINK)
        self.Minv = np.linalg.inv(self.M)
        h, w = frame.shape[:2]
        self.disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        self.rink = np.zeros((h // 2, w // 2), np.uint8)
        cv2.fillConvexPoly(self.rink, np.int32(self.corners / 2), 255)
        zone = self.to_image(
            [[-25, -15], [-25, W + 15], [0.45 * L, W + 15], [0.45 * L, -15]]
        )
        self.zone = np.zeros_like(self.rink)
        cv2.fillConvexPoly(self.zone, np.int32(zone / 2), 255)

    def to_rink(self, pts):
        return cv2.perspectiveTransform(np.float32(pts)[None], self.M)[0]

    def to_image(self, pts):
        return cv2.perspectiveTransform(np.float32(pts)[None], self.Minv)[0]

    def hsv(self, frame):
        return cv2.cvtColor(frame[::2, ::2], cv2.COLOR_BGR2HSV)

    def puck(self, hsv, arm=None, radius=35.0):
        """Yellow puck -> (x, y) in rink units, or None.

        The lamp colour drifts, and then the puck's hue touches that of the orange
        markings. So take every saturated yellow-orange region, erase thin lines and
        rings, drop blobs too small to be the puck (printed dots), and of the rest keep
        the most saturated one. The arm's plastic and its shadow also look yellow under
        warm light but are much paler than the puck, most of all near the robot's end.
        `arm` = (pivot, striker centre): anything lying on the gripper is not the puck.
        A flickering lamp paints yellow stripes on the white table. They are paler than
        the puck and narrower than it, so the blob must also be as wide as a puck.
        """
        # First only the strongly saturated pixels: lamp stripes are paler, and in the
        # wide mask they join the puck into one blob of the wrong shape and size.
        for floor in (185, 115):
            found = self.blob(hsv, floor, arm, radius)
            if found:
                return found
        return None

    def blob(self, hsv, floor, arm, radius):
        mask = cv2.inRange(hsv, (18, floor, 50), (36, 255, 255)) & self.rink
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.disk)
        n, labels, stats, cen = cv2.connectedComponentsWithStats(mask)
        best = None
        for i in range(1, n):
            x0, y0, w, h, area = stats[i]
            if area < 200:
                continue
            q = self.to_rink([cen[i] * 2])[0]
            # Puck diameter in pixels of this half-size picture, at this place: the camera gets moved.
            a, b = self.to_image([[q[0], q[1] - radius], [q[0], q[1] + radius]])
            size = float(np.hypot(*(b - a))) / 2
            if not 0.2 <= area / (np.pi * size * size / 4) <= 1.6:
                continue
            _, sat, val, _ = cv2.mean(
                hsv[y0 : y0 + h, x0 : x0 + w],
                (labels[y0 : y0 + h, x0 : x0 + w] == i).astype(np.uint8),
            )
            if arm is not None:
                pivot, tip = arm
                axis = tip - pivot
                length = float(np.linalg.norm(axis))
                along = float((q - pivot) @ axis) / length
                across = (
                    abs(float((q - pivot) @ np.array([-axis[1], axis[0]]))) / length
                )
                if along < length + 25 and across < 65:
                    continue
            # Narrow side of the blob against the puck diameter at this place of the picture.
            m = (labels[y0 : y0 + h, x0 : x0 + w] == i).astype(np.uint8)
            narrow = min(cv2.minAreaRect(cv2.findNonZero(m))[1])
            if not 0.7 <= narrow / size <= 1.4:
                continue
            # A hand is as yellow as the puck in this light, but darker and paler.
            if (
                q[0] > 40
                and val >= 95
                and sat >= (205 if q[0] < 220 else 185)
                and (best is None or area > best[0])
            ):
                best = area, float(q[0]), float(q[1])
        return best and best[1:]

    def striker(self, hsv, r):
        """Centre of the red striker in rink units, or None.

        The gripper hides most of the striker, so fit a circle of known radius to
        whatever part of the red outline shows.
        """
        mask = cv2.inRange(hsv, (0, 120, 50), (8, 255, 255)) | cv2.inRange(
            hsv, (168, 120, 50), (180, 255, 255)
        )
        mask &= self.zone & self.rink
        contours = [
            c
            for c in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
            if cv2.contourArea(c) > 40
        ]
        if not contours:
            return None
        p = self.to_rink(np.vstack(contours)[:, 0, :] * 2.0)
        if not 30 <= len(p) <= 2400:
            return None
        g = np.arange(-75, 76, 3)
        cx, cy = np.meshgrid(p[:, 0].mean() + g, p[:, 1].mean() + g)
        dist = np.hypot(p[:, 0][:, None, None] - cx, p[:, 1][:, None, None] - cy)
        score = (abs(dist - r) < 2.5).sum(0) - 0.5 * (dist > r + 5).sum(0)
        i = np.unravel_index(np.argmax(score), score.shape)
        return (float(cx[i]), float(cy[i])) if score[i] > 15 else None
