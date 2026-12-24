#!/usr/bin/env python3
"""Validate the contents and resource references of a built MetalCore JAR."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

MOD_ID = "metalcore"
REQUIRED_ENTRIES = (
    "META-INF/mods.toml",
    "pack.mcmeta",
    "com/metalcore/MetalCore.class",
    "com/metalcore/ModItems.class",
    "com/metalcore/ModCreativeTabs.class",
)
ITEM_REGISTER = re.compile(r'\bITEMS\.register\(\s*["\']([^"\']+)["\']')


def _read_json(archive: zipfile.ZipFile, name: str, errors: list[str]) -> Any | None:
    try:
        return json.loads(archive.read(name).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError) as exc:
        errors.append(f"invalid JSON in {name}: {exc}")
        return None


def _registered_item_ids(source_root: Path, errors: list[str]) -> list[str]:
    catalogue_path = source_root / "resources" / "data" / MOD_ID / "metal_catalogue.json"
    if catalogue_path.is_file():
        try:
            catalogue = json.loads(catalogue_path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"invalid metal catalogue JSON: {exc}")
            return []
        entries = catalogue.get("entries") if isinstance(catalogue, dict) else None
        if not isinstance(entries, list):
            errors.append("metal catalogue must contain an 'entries' array")
            return []
        if len(entries) != 200:
            errors.append(f"metal catalogue must contain exactly 200 entries (found {len(entries)})")
        ids: list[str] = []
        valid_kinds = {"element", "alloy"}
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f"metal catalogue entry {index} must be an object")
                continue
            item_id = entry.get("id")
            if not isinstance(item_id, str) or not re.fullmatch(r"[a-z0-9_]+", item_id):
                errors.append(f"invalid metal catalogue ID at entry {index}: {item_id!r}")
                continue
            if entry.get("kind") not in valid_kinds:
                errors.append(f"invalid metal catalogue kind for '{item_id}': {entry.get('kind')!r}")
            for field in ("en", "ru"):
                if not isinstance(entry.get(field), str) or not entry[field].strip():
                    errors.append(f"missing {field} display name for metal catalogue entry '{item_id}'")
            ids.extend(f"{item_id}_{suffix}" for suffix in ("ingot", "nugget", "raw", "dust", "ore", "block"))
        dust_ores = catalogue.get("dust_ores", [])
        crystals = catalogue.get("crystals", [])
        if not isinstance(dust_ores, list) or len(dust_ores) != 100 or len(set(dust_ores)) != 100:
            errors.append("catalogue must contain exactly 100 unique dust ores")
            dust_ores = dust_ores if isinstance(dust_ores, list) else []
        if not isinstance(crystals, list) or len(crystals) != 100 or len(set(crystals)) != 100:
            errors.append("catalogue must contain exactly 100 unique crystals")
            crystals = crystals if isinstance(crystals, list) else []
        for field, values in (("dust_ore_names", dust_ores), ("crystal_names", crystals)):
            name_map = catalogue.get(field)
            if not isinstance(name_map, dict) or set(name_map) != set(values):
                errors.append(f"{field} must explicitly name every registered resource")
                continue
            for resource_id in values:
                names = name_map.get(resource_id)
                if not isinstance(names, dict) or not all(isinstance(names.get(lang), str) and names[lang].strip() for lang in ("en", "ru")):
                    errors.append(f"{field} entry '{resource_id}' must have non-empty en and ru names")
        for extra in dust_ores:
            ids.extend((f"{extra}_ore", f"{extra}_dust"))
        for extra in crystals:
            ids.extend((f"{extra}_ore", f"{extra}_crystal"))
        counts = Counter(ids)
        for item_id, count in sorted(counts.items()):
            if count > 1:
                errors.append(f"duplicate generated item ID '{item_id}' ({count} occurrences)")
        return sorted(ids)

    java_root = source_root / "java"
    if not java_root.is_dir():
        errors.append(f"Java source directory not found: {java_root}")
        return []
    found: list[str] = []
    for java_file in sorted(java_root.rglob("*.java")):
        try:
            source = java_file.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"cannot decode Java source {java_file}: {exc}")
            continue
        found.extend(ITEM_REGISTER.findall(source))
    counts = Counter(found)
    for item_id, count in sorted(counts.items()):
        if count > 1:
            errors.append(f"duplicate item registry ID '{item_id}' ({count} registrations)")
    return sorted(counts)

def _png_dimensions(payload: bytes) -> tuple[int, int] | None:
    if len(payload) < 24 or payload[:8] != b"\x89PNG\r\n\x1a\n" or payload[12:16] != b"IHDR":
        return None
    import struct
    return struct.unpack(">II", payload[16:24])


def _validate_generated_catalogue_resources(
    archive: zipfile.ZipFile,
    names: set[str],
    source_root: Path,
    item_ids: list[str],
    errors: list[str],
) -> None:
    catalogue_path = source_root / "resources" / "data" / MOD_ID / "metal_catalogue.json"
    if not catalogue_path.is_file():
        return
    try:
        catalogue = json.loads(catalogue_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return
    metals = catalogue.get("entries", [])
    dust_ores = catalogue.get("dust_ores", [])
    crystals = catalogue.get("crystals", [])
    metal_ids = [entry.get("id") for entry in metals if isinstance(entry, dict)]
    if len(dust_ores) != 100 or len(set(dust_ores)) != 100:
        errors.append(f"catalogue must contain exactly 100 unique dust ores; found {len(dust_ores)}")
    if len(crystals) != 100 or len(set(crystals)) != 100:
        errors.append(f"catalogue must contain exactly 100 unique crystals; found {len(crystals)}")
    ore_ids = [f"{item_id}_ore" for item_id in metal_ids] + [f"{item_id}_ore" for item_id in dust_ores] + [f"{item_id}_ore" for item_id in crystals]
    storage_ids = [f"{item_id}_block" for item_id in metal_ids]
    block_ids = ore_ids + storage_ids

    for block_id in block_ids:
        for path in (
            f"assets/{MOD_ID}/blockstates/{block_id}.json",
            f"assets/{MOD_ID}/models/block/{block_id}.json",
            f"data/{MOD_ID}/loot_tables/blocks/{block_id}.json",
        ):
            if path not in names:
                errors.append(f"generated block '{block_id}' is missing resource: {path}")

    for ore_id in ore_ids:
        texture_path = f"assets/{MOD_ID}/textures/block/{ore_id}.png"
        if texture_path not in names:
            errors.append(f"ore block '{ore_id}' is missing texture: {texture_path}")
        else:
            try:
                dimensions = _png_dimensions(archive.read(texture_path))
            except KeyError:
                dimensions = None
            if dimensions != (16, 16):
                errors.append(f"ore texture must be 16x16 PNG: {texture_path}")

    block_item_suffixes = ("_ore", "_block")
    for item_id in item_ids:
        if item_id.endswith(block_item_suffixes):
            continue
        texture_path = f"assets/{MOD_ID}/textures/item/{item_id}.png"
        if texture_path not in names:
            errors.append(f"item '{item_id}' is missing texture: {texture_path}")
        else:
            try:
                dimensions = _png_dimensions(archive.read(texture_path))
            except KeyError:
                dimensions = None
            if dimensions != (16, 16):
                errors.append(f"item texture must be 16x16 PNG: {texture_path}")

    expected_item_count = len(metal_ids) * 6 + len(dust_ores) * 2 + len(crystals) * 2
    expected_block_count = len(metal_ids) * 2 + len(dust_ores) + len(crystals)
    expected_item_textures = len(metal_ids) * 4 + len(dust_ores) + len(crystals)
    expected_ore_textures = len(metal_ids) + len(dust_ores) + len(crystals)
    expected_counts = {
        f"assets/{MOD_ID}/models/item/": expected_item_count,
        f"assets/{MOD_ID}/models/block/": expected_block_count,
        f"assets/{MOD_ID}/blockstates/": expected_block_count,
        f"data/{MOD_ID}/loot_tables/blocks/": expected_block_count,
        f"data/{MOD_ID}/recipes/": len(metal_ids) * 9,
        f"assets/{MOD_ID}/textures/item/": expected_item_textures,
        f"assets/{MOD_ID}/textures/block/": expected_ore_textures,
    }
    for prefix, expected in expected_counts.items():
        actual = sum(name.startswith(prefix) and name.endswith(".json" if "/models/" in prefix or "/blockstates/" in prefix or "/loot_tables/" in prefix or "/recipes/" in prefix else ".png") for name in names)
        if actual != expected:
            errors.append(f"expected {expected} generated resources under {prefix}, found {actual}")

    required_tags = (
        "data/forge/tags/items/ingots.json",
        "data/forge/tags/items/nuggets.json",
        "data/forge/tags/items/raw_materials.json",
        "data/forge/tags/items/dusts.json",
        "data/forge/tags/items/ores.json",
        "data/forge/tags/items/storage_blocks.json",
        "data/forge/tags/items/gems.json",
        "data/forge/tags/blocks/ores.json",
        "data/forge/tags/blocks/storage_blocks.json",
    )
    required_tags += (
        "data/minecraft/tags/blocks/mineable/pickaxe.json",
        "data/minecraft/tags/blocks/needs_iron_tool.json",
        "data/minecraft/tags/blocks/needs_diamond_tool.json",
    )
    for path in required_tags:
        if path not in names:
            errors.append(f"missing generated tool/Forge tag: {path}")

    worldgen = catalogue.get("worldgen", [])
    if len(worldgen) != 277 or len({entry.get("id") for entry in worldgen if isinstance(entry, dict)}) != 277:
        errors.append(f"catalogue must define 277 unique worldgen ores; found {len(worldgen)}")
    for ore in worldgen:
        if not isinstance(ore, dict) or not isinstance(ore.get("id"), str):
            errors.append("worldgen entries must contain an ore id")
            continue
        ore_id = ore["id"]
        for path in (
            f"data/{MOD_ID}/worldgen/configured_feature/{ore_id}_ore.json",
            f"data/{MOD_ID}/worldgen/placed_feature/{ore_id}_ore.json",
            f"data/{MOD_ID}/forge/biome_modifier/{ore_id}_ore.json",
        ):
            if path not in names:
                errors.append(f"worldgen ore '{ore_id}' is missing generated resource: {path}")
        if ore.get("min_y", 1) > ore.get("max_y", 0):
            errors.append(f"worldgen ore '{ore_id}' has an invalid height range")
        if ore.get("min_tool") not in {"iron", "diamond"}:
            errors.append(f"worldgen ore '{ore_id}' has unsupported mining tier")
        if not isinstance(ore.get("chunk_chance"), int) or ore["chunk_chance"] < 1:
            errors.append(f"worldgen ore '{ore_id}' has no valid per-chunk rarity chance")
        placed_path = f"data/{MOD_ID}/worldgen/placed_feature/{ore_id}_ore.json"
        if placed_path in names:
            try:
                placed = json.loads(archive.read(placed_path).decode("utf-8"))
                placements = placed.get("placement", [])
                rarity = next((p for p in placements if p.get("type") == "minecraft:rarity_filter"), None)
                if rarity is None or rarity.get("chance") != ore.get("chunk_chance"):
                    errors.append(f"worldgen ore '{ore_id}' does not use its configured chunk rarity")
            except (UnicodeDecodeError, json.JSONDecodeError, KeyError, AttributeError):
                errors.append(f"worldgen ore '{ore_id}' has an invalid placed-feature definition")

    # Mineral drops are rolled from 1 to 3, then hard-capped after Fortune.
    for ore_id in [*dust_ores, *crystals]:
        loot_path = f"data/{MOD_ID}/loot_tables/blocks/{ore_id}_ore.json"
        if loot_path not in names:
            continue
        try:
            loot = json.loads(archive.read(loot_path).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError):
            continue
        serialized = json.dumps(loot, ensure_ascii=False)
        if '"minecraft:limit_count"' not in serialized and '"limit_count"' not in serialized:
            errors.append(f"mineral ore '{ore_id}' has no maximum drop-count cap")
        if '"minecraft:set_count"' not in serialized and '"set_count"' not in serialized:
            errors.append(f"mineral ore '{ore_id}' has no 1-3 base drop count")
        if '"max": 3' not in serialized and '"max":3' not in serialized:
            errors.append(f"mineral ore '{ore_id}' does not cap drops at 3")


def validate_mod(jar_path: Path | str, source_root: Path | str) -> list[str]:
    """Return validation errors; an empty list means all checks passed."""
    jar_path = Path(jar_path)
    source_root = Path(source_root)
    errors: list[str] = []

    if not jar_path.is_file():
        return [f"JAR file not found: {jar_path}"]

    try:
        archive = zipfile.ZipFile(jar_path)
    except (zipfile.BadZipFile, OSError) as exc:
        return [f"cannot open JAR {jar_path}: {exc}"]

    with archive:
        names = [entry.filename for entry in archive.infolist()]
        name_set = set(names)
        for name, count in sorted(Counter(names).items()):
            if count > 1:
                errors.append(f"duplicate JAR entry '{name}' ({count} copies)")

        for required in REQUIRED_ENTRIES:
            if required not in name_set:
                errors.append(f"missing required entry: {required}")

        parsed: dict[str, Any] = {}
        for name in sorted(name_set):
            if name.endswith(".json") or name == "pack.mcmeta":
                value = _read_json(archive, name, errors)
                if value is not None:
                    parsed[name] = value

        mods_toml = "META-INF/mods.toml"
        if mods_toml in name_set:
            try:
                metadata = archive.read(mods_toml).decode("utf-8")
                if not re.search(r'\bmodId\s*=\s*["\']metalcore["\']', metadata):
                    errors.append("META-INF/mods.toml does not declare modId='metalcore'")
            except UnicodeDecodeError as exc:
                errors.append(f"cannot decode {mods_toml}: {exc}")

        for model_path, model in parsed.items():
            if "/models/" not in model_path or not isinstance(model, dict):
                continue
            textures = model.get("textures", {})
            if not isinstance(textures, dict):
                errors.append(f"textures must be an object in {model_path}")
                continue
            for texture_name, resource in textures.items():
                if not isinstance(resource, str) or resource.startswith("#"):
                    continue
                if ":" in resource:
                    namespace, texture_path = resource.split(":", 1)
                else:
                    namespace, texture_path = "minecraft", resource
                # Minecraft's built-in assets are supplied by the game and must not
                # be duplicated inside a mod JAR.
                if namespace == "minecraft":
                    continue
                texture_entry = f"assets/{namespace}/textures/{texture_path}.png"
                if texture_entry not in name_set:
                    errors.append(
                        f"missing texture '{resource}' referenced by {model_path} ({texture_name})"
                    )

        en_path = f"assets/{MOD_ID}/lang/en_us.json"
        ru_path = f"assets/{MOD_ID}/lang/ru_ru.json"
        en = parsed.get(en_path)
        ru = parsed.get(ru_path)
        for locale_path, locale in ((en_path, en), (ru_path, ru)):
            if locale_path not in name_set:
                errors.append(f"missing required locale file: {locale_path}")
            elif not isinstance(locale, dict):
                errors.append(f"locale file must contain a JSON object: {locale_path}")

        if isinstance(en, dict) and isinstance(ru, dict):
            missing_ru = sorted(set(en) - set(ru))
            missing_en = sorted(set(ru) - set(en))
            if missing_ru or missing_en:
                errors.append(
                    "locale key mismatch: "
                    f"missing in ru_ru={missing_ru}; missing in en_us={missing_en}"
                )

        item_ids = _registered_item_ids(source_root, errors)
        _validate_generated_catalogue_resources(archive, name_set, source_root, item_ids, errors)

        for item_id in item_ids:
            model_path = f"assets/{MOD_ID}/models/item/{item_id}.json"
            if model_path not in name_set:
                errors.append(f"registered item '{item_id}' has no item model: {model_path}")
            translation_key = f"item.{MOD_ID}.{item_id}"
            if isinstance(en, dict) and translation_key not in en:
                errors.append(f"registered item '{item_id}' has no en_us translation: {translation_key}")
            if isinstance(ru, dict) and translation_key not in ru:
                errors.append(f"registered item '{item_id}' has no ru_ru translation: {translation_key}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path, help="built MetalCore JAR")
    parser.add_argument("--source-root", type=Path, default=Path("src/main"))
    args = parser.parse_args(argv)

    errors = validate_mod(args.jar, args.source_root)
    if errors:
        print("MetalCore validation FAILED:", file=sys.stderr)
        for error in errors:
            print(f" - {error}", file=sys.stderr)
        return 1

    print(f"MetalCore validation PASSED: {args.jar}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
