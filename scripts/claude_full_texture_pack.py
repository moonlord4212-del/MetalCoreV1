"""Validate and overlay the complete Arcon 0.5.3 metallurgy texture pack."""
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_PATH = ROOT / "assets/texture_packs/arcon_metallurgy_full (1).zip"
EXPECTED_SHA256 = "5fbc12b63462ba99e184b17cde5c9292b63a602c70be20f2ba79f3bdc91ae39b"

TOOLS = ("sword", "pickaxe", "axe", "shovel", "hoe")
ARMOR_ITEMS = ("boots", "leggings", "chestplate", "helmet")
MATERIAL_ITEMS = ("ingot", "nugget", "dust")


def _sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def _validate_png(payload, source_path, expected_size):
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
        raise ValueError(f"Invalid full-pack texture {source_path}: {exc}") from exc


def _expected_files(metal_ids, mineral_ids, crystal_ids):
    expected = {}

    def add(source, destination, size, family, material_id):
        if source in expected:
            raise ValueError(f"Duplicate expected source path: {source}")
        expected[source] = {
            "destination": destination,
            "size": size,
            "family": family,
            "material_id": material_id,
        }

    for ident in sorted(metal_ids):
        if not re.fullmatch(r"[a-z0-9_]+", ident):
            raise ValueError(f"Invalid metal ID: {ident}")
        for suffix in MATERIAL_ITEMS:
            add(
                f"item/{ident}_{suffix}.png",
                f"assets/metalcore/textures/item/{ident}_{suffix}.png",
                (16, 16),
                "metal",
                ident,
            )
        add(
            f"item/raw_{ident}.png",
            f"assets/metalcore/textures/item/raw_{ident}_chunk.png",
            (16, 16),
            "metal",
            ident,
        )
        add(
            f"block/{ident}_ore.png",
            f"assets/metalcore/textures/block/{ident}_ore.png",
            (16, 16),
            "metal",
            ident,
        )
        add(
            f"block/{ident}_block.png",
            f"assets/metalcore/textures/block/{ident}_block.png",
            (32, 32),
            "metal",
            ident,
        )
        for kind in TOOLS + ARMOR_ITEMS:
            add(
                f"item/{ident}_{kind}.png",
                f"assets/metalcore/textures/item/{ident}_{kind}.png",
                (16, 16),
                "metal",
                ident,
            )
        for layer in (1, 2):
            add(
                f"models/armor/{ident}_layer_{layer}.png",
                f"assets/metalcore/textures/models/armor/{ident}_layer_{layer}.png",
                (64, 32),
                "metal",
                ident,
            )

    for ident in sorted(mineral_ids):
        if not re.fullmatch(r"[a-z0-9_]+", ident):
            raise ValueError(f"Invalid mineral ID: {ident}")
        add(
            f"block/{ident}_ore.png",
            f"assets/metalcore/textures/block/{ident}_ore.png",
            (16, 16),
            "mineral",
            ident,
        )
        add(
            f"item/{ident}_dust.png",
            f"assets/metalcore/textures/item/{ident}_dust.png",
            (16, 16),
            "mineral",
            ident,
        )

    for ident in sorted(crystal_ids):
        if not re.fullmatch(r"[a-z0-9_]+", ident):
            raise ValueError(f"Invalid crystal ID: {ident}")
        add(
            f"block/{ident}_ore.png",
            f"assets/metalcore/textures/block/{ident}_ore.png",
            (16, 16),
            "crystal",
            ident,
        )
        # Claude's source uses the bare crystal ID; Arcon's registry item is <id>_crystal.
        add(
            f"item/{ident}.png",
            f"assets/metalcore/textures/item/{ident}_crystal.png",
            (32, 32),
            "crystal",
            ident,
        )

    return expected


