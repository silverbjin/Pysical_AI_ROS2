#!/usr/bin/env python3
"""Stage only the two R13 MoveIt packages from an official pinned source archive.
No network, installation, patch application, build, or ROS execution here.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile

PIN = "1ade0e9dcf50dbbbc3a984b995c786cf12736235"
ROOT = "moveit2-" + PIN
# Independent GitHub Git Trees API lookup at PIN, not archive-derived hashes.
EXPECTED = {
    "move_group": ("9ae303f54748e0bfad722b1a540c06b60b4a50cf", 49),
    "planning": ("78e1ce3f1552e0f183d11e9233cbc1dd3992c72f", 140),
}
MAX_BYTES = 32 * 1024 * 1024


def object_hash(kind, data):
    return hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).digest()


def tree_hash(path):
    entries = []
    for item in path.iterdir():
        name = item.name.encode("utf-8")
        if item.is_symlink():
            raise ValueError("symlink: " + str(item))
        if item.is_dir():
            mode, digest, key = b"40000", tree_hash(item), name + b"/"
        elif item.is_file():
            mode = b"100755" if item.stat().st_mode & 0o111 else b"100644"
            digest, key = object_hash("blob", item.read_bytes()), name
        else:
            raise ValueError("unsupported entry: " + str(item))
        entries.append((key, mode + b" " + name + b"\0" + digest))
    return object_hash("tree", b"".join(data for _, data in sorted(entries)))


def stage(archive, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if not output.parent.is_dir():
        raise ValueError("output parent must exist")
    seen = set()
    counts = dict.fromkeys(EXPECTED, 0)
    total = 0
    with tempfile.TemporaryDirectory(prefix=".ch06-source-", dir=output.parent) as temp:
        root = Path(temp) / "source"
        root.mkdir()
        for name in EXPECTED:
            (root / "moveit_ros" / name).mkdir(parents=True)
        with tarfile.open(archive, "r:gz") as tf:
            for member in tf:
                parts = PurePosixPath(member.name).parts
                if len(parts) < 3 or parts[:2] != (ROOT, "moveit_ros") or parts[2] not in EXPECTED:
                    continue
                if member.name.startswith("/") or ".." in parts or "\\" in member.name:
                    raise ValueError("unsafe member path")
                rel = Path(*parts[1:])
                target = root / rel
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                if not member.isfile() or rel in seen or len(parts) < 4:
                    raise ValueError("unsupported/duplicate member: " + member.name)
                seen.add(rel)
                package = parts[2]
                counts[package] += 1
                total += member.size
                if counts[package] > EXPECTED[package][1] or total > MAX_BYTES:
                    raise ValueError("archive exceeds expected scope")
                target.parent.mkdir(parents=True, exist_ok=True)
                with tf.extractfile(member) as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                target.chmod(0o755 if member.mode & 0o111 else 0o644)
        actual = {}
        for name, (expected, count) in EXPECTED.items():
            actual[name] = tree_hash(root / "moveit_ros" / name).hex()
            if actual[name] != expected or counts[name] != count:
                raise ValueError(f"tree mismatch {name}: {actual[name]} files={counts[name]}")
        receipt = dict(status="EXACT_UPSTREAM_TWO_PACKAGE_SOURCE", upstream=PIN,
                       archive_sha256=hashlib.file_digest(archive.open("rb"), "sha256").hexdigest(),
                       trees=actual, files=counts, patch_applied=False,
                       build="NOT_RUN", owner_wsl2="NOT_RUN")
        (root / "source_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        root.rename(output)
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(stage(a.archive, a.output), indent=2))


if __name__ == "__main__":
    main()
