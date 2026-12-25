#!/usr/bin/env python3
"""Read-only inventory and integrity check for the Claude armor ZIP intake."""
import argparse
import io
import sys
import zipfile
from collections import Counter
from pathlib import PurePosixPath

from PIL import Image


def inspect_archive(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"Corrupt ZIP member: {bad_member}")
        png_members = [
            info for info in archive.infolist()
            if not info.is_dir() and PurePosixPath(info.filename).suffix.lower() == ".png"
        ]
        if not png_members:
            raise ValueError("Archive contains no PNG files")

        dimensions = Counter()
        for info in png_members:
            try:
                payload = archive.read(info)
                with Image.open(io.BytesIO(payload)) as image:
                    image.verify()
                with Image.open(io.BytesIO(payload)) as image:
                    dimensions[image.size] += 1
            except Exception as exc:
                raise ValueError(f"Invalid PNG {info.filename}: {exc}") from exc

        return {
            "png_count": len(png_members),
            "dimensions": dict(sorted(dimensions.items())),
            "png_paths": [info.filename for info in png_members],
            "member_count": len(archive.infolist()),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    args = parser.parse_args()
    try:
        result = inspect_archive(args.archive)
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        print(f"Armor archive inspection failed: {exc}", file=sys.stderr)
        return 1

    print(f"Archive members: {result['member_count']}")
    print(f"PNG files decoded: {result['png_count']}")
    for size, count in result["dimensions"].items():
        print(f"PNG dimensions {size[0]}x{size[1]}: {count}")
    print("PNG paths:")
    for path in result["png_paths"]:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