def apply_full_texture_pack(
    archive_path,
    output_root,
    metal_ids,
    mineral_ids,
    crystal_ids,
    expected_sha256=None,
):
    """Validate the complete pack before writing any texture; preserve source PNG bytes."""
    archive_path = Path(archive_path)
    output_root = Path(output_root)
    metal_ids = set(metal_ids)
    mineral_ids = set(mineral_ids)
    crystal_ids = set(crystal_ids)

    if not archive_path.is_file():
        raise FileNotFoundError(f"Missing full Claude texture pack: {archive_path}")
    archive_bytes = archive_path.read_bytes()
    archive_hash = _sha256(archive_bytes)
    if expected_sha256 and archive_hash != expected_sha256:
        raise ValueError(
            f"Full texture archive SHA-256 mismatch: expected {expected_sha256}, "
            f"got {archive_hash}"
        )

    expected = _expected_files(metal_ids, mineral_ids, crystal_ids)
    pending = []
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"Corrupt full texture archive member: {bad_member}")

        members = [info for info in archive.infolist() if not info.is_dir()]
        names = [info.filename for info in members]
        if len(names) != len(set(names)):
            raise ValueError("Full texture archive contains duplicate paths")
        if any(not name.endswith(".png") for name in names):
            raise ValueError("Full texture archive contains a non-PNG file")

        actual = set(names)
        expected_names = set(expected)
        missing = expected_names - actual
        unexpected = sorted(actual - expected_names)
        expected_by_id = {}
        for source_path, spec in expected.items():
            expected_by_id.setdefault(spec["material_id"], set()).add(source_path)
        missing_ids = set()
        partial_missing = {}
        for ident, paths in expected_by_id.items():
            absent = paths & missing
            if absent == paths:
                missing_ids.add(ident)
            elif absent:
                partial_missing[ident] = sorted(absent)
        if partial_missing or unexpected:
            raise ValueError(
                "Full texture archive path set mismatch; "
                f"partial_missing={partial_missing}, unexpected={unexpected[:20]}"
            )
        # Complete material sets absent from this older approved archive use the
        # procedural textures generated earlier in the pipeline.
        active_expected = {
            source_path for source_path, spec in expected.items()
            if spec["material_id"] not in missing_ids
        }
        if actual != active_expected:
            raise ValueError("Full texture archive contains an unexpected or incomplete material set")

        for info in members:
            source_path = info.filename
            canonical = str(PurePosixPath(source_path))
            if canonical != source_path or ".." in PurePosixPath(source_path).parts:
                raise ValueError(f"Unsafe full texture archive path: {source_path}")
            spec = expected[source_path]
            payload = archive.read(info)
            width, height = _validate_png(payload, source_path, spec["size"])
            pending.append({
                "source_path": source_path,
                "destination": spec["destination"],
                "family": spec["family"],
                "material_id": spec["material_id"],
                "payload": payload,
                "sha256": _sha256(payload),
                "width": width,
                "height": height,
            })

    destinations = [entry["destination"] for entry in pending]
    if len(destinations) != len(set(destinations)):
        raise ValueError("Full texture archive maps multiple files to one destination")

    # All archive, roster, path, and image checks finish before any generated resource is overwritten.
    for entry in pending:
        destination = output_root / entry["destination"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(entry["payload"])

    counts = {
        family: sum(1 for entry in pending if entry["family"] == family)
        for family in ("metal", "mineral", "crystal")
    }
    copied_ids = {
        family: {entry["material_id"] for entry in pending if entry["family"] == family}
        for family in ("metal", "mineral", "crystal")
    }
    manifest_entries = [
        {key: value for key, value in entry.items() if key not in ("payload", "family")}
        for entry in sorted(pending, key=lambda item: item["destination"])
    ]
    manifest = {
        "schema_version": 1,
        "source_archive": "assets/texture_packs/arcon_metallurgy_full (1).zip",
        "source_sha256": archive_hash,
        "source_pngs": len(pending),
        "copied_pngs": len(pending),
        "metal_ids": sorted(metal_ids),
        "metal_ids_without_archive": sorted(metal_ids - copied_ids["metal"]),
        "mineral_ids_without_archive": sorted(mineral_ids - copied_ids["mineral"]),
        "crystal_ids_without_archive": sorted(crystal_ids - copied_ids["crystal"]),
        "mineral_ids": sorted(mineral_ids),
        "crystal_ids": sorted(crystal_ids),
        "family_png_counts": counts,
        "crystal_item_source_mapping": "item/<id>.png -> assets/metalcore/textures/item/<id>_crystal.png",
        "raw_metal_source_mapping": "item/raw_<id>.png -> assets/metalcore/textures/item/raw_<id>_chunk.png",
        "alloys_and_pressed_metal_sheets_included": False,
        "entries": manifest_entries,
    }
    manifest_path = output_root / "data/metalcore/catalog/claude_full_texture_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "archive_sha256": archive_hash,
        "source_pngs": len(pending),
        "copied_pngs": len(pending),
        "metal_pngs": counts["metal"],
        "mineral_pngs": counts["mineral"],
        "crystal_pngs": counts["crystal"],
        "metal_ids": len(metal_ids),
        "metal_ids_without_archive": sorted(metal_ids - copied_ids["metal"]),
        "mineral_ids_without_archive": sorted(mineral_ids - copied_ids["mineral"]),
        "crystal_ids_without_archive": sorted(crystal_ids - copied_ids["crystal"]),
        "mineral_ids": len(mineral_ids),
        "crystal_ids": len(crystal_ids),
        "manifest": "data/metalcore/catalog/claude_full_texture_manifest.json",
    }
