"""Create a new private two-arm editor scene. No physical hardware or simulation start."""

import argparse
import json
from pathlib import Path
from uuid import UUID, uuid4

from cloud.client import api

ROOT = Path(__file__).resolve().parents[1]


def manifest():
    return json.loads((ROOT / "cloud/scene.json").read_text())


def create(workspace, name, request=api):
    data = manifest()
    png = (ROOT / "scene/assets/procedural__ice__0_material__img.png").read_bytes()
    env = request(
        "environments",
        {
            "name": name,
            "description": "SO-101 Air Hockey League. Two virtual players with mirrored cameras.",
            "workspace_uuid": str(workspace),
            "visibility": "private",
        },
    )
    uid = str(UUID(env["uuid"]))
    if env.get("visibility") != "private" or env["workspace_uuid"] != str(workspace):
        raise RuntimeError("Unexpected destination")
    print("New private scene:", env.get("slug", uid), flush=True)
    ids = {}
    for obj in data["twins"]:
        obj["environment_uuid"] = uid
        if obj.get("attach_to_twin_uuid"):
            obj["attach_to_twin_uuid"] = ids[obj["attach_to_twin_uuid"]]
        angles = obj.pop("joint_states", None)
        created = request("twins", obj)
        if created["environment_uuid"] != uid:
            raise RuntimeError("Unexpected twin environment")
        twin = str(UUID(created["uuid"]))
        ids[obj["name"]] = twin
        if angles:
            request(
                "twins/" + twin + "/joint_states",
                {
                    "joint_states": {k: {"position": v} for k, v in angles.items()},
                    "as_home_position": True,
                },
                method="PUT",
            )
            verify = request("twins/" + twin)
            if verify["joint_states"] != angles:
                raise ValueError("Check joint home positions")
    boundary = uuid4().hex
    payload = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="rink.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
        + png
        + f"\r\n--{boundary}--\r\n".encode()
    )
    base = "environments/" + uid
    texture = request(
        base + "/primitive-textures",
        payload,
        content_type="multipart/form-data; boundary=" + boundary,
    )["attachment_id"]
    for item in data["primitives"]:
        if item.get("attach_to"):
            item["attach_to"]["twin_uuid"] = ids[item["attach_to"]["twin_uuid"]]
        if item["id"] == "ice":
            item["parameters"]["texture"]["attachment_id"] = texture
    result = request(
        base + "/procedural-primitives/bulk",
        {"procedural_primitives": data["primitives"]},
    )
    if len(result["procedural_primitives"]) != len(data["primitives"]):
        raise RuntimeError("Incomplete rink")
    return {"environment": uid, "twins": ids}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=UUID)
    parser.add_argument("--name", default="SO-101 Air Hockey League")
    parser.add_argument(
        "--create",
        action="store_true",
        required=True,
        help="Create new private resources in this workspace",
    )
    args = parser.parse_args()
    print(json.dumps(create(args.workspace, args.name), indent=2))
