"""Reassemble and verify the numbered full-bundle GitHub Release assets."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


def assemble(parts_dir: Path) -> Path:
    checksums_path = parts_dir / "SHA256SUMS.txt"
    if not checksums_path.is_file():
        raise FileNotFoundError(f"Download {checksums_path.name} into {parts_dir}")

    checksums = dict(
        line.strip().split("  ", 1)[::-1]
        for line in checksums_path.read_text(encoding="ascii").splitlines()
        if line.strip()
    )
    archive_name = "MovieRecommender_Friend.tar"
    parts = sorted(parts_dir.glob(f"{archive_name}.part[0-9][0-9]"))
    if not parts or len(parts) != len(checksums) - 1:
        raise ValueError("Download every numbered part and SHA256SUMS.txt first")
    if [p.name for p in parts] != [f"{archive_name}.part{i:02d}" for i in range(1, len(parts) + 1)]:
        raise ValueError("The numbered parts are incomplete")

    output = parts_dir / archive_name
    if output.exists():
        raise FileExistsError(f"Move the existing {output.name} before reassembling")

    full_digest = hashlib.sha256()
    try:
        with output.open("wb") as target:
            for part in parts:
                part_digest = hashlib.sha256()
                with part.open("rb") as source:
                    for chunk in iter(lambda: source.read(8 * 1024 * 1024), b""):
                        part_digest.update(chunk)
                        full_digest.update(chunk)
                        target.write(chunk)
                if part_digest.hexdigest() != checksums[part.name]:
                    raise ValueError(f"Checksum mismatch: {part.name}")
                print(f"Verified {part.name}", flush=True)
        if full_digest.hexdigest() != checksums[archive_name]:
            raise ValueError("Full archive checksum mismatch")
    except Exception:
        output.unlink(missing_ok=True)
        raise

    print(f"Verified complete archive: {output}")
    print(f'Extract it with: tar -xf "{output}" -C "{parts_dir}"')
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts_dir", type=Path, help="Folder containing all release downloads")
    assemble(parser.parse_args().parts_dir)
