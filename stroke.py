"""SO-101 gripper-frame geometry for the optional out-and-back stroke."""

import numpy as np

PAIR = ("shoulder_lift", "elbow_flex")
CHAIN = [
    "shoulder_pan",
    "shoulder_lift",
    "elbow_flex",
    "wrist_flex",
    "wrist_roll",
    "gripper_frame_joint",
]


def rpy_matrix(r, p, y):
    cr, sr, cp, sp, cy, sy = (
        np.cos(r),
        np.sin(r),
        np.cos(p),
        np.sin(p),
        np.cos(y),
        np.sin(y),
    )
    return np.array(
        [
            [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr],
        ]
    )


def axis_matrix(axis, theta):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(theta) * K + (1 - np.cos(theta)) * K @ K


# Joint origin, roll/pitch/yaw and local axis. SI units, SO-101 new calibration.
POSES = {
    "gripper_frame_joint": (
        [-0.0079, -0.000218121, -0.0981274],
        [0.0, 3.14159, 0.0],
        [0.0, 0.0, 0.0],
    ),
    "wrist_roll": (
        [5.55112e-17, -0.0611, 0.0181],
        [1.5708, 0.0486795, 3.14159],
        [0.0, 0.0, 1.0],
    ),
    "wrist_flex": (
        [-0.1349, 0.0052, 3.62355e-17],
        [4.02456e-15, 8.67362e-16, -1.5708],
        [0.0, 0.0, 1.0],
    ),
    "elbow_flex": (
        [-0.11257, -0.028, 1.73763e-16],
        [-3.63608e-16, 8.74301e-16, 1.5708],
        [0.0, 0.0, 1.0],
    ),
    "shoulder_lift": (
        [-0.0303992, -0.0182778, -0.0542],
        [-1.5708, -1.5708, 0.0],
        [0.0, 0.0, 1.0],
    ),
    "shoulder_pan": (
        [0.0388353, -8.97657e-09, 0.0624],
        [3.14159, 4.18253e-17, -3.14159],
        [0.0, 0.0, 1.0],
    ),
}
JOINTS = {}
for joint, (xyz, rpy, axis) in POSES.items():
    origin = np.eye(4)
    origin[:3, :3] = rpy_matrix(*rpy)
    origin[:3, 3] = xyz
    JOINTS[joint] = (origin, axis)


def fk(q):
    """q: dict of degrees for the 5 arm joints. Returns 4x4 pose of gripper_frame_link in base_link."""
    T = np.eye(4)
    for name in CHAIN:
        origin, axis = JOINTS[name]
        T = T @ origin
        if name in q and axis is not None:
            R = np.eye(4)
            R[:3, :3] = axis_matrix(axis, np.deg2rad(q[name]))
            T = T @ R
    return T


def reach(q):
    p = fk(q)[:3, 3]
    return np.array([np.hypot(p[0], p[1]) * 1000, p[2] * 1000])  # radial mm, height mm


def line(q0, pair, stroke):
    """Joint offsets (degrees) of the pair that move the tool `stroke` mm outward at the same height."""
    base, x = reach(q0), np.zeros(2)

    def f(v):
        q = dict(q0)
        for n, d in zip(pair, v):
            q[n] += d
        return reach(q) - base - [stroke, 0]

    for _ in range(8):
        e = f(x)
        J = np.stack([(f(x + np.eye(2)[i] * 0.01) - e) / 0.01 for i in range(2)], 1)
        x = x - np.linalg.solve(J, e)
    return x


def offsets(pose):
    from players import CFG

    delta = line(pose, PAIR, CFG["stroke"])
    if not np.isfinite(delta).all() or np.max(np.abs(delta)) > 12:
        raise ValueError("Stroke outside the tested joint envelope")
    for r in np.linspace(0, 1, 11):
        mid = {
            **pose,
            **{
                name: pose[name] + float(r * dx)
                for name, dx in zip(PAIR, delta, strict=True)
            },
        }
        step = reach(mid) - reach(pose)
        if (
            not np.isfinite(step).all()
            or abs(step[1]) > 1.0
            or abs(step[0] - r * CFG["stroke"]) > 1.0
        ):
            raise ValueError("Predicted stroke changes tool height or reach too far")
    return dict(zip(PAIR, map(float, delta), strict=True))
