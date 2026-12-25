"""Overlay approved Claude armor PNGs onto generated Arcon armor resources."""
from pathlib import PurePosixPath
import io
import zipfile

from PIL import Image


SLOTS = ("helmet", "chestplate", "leggings", "boots")
LAYERS = (1, 2)
ARCHIVE_PATH = "assets/claude_armor/Arcon-0.4.9-Claude-Armor-Overlay.zip"


def apply_claude_armor(archive_path, output_root, metal_ids):
    """Copy complete matching armor sets byte-for-byte; leave unmatched sets untouched."""
    metal_ids = set(metal_ids)
    with zipfile.ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"Corrupt Claude armor archive member: {bad_member}")

        files = {
            str(PurePosixPath(info.filename)): info
            for info in archive.infolist()
            if not info.is_dir()
        }
        archive_ids = set()
        for path in files:
            parts = PurePosixPath(path).parts
            if len(parts) == 4 and parts[0:2] == ("assets", "claude_armor"):
                if parts[2] == "items" and parts[3].endswith(".png"):
                    archive_ids.add(parts[3][:-4].rsplit("_", 1)[0])
                elif parts[2] == "armor" and parts[3].endswith(".png"):
                    archive_ids.add(parts[3][:-4].rsplit("_layer_", 1)[0])

        copied = []
        skipped_incomplete = []
        for metal_id in sorted(metal_ids & archive_ids):
            expected = []
            expected.extend(
                (f"assets/claude_armor/items/{metal_id}_{slot}.png", (16, 16))
                for slot in SLOTS
            )
            expected.extend(
                (f"assets/claude_armor/armor/{metal_id}_layer_{layer}.png", (64, 32))
                for layer in LAYERS
            )
            if any(path not in files for path, _ in expected):
                skipped_incomplete.append(metal_id)
                continue

            payloads = []
            for path, dimensions in expected:
                payload = archive.read(files[path])
                try:
                    with Image.open(io.BytesIO(payload)) as image:
                        image.verify()
                    with Image.open(io.BytesIO(payload)) as image:
                        if image.size != dimensions:
                            raise ValueError(
                                f"{path}: expected {dimensions[0]}x{dimensions[1]}, "
                                f"got {image.width}x{image.height}"
                            )
                except Exception as exc:
                    raise ValueError(f"Invalid Claude armor image {path}: {exc}") from exc
                payloads.append((path, payload))

            for source_path, payload in payloads:
                parts = PurePosixPath(source_path).parts
                if parts[2] == "items":
                    destination = (
                        output_root / "assets/metalcore/textures/item" / parts[3]
                    )
                else:
                    destination = (
                        output_root / "assets/metalcore/textures/models/armor" / parts[3]
                    )
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(payload)
                copied.append(destination)

    return {
        "matched_sets": len(copied) // 6,
        "copied_pngs": len(copied),
        "archive_only_ids": sorted(archive_ids - metal_ids),
        "catalogue_ids_without_archive_set": sorted(metal_ids - archive_ids),
        "incomplete_ids": skipped_incomplete,
    }
