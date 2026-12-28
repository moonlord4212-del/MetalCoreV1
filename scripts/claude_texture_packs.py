"""Import the approved Claude resource and tool PNG packs without modifying image bytes."""
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RESOURCE_ARCHIVE_PATH = ROOT / "assets/texture_packs/arcon_all_textures.zip"
TOOL_ARCHIVE_PATH = ROOT / "assets/texture_packs/arcon_tools_16.zip"
DUST_ARCHIVE_PATH = ROOT / "assets/texture_packs/arcon_DUST_ONLY_metal99_mineral24.zip"

EXPECTED_ARCHIVE_HASHES = {
    "resources": "4d4f6b72d0f951ee0950e3bd64996115ebf3fc13204f638ca5a69a783009c1b3",
    "tools": "06877d8af3e4169258dfe89f5ed0778a7c7675603f6b01024e74ef3c6441e996",
}
EXPECTED_DUST_ARCHIVE_SHA256 = "97d56524a78a8d3481a25d30f119a81936ab05babcd3858ee62cddcc17fd2b88"

RESOURCE_LAYOUT = {
    "ingots": ("item", "_ingot", (16, 16)),
    "nuggets": ("item", "_nugget", (16, 16)),
    "raw": ("item", None, (16, 16)),
    "ores": ("block", "_ore", (16, 16)),
    "blocks": ("block", "_block", (32, 32)),
    "dust": ("item", "_dust", (16, 16)),
}
TOOL_TYPES = ("sword", "pickaxe", "axe", "shovel", "hoe")
EXPECTED_MATERIAL_COUNT = 89


def _sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def _validate_png(payload, member_name, expected_size):
    try:
        with Image.open(io.BytesIO(payload)) as image:
            if image.format != "PNG":
                raise ValueError("not a PNG image")
            image.verify()
        with Image.open(io.BytesIO(payload)) as image:
            if image.size != expected_size:
                raise ValueError(
                    f"expected {expected_size[0]}x{expected_size[1]}, "
                    f"got {image.width}x{image.height}"
                )
            return image.width, image.height
    except Exception as exc:
        raise ValueError(f"Invalid Claude texture {member_name}: {exc}") from exc


def _archive_sha256(path):
    if not path.is_file():
        raise FileNotFoundError(f"Missing approved Claude texture archive: {path}")
    return _sha256(path.read_bytes())


