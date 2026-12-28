"""Byte-preserving overlays for Arcon pressed-metal and alloy textures."""
from __future__ import annotations

import hashlib
import re
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image

EXPECTED_PRESSED_ARCHIVE_SHA256 = "acbb7225c88117b74d8d087fbca259124f9bfc240b85ab7cc4efbbeab86cb666"
EXPECTED_ALLOY_ARCHIVE_SHA256 = "39e6b62b47172d609e2f9b75c7a9fec78c0c742e40b13cc229e4091bbdaca454"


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


def _build_alloy_mapping(
    spisok_text: str,
    metals: list[dict],
    alloys: list[dict],
) -> dict[str, str]:
    metal_name_to_id = {metal["ru"]: metal["id"] for metal in metals}
    tier1 = [alloy for alloy in alloys if alloy.get("tier") == 1]
    tier2 = [alloy for alloy in alloys if alloy.get("tier") == 2]
    if len(tier1) != 100 or len(tier2) != 150 or len(alloys) != 250:
        raise ValueError("alloy catalogue must contain exactly 100 tier-1 and 150 tier-2 entries")

    tier1_by_pair: dict[tuple[str, str], str] = {}
    for alloy in tier1:
        pair = tuple(sorted(part["metal"] for part in alloy["composition"]))
        if pair in tier1_by_pair:
            raise ValueError(f"duplicate tier-1 alloy composition: {pair}")
        tier1_by_pair[pair] = alloy["id"]

    tier2_by_pair: dict[tuple[str, str], str] = {}
    for alloy in tier2:
        pair = tuple(sorted(part["alloy"] for part in alloy["composition"]))
        if pair in tier2_by_pair:
            raise ValueError(f"duplicate tier-2 alloy composition: {pair}")
        tier2_by_pair[pair] = alloy["id"]

    source_name_to_id: dict[str, str] = {}
    mapping: dict[str, str] = {}
    seen_numbers: set[int] = set()
    for raw_line in spisok_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.fullmatch(r"(alloy_\d{3}\.png)\s*=\s*(\d+)\.\s*(.+)", line)
        if not match:
            raise ValueError(f"unrecognized alloy mapping line: {line}")
        filename, number_text, label = match.groups()
        number = int(number_text)
        if filename in mapping or number in seen_numbers or filename != f"alloy_{number:03d}.png":
            raise ValueError(f"duplicate or inconsistent alloy mapping entry: {line}")
        seen_numbers.add(number)

        if label.startswith("композит "):
            components = [part.strip() for part in label[len("композит "):].split(" + ")]
            if len(components) != 2 or any(part not in source_name_to_id for part in components):
                raise ValueError(f"tier-2 alloy references an unknown tier-1 name: {label}")
            pair = tuple(sorted(source_name_to_id[part] for part in components))
            registry_id = tier2_by_pair.get(pair)
        else:
            components = re.split(r"\s*[–—-]\s*", label)
            if len(components) != 2 or any(part not in metal_name_to_id for part in components):
                raise ValueError(f"tier-1 alloy references an unknown metal: {label}")
            pair = tuple(sorted(metal_name_to_id[part] for part in components))
            registry_id = tier1_by_pair.get(pair)
            if registry_id is not None:
                source_name_to_id[label] = registry_id

        if registry_id is None:
            raise ValueError(f"no existing Arcon registry ID matches {filename}: {label}")
        mapping[filename] = registry_id

    expected_names = {f"alloy_{index:03d}.png" for index in range(1, 251)}
    if set(mapping) != expected_names or seen_numbers != set(range(1, 251)):
        missing = sorted(expected_names - set(mapping))
        extra = sorted(set(mapping) - expected_names)
        raise ValueError(f"alloy mapping must cover 001..250; missing={missing}, extra={extra}")
    if len(set(mapping.values())) != 250:
        raise ValueError("alloy source mapping is not one-to-one")
    if set(mapping.values()) != {alloy["id"] for alloy in alloys}:
        raise ValueError("alloy source mapping does not cover the current catalogue exactly")
    return mapping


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
        mapping = _build_alloy_mapping(
            alloy_archive.read("spisok.txt").decode("utf-8"), metals, alloys
        )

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
