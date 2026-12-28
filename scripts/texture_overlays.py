"""Byte-preserving overlays for Arcon pressed-metal and alloy textures."""
from __future__ import annotations

import hashlib
import json
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image

EXPECTED_PRESSED_ARCHIVE_SHA256 = "acbb7225c88117b74d8d087fbca259124f9bfc240b85ab7cc4efbbeab86cb666"
EXPECTED_ALLOY_ARCHIVE_SHA256 = "39e6b62b47172d609e2f9b75c7a9fec78c0c742e40b13cc229e4091bbdaca454"

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ALLOY_TEXTURE_SOURCES_FILE = (
    REPOSITORY_ROOT
    / "src/main/resources/data/metalcore/catalog/alloy_texture_sources.json"
)


def load_alloy_texture_source_map(
    path: Path | None,
    alloys: list[dict],
) -> dict[str, str]:
    """Load a strict source-filename to stable-alloy-ID mapping."""
    source_path = Path(path) if path is not None else ALLOY_TEXTURE_SOURCES_FILE
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"cannot read alloy texture source catalogue {source_path}: {exc}"
        ) from exc

    root_fields = {"schema_version", "catalogue", "archive_sha256", "entries"}
    if not isinstance(payload, dict) or set(payload) != root_fields:
        raise ValueError(
            f"invalid alloy texture source catalogue {source_path}: "
            "root fields must be schema_version, catalogue, archive_sha256 and entries"
        )
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError(
            f"invalid alloy texture source catalogue {source_path}: schema_version must be integer 1"
        )
    if payload["catalogue"] != "alloy_texture_sources":
        raise ValueError(
            f"invalid alloy texture source catalogue {source_path}: wrong catalogue name"
        )
    if payload["archive_sha256"] != EXPECTED_ALLOY_ARCHIVE_SHA256:
        raise ValueError(
            f"alloy texture source catalogue archive SHA-256 mismatch: "
            f"expected {EXPECTED_ALLOY_ARCHIVE_SHA256}, got {payload['archive_sha256']!r}"
        )

    if not isinstance(alloys, list) or len(alloys) != 250:
        raise ValueError("alloy texture source map requires exactly 250 registered alloys")
    alloy_ids = [alloy.get("id") if isinstance(alloy, dict) else None for alloy in alloys]
    if any(not isinstance(ident, str) or not ident for ident in alloy_ids):
        raise ValueError("alloy catalogue contains a missing or invalid registry ID")
    registered_ids = set(alloy_ids)
    if len(registered_ids) != 250:
        raise ValueError("alloy catalogue contains duplicate registry IDs")

    entries = payload["entries"]
    if not isinstance(entries, list) or len(entries) != 250:
        raise ValueError("alloy texture source catalogue must contain exactly 250 entries")

    expected_sources = [f"alloy_{index:03d}.png" for index in range(1, 251)]
    mapping: dict[str, str] = {}
    mapped_ids: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or set(entry) != {"source", "alloy_id"}:
            raise ValueError(
                f"invalid alloy texture source entry at index {index}: "
                "expected exactly source and alloy_id"
            )
        source = entry["source"]
        alloy_id = entry["alloy_id"]
        if source != expected_sources[index]:
            raise ValueError(
                f"invalid alloy texture source at index {index}: "
                f"expected {expected_sources[index]!r}, got {source!r}"
            )
        if not isinstance(alloy_id, str) or alloy_id not in registered_ids:
            raise ValueError(
                f"alloy texture source {source} references unknown alloy ID {alloy_id!r}"
            )
        if alloy_id in mapped_ids:
            raise ValueError(f"duplicate alloy texture registry ID: {alloy_id}")
        mapping[source] = alloy_id
        mapped_ids.add(alloy_id)

    if mapped_ids != registered_ids:
        missing = sorted(registered_ids - mapped_ids)
        extra = sorted(mapped_ids - registered_ids)
        raise ValueError(
            f"alloy texture source map does not cover the current catalogue: "
            f"missing={missing}, extra={extra}"
        )
    return mapping



