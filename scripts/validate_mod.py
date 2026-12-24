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
        for extra in ("sulfur", "saltpeter", "apatite", "borax", "graphite", "quartzite",
                      "fluorite", "phosphorite", "cinnabar", "gypsum"):
            ids.extend((f"{extra}_ore", f"{extra}_dust"))
        for extra in ("amethyst", "ruby", "sapphire", "emerald", "topaz",
                      "onyx", "opal", "garnet", "jade", "tourmaline"):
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