def apply_claude_texture_packs(
    resource_archive,
    tool_archive,
    output_root,
    catalogue_ids,
    expected_archive_hashes=None,
    expected_material_count=EXPECTED_MATERIAL_COUNT,
    dust_archive=None,
    expected_dust_archive_sha256=None,
    mineral_catalogue_ids=None,
    expected_metal_dust_count=99,
    expected_mineral_dust_count=24,
):
    """Overlay all approved pack PNGs after procedural generation and emit a hash manifest."""
    resource_archive = Path(resource_archive)
    tool_archive = Path(tool_archive)
    output_root = Path(output_root)
    catalogue_ids = set(catalogue_ids)

    archive_hashes = {
        "resources": _archive_sha256(resource_archive),
        "tools": _archive_sha256(tool_archive),
    }
    if expected_archive_hashes:
        for key, expected in expected_archive_hashes.items():
            if archive_hashes.get(key) != expected:
                raise ValueError(
                    f"Claude {key} archive SHA-256 mismatch: "
                    f"expected {expected}, got {archive_hashes.get(key)}"
                )

    pending = []
    resource_ids_by_category = {}
    resource_png_count = 0
    with zipfile.ZipFile(resource_archive) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"Corrupt Claude resource archive member: {bad_member}")
        members = [info for info in archive.infolist() if not info.is_dir()]
        if any(not info.filename.lower().endswith(".png") for info in members):
            raise ValueError("Claude resource archive contains a non-PNG file")
        expected_pngs = expected_material_count * len(RESOURCE_LAYOUT)
        if len(members) != expected_pngs:
            raise ValueError(f"Expected {expected_pngs} resource PNGs, found {len(members)}")

        seen_names = set()
        for info in members:
            if info.filename in seen_names:
                raise ValueError(f"Duplicate resource archive path: {info.filename}")
            seen_names.add(info.filename)
            parts = PurePosixPath(info.filename).parts
            if len(parts) != 2 or parts[0] not in RESOURCE_LAYOUT:
                raise ValueError(f"Unexpected resource archive path: {info.filename}")
            category, filename = parts
            stem = filename[:-4]
            target_folder, suffix, dimensions = RESOURCE_LAYOUT[category]
            if category == "raw":
                if not stem.startswith("raw_"):
                    raise ValueError(f"Unexpected raw texture name: {info.filename}")
                material_id = stem[4:]
                target_name = f"raw_{material_id}_chunk.png"
            else:
                if not stem.endswith(suffix):
                    raise ValueError(f"Unexpected {category} texture name: {info.filename}")
                material_id = stem[:-len(suffix)]
                target_name = f"{material_id}{suffix}.png"
            if not re.fullmatch(r"[a-z0-9_]+", material_id):
                raise ValueError(f"Invalid material ID in archive path: {info.filename}")

            payload = archive.read(info)
            width, height = _validate_png(payload, info.filename, dimensions)
            destination = (
                f"assets/metalcore/textures/{target_folder}/{target_name}"
            )
            pending.append({
                "archive": "resources",
                "source_path": info.filename,
                "destination": destination,
                "payload": payload,
                "sha256": _sha256(payload),
                "width": width,
                "height": height,
            })
            resource_ids_by_category.setdefault(category, set()).add(material_id)
            resource_png_count += 1

    category_sets = list(resource_ids_by_category.values())
    if set(resource_ids_by_category) != set(RESOURCE_LAYOUT):
        raise ValueError("Claude resource archive is missing one or more texture categories")
    if any(len(ids) != expected_material_count for ids in category_sets):
        counts = {key: len(value) for key, value in resource_ids_by_category.items()}
        raise ValueError(f"Incomplete Claude resource material sets: {counts}")
    first_set = category_sets[0]
    if any(ids != first_set for ids in category_sets[1:]):
        raise ValueError("Claude resource categories do not contain the same material IDs")

    tool_ids_by_type = {}
    tool_png_count = 0
    with zipfile.ZipFile(tool_archive) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"Corrupt Claude tool archive member: {bad_member}")
        members = [info for info in archive.infolist() if not info.is_dir()]
        if any(not info.filename.lower().endswith(".png") for info in members):
            raise ValueError("Claude tool archive contains a non-PNG file")
        expected_pngs = expected_material_count * len(TOOL_TYPES)
        if len(members) != expected_pngs:
            raise ValueError(f"Expected {expected_pngs} tool PNGs, found {len(members)}")

        seen_names = set()
        for info in members:
            if info.filename in seen_names:
                raise ValueError(f"Duplicate tool archive path: {info.filename}")
            seen_names.add(info.filename)
            parts = PurePosixPath(info.filename).parts
            if len(parts) != 1:
                raise ValueError(f"Unexpected tool archive path: {info.filename}")
            stem = parts[0][:-4]
            matched_tool = next(
                (tool for tool in TOOL_TYPES if stem.endswith("_" + tool)), None
            )
            if matched_tool is None:
                raise ValueError(f"Unexpected tool texture name: {info.filename}")
            material_id = stem[:-(len(matched_tool) + 1)]
            if not re.fullmatch(r"[a-z0-9_]+", material_id):
                raise ValueError(f"Invalid material ID in tool archive path: {info.filename}")

            payload = archive.read(info)
            width, height = _validate_png(payload, info.filename, (16, 16))
            destination = (
                f"assets/metalcore/textures/item/{material_id}_{matched_tool}.png"
            )
            pending.append({
                "archive": "tools",
                "source_path": info.filename,
                "destination": destination,
                "payload": payload,
                "sha256": _sha256(payload),
                "width": width,
                "height": height,
            })
            tool_ids_by_type.setdefault(matched_tool, set()).add(material_id)
            tool_png_count += 1

    if set(tool_ids_by_type) != set(TOOL_TYPES):
        raise ValueError("Claude tool archive is missing one or more tool types")
    if any(len(ids) != expected_material_count for ids in tool_ids_by_type.values()):
        counts = {key: len(value) for key, value in tool_ids_by_type.items()}
        raise ValueError(f"Incomplete Claude tool material sets: {counts}")
    tool_id_sets = list(tool_ids_by_type.values())
    if any(ids != first_set for ids in tool_id_sets):
        raise ValueError("Claude tool categories do not contain the same material IDs")

    if any(ids != first_set for ids in tool_id_sets):
        raise ValueError("Claude tool categories do not contain the same material IDs")

    dust_png_count = 0
    dust_archive_hash = None
    dust_metal_ids = set()
    dust_mineral_ids = set()
    superseded_resource_dust_pngs = 0
    if dust_archive is not None:
        dust_archive = Path(dust_archive)
        dust_archive_hash = _archive_sha256(dust_archive)
        if expected_dust_archive_sha256 and dust_archive_hash != expected_dust_archive_sha256:
            raise ValueError(
                "Claude dust archive SHA-256 mismatch: "
                f"expected {expected_dust_archive_sha256}, got {dust_archive_hash}"
            )
        with zipfile.ZipFile(dust_archive) as archive:
            bad_member = archive.testzip()
            if bad_member:
                raise ValueError(f"Corrupt Claude dust archive member: {bad_member}")
            members = [info for info in archive.infolist() if not info.is_dir()]
            expected_pngs = expected_metal_dust_count + expected_mineral_dust_count
            if len(members) != expected_pngs:
                raise ValueError(f"Expected {expected_pngs} dust PNGs, found {len(members)}")
            seen_names = set()
            for info in members:
                if info.filename in seen_names:
                    raise ValueError(f"Duplicate dust archive path: {info.filename}")
                seen_names.add(info.filename)
                parts = PurePosixPath(info.filename).parts
                if len(parts) != 2 or parts[0] not in ("metal", "mineral") or not parts[1].endswith("_dust.png"):
                    raise ValueError(f"Unexpected dust archive path: {info.filename}")
                material_id = parts[1][:-len("_dust.png")]
                if not re.fullmatch(r"[a-z0-9_]+", material_id):
                    raise ValueError(f"Invalid material ID in dust archive path: {info.filename}")
                payload = archive.read(info)
                width, height = _validate_png(payload, info.filename, (16, 16))
                destination = f"assets/metalcore/textures/item/{material_id}_dust.png"
                # The dedicated 99-metal/24-mineral dust pack supersedes the
                # legacy dust sprites embedded in the 89-material resource pack.
                pending = [entry for entry in pending if entry["destination"] != destination]
                pending.append({
                    "archive": "dust",
                    "source_path": info.filename,
                    "destination": destination,
                    "payload": payload,
                    "sha256": _sha256(payload),
                    "width": width,
                    "height": height,
                })
                if parts[0] == "metal":
                    dust_metal_ids.add(material_id)
                else:
                    dust_mineral_ids.add(material_id)
                dust_png_count += 1
        if len(dust_metal_ids) != expected_metal_dust_count:
            raise ValueError(f"Expected {expected_metal_dust_count} metal dust IDs, found {len(dust_metal_ids)}")
        if len(dust_mineral_ids) != expected_mineral_dust_count:
            raise ValueError(f"Expected {expected_mineral_dust_count} mineral dust IDs, found {len(dust_mineral_ids)}")
        unknown = sorted(dust_metal_ids - catalogue_ids)
        if unknown:
            raise ValueError(f"Dust archive contains metals absent from catalogue: {unknown}")
        # A newer catalogue may contain metals not yet present in the approved archive.
        # Their procedural dust textures remain in place as a safe fallback.
        if mineral_catalogue_ids is not None and dust_mineral_ids != set(mineral_catalogue_ids):
            missing = sorted(set(mineral_catalogue_ids) - dust_mineral_ids)
            unknown = sorted(dust_mineral_ids - set(mineral_catalogue_ids))
            raise ValueError(f"Dust archive mineral IDs do not match catalogue; missing={missing}, unknown={unknown}")
        superseded_resource_dust_pngs = len(
            resource_ids_by_category.get("dust", set()) & dust_metal_ids
        )

    destinations = [entry["destination"] for entry in pending]
    if len(destinations) != len(set(destinations)):
        raise ValueError("Claude texture packs map multiple source PNGs to one destination")

    # All archive checks finish before any generated resource is overwritten.
    for entry in pending:
        destination = output_root / entry["destination"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(entry["payload"])

    material_ids = sorted(first_set)
    active_ids = sorted(first_set & catalogue_ids)
    archive_only_ids = sorted(first_set - catalogue_ids)
    catalogue_ids_without_archive = sorted(catalogue_ids - first_set)
    source_archives = {
        "resources": {
            "path": "assets/texture_packs/arcon_all_textures.zip",
            "sha256": archive_hashes["resources"],
            "png_count": resource_png_count,
            "superseded_pngs": superseded_resource_dust_pngs,
        },
        "tools": {
            "path": "assets/texture_packs/arcon_tools_16.zip",
            "sha256": archive_hashes["tools"],
            "png_count": tool_png_count,
        },
    }
    if dust_archive is not None:
        source_archives["dust"] = {
            "path": "assets/texture_packs/arcon_DUST_ONLY_metal99_mineral24.zip",
            "sha256": dust_archive_hash,
            "png_count": dust_png_count,
            "metal_ids": sorted(dust_metal_ids),
            "mineral_ids": sorted(dust_mineral_ids),
        }
    uncovered = [
        "plate item icons (neither archive contains plate PNGs)",
        "crystal item icons (neither archive contains crystal PNGs)",
    ]
    manifest_entries = [
        {key: value for key, value in entry.items() if key != "payload"}
        for entry in sorted(pending, key=lambda item: item["destination"])
    ]
    manifest = {
        "schema_version": 2,
        "resource_pngs": resource_png_count,
        "tool_pngs": tool_png_count,
        "dust_pngs": dust_png_count,
        "superseded_resource_dust_pngs": superseded_resource_dust_pngs,
        "dust_metal_ids": sorted(dust_metal_ids),
        "catalogue_ids_without_dust_archive": sorted(catalogue_ids - dust_metal_ids),
        "dust_archive_only_ids": sorted(dust_metal_ids - catalogue_ids),
        "dust_mineral_ids": sorted(dust_mineral_ids),
        "copied_pngs": len(pending),
        "material_ids": material_ids,
        "active_material_ids": active_ids,
        "archive_only_ids": archive_only_ids,
        "catalogue_ids_without_archive": catalogue_ids_without_archive,
        "uncovered_texture_families": uncovered,
        "source_archives": source_archives,
        "entries": manifest_entries,
    }
    manifest_path = (
        output_root / "data/metalcore/catalog/claude_texture_manifest.json"
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        key: value for key, value in manifest.items() if key != "entries"
    }


if __name__ == "__main__":
    report = apply_claude_texture_packs(
        RESOURCE_ARCHIVE_PATH,
        TOOL_ARCHIVE_PATH,
        ROOT / "build/generated/resources/catalog",
        set(),
        expected_archive_hashes=EXPECTED_ARCHIVE_HASHES,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