def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_png(data: bytes, source_name: str) -> None:
    try:
        with Image.open(BytesIO(data)) as image:
            image.load()
            if image.format != "PNG":
                raise ValueError(f"{source_name}: expected PNG, got {image.format}")
            if image.size != (32, 32) or image.mode != "RGBA":
                raise ValueError(
                    f"{source_name}: expected 32x32 RGBA, got {image.size} {image.mode}"
                )
    except Exception as exc:
        raise ValueError(f"invalid texture {source_name}: {exc}") from exc


def _read_zip(path: Path, expected_sha256: str, label: str) -> tuple[zipfile.ZipFile, bytes]:
    if not path.is_file():
        raise FileNotFoundError(f"{label} archive not found: {path}")
    archive_bytes = path.read_bytes()
    actual_sha256 = _sha256(archive_bytes)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"{label} archive SHA-256 mismatch: expected {expected_sha256}, got {actual_sha256}"
        )
    archive = zipfile.ZipFile(BytesIO(archive_bytes), "r")
    corrupt = archive.testzip()
    if corrupt is not None:
        archive.close()
        raise ValueError(f"{label} archive contains a corrupt entry: {corrupt}")
    names = archive.namelist()
    if len(names) != len(set(names)):
        archive.close()
        raise ValueError(f"{label} archive contains duplicate paths")
    return archive, archive_bytes


def apply_texture_overlays(
    pressed_archive_path: Path,
    alloy_archive_path: Path,
    output_root: Path,
    metals: list[dict],
    alloys: list[dict],
) -> dict:
    """Overlay supplied PNG bytes after all procedural and legacy texture generation."""
    pressed_archive, pressed_bytes = _read_zip(
        Path(pressed_archive_path), EXPECTED_PRESSED_ARCHIVE_SHA256, "pressed-metal"
    )
    alloy_archive, alloy_bytes = _read_zip(
        Path(alloy_archive_path), EXPECTED_ALLOY_ARCHIVE_SHA256, "alloy"
    )
    try:
        metal_ids = {metal["id"] for metal in metals}
        expected_plate_names = {f"{ident}_plate.png" for ident in metal_ids}
        pressed_names = set(pressed_archive.namelist())
        unexpected_pressed = sorted(pressed_names - expected_plate_names)
        if unexpected_pressed:
            raise ValueError(
                "pressed-metal archive contains metals absent from catalogue: "
                f"{unexpected_pressed}"
            )
        # New metals without approved plate artwork keep the procedural plate texture.
        missing_pressed_ids = sorted(metal_ids - {
            name[:-len("_plate.png")] for name in pressed_names
        })

        alloy_names = set(alloy_archive.namelist())
        expected_alloy_names = {f"alloy_{index:03d}.png" for index in range(1, 251)}
        if alloy_names != expected_alloy_names | {"spisok.txt"}:
            raise ValueError(
                "alloy archive roster mismatch: "
                f"missing={sorted((expected_alloy_names | {'spisok.txt'}) - alloy_names)}, "
                f"unexpected={sorted(alloy_names - (expected_alloy_names | {'spisok.txt'}))}"
            )
        # The pinned spisok.txt is retained as source-archive provenance only.
        # Runtime mapping comes exclusively from stable registry IDs in the manifest.
        mapping = load_alloy_texture_source_map(None, alloys)

        item_dir = Path(output_root) / "assets/metalcore/textures/item"
        item_dir.mkdir(parents=True, exist_ok=True)
        for filename in sorted(pressed_names):
            data = pressed_archive.read(filename)
            _validate_png(data, filename)
            (item_dir / filename).write_bytes(data)

        for source_name, registry_id in mapping.items():
            data = alloy_archive.read(source_name)
            _validate_png(data, source_name)
            (item_dir / f"{registry_id}_alloy.png").write_bytes(data)
            (item_dir / f"{registry_id}_alloy_plate.png").write_bytes(data)

        return {
            "pressed_metal_textures": len(pressed_names),
            "catalogue_metal_plates_without_archive": missing_pressed_ids,
            "alloy_source_textures": len(mapping),
            "alloy_item_textures": len(mapping),
            "alloy_plate_textures": len(mapping),
            "textures_preserved_byte_for_byte": True,
            "pressed_archive_sha256": _sha256(pressed_bytes),
            "alloy_archive_sha256": _sha256(alloy_bytes),
        }
    finally:
        pressed_archive.close()
        alloy_archive.close()
