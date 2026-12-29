"""Load and validate authored Arcon catalogue sources.

This module deliberately receives world and alloy-tag configuration from its caller.
It does not import the resource generator, keeping source validation independent.
"""
import math
import re
from pathlib import Path

from catalogue_validation import (
    load_catalogue_document, load_catalogue_entries, validate_catalogue_entry,
    validate_ore_properties, validate_positive_finite_number,
)

ROOT = Path(__file__).resolve().parents[1]
MINERAL_CATALOGUE_FILE = ROOT / "src/main/resources/data/metalcore/catalog/mineral_dusts.json"
CRYSTAL_CATALOGUE_FILE = ROOT / "src/main/resources/data/metalcore/catalog/crystals.json"
METAL_EQUIPMENT_CATALOGUE_FILE = ROOT / "src/main/resources/data/metalcore/catalog/metal_equipment.json"
METAL_CATALOGUE_FILE = ROOT / "src/main/resources/data/metalcore/catalog/metals.json"
ALLOY_COMPATIBILITY_FILE = ROOT / "src/main/resources/data/metalcore/catalog/alloy_compatibility.json"
ENCHANTMENT_CATALOGUE_FILE = ROOT / "src/main/resources/data/metalcore/catalog/enchantments.json"


def load_mineral_catalogue(path=None):
    path = Path(path) if path is not None else MINERAL_CATALOGUE_FILE
    required_fields = (
        "id", "ru", "en", "color", "attempts", "rarity",
        "tool_tier", "hardness", "resistance",
    )
    entries = load_catalogue_entries(path, "mineral_dusts", 2)
    result = []
    seen = set()
    for index, entry in enumerate(entries):
        ident = validate_catalogue_entry(
            entry, path, "mineral_dusts", index, required_fields,
            ("id", "ru", "en", "color", "tool_tier"), seen,
        )
        validate_ore_properties(entry, path, "mineral_dusts", ident)
        result.append({field: entry[field] for field in required_fields})
    return result


def load_crystal_catalogue(path=None, *, world_definitions):
    path = Path(path) if path is not None else CRYSTAL_CATALOGUE_FILE
    required_fields = (
        "id", "ru", "en", "world", "color", "attempts", "rarity",
        "tool_tier", "hardness", "resistance",
    )
    entries = load_catalogue_entries(path, "crystals", 1)
    result = []
    seen = set()
    for index, entry in enumerate(entries):
        ident = validate_catalogue_entry(
            entry, path, "crystals", index, required_fields,
            ("id", "ru", "en", "world", "color", "tool_tier"), seen,
        )
        if entry["world"] not in world_definitions:
            raise ValueError(
                f"invalid crystal catalogue {path}: entry {ident} "
                f"has unknown world {entry['world']!r}"
            )
        validate_ore_properties(entry, path, "crystals", ident)
        result.append({field: entry[field] for field in required_fields})
    return result




def load_metal_equipment_catalogue(path=None):
    """Load reusable equipment profiles; individual metals select them in metals.json."""
    path = Path(path) if path is not None else METAL_EQUIPMENT_CATALOGUE_FILE
    root_fields = ("schema_version", "catalogue", "profiles")
    payload = load_catalogue_document(path, "metal_equipment", root_fields)
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError(f"invalid metal_equipment catalogue {path}: schema_version must be integer 1")
    if payload["catalogue"] != "metal_equipment":
        raise ValueError("invalid metal_equipment catalogue: catalogue must be metal_equipment")
    if not isinstance(payload["profiles"], list):
        raise ValueError(f"invalid metal_equipment catalogue {path}: profiles must be a list")
    profile_fields = (
        "id", "harvest_level", "enchantability", "armor_multiplier", "durability",
        "mining_speed", "attack_bonus", "toughness", "knockback", "defense",
    )
    profiles = {}
    seen_profiles = set()
    for index, entry in enumerate(payload["profiles"]):
        ident = validate_catalogue_entry(
            entry, path, "metal_equipment profiles", index, profile_fields, ("id",), seen_profiles,
        )
        harvest = entry["harvest_level"]
        if type(harvest) is not int or harvest not in (1, 2, 3):
            raise ValueError(f"invalid metal_equipment catalogue {path}: profile {ident} harvest_level must be 1, 2 or 3")
        for field in ("enchantability", "armor_multiplier", "durability"):
            value = entry[field]
            if type(value) is not int or value < 1:
                raise ValueError(f"invalid metal_equipment catalogue {path}: profile {ident} {field} must be a positive integer")
        for field in ("mining_speed", "attack_bonus"):
            value = entry[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"invalid metal_equipment catalogue {path}: profile {ident} {field} must be a positive finite number")
        for field in ("toughness", "knockback"):
            value = entry[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"invalid metal_equipment catalogue {path}: profile {ident} {field} must be a non-negative finite number")
        defense = entry["defense"]
        if (not isinstance(defense, list) or len(defense) != 4
                or any(type(value) is not int or value < 0 for value in defense)):
            raise ValueError(f"invalid metal_equipment catalogue {path}: profile {ident} defense must contain four non-negative integers")
        profiles[ident] = {field: entry[field] for field in profile_fields if field != "id"}
    return {"profiles": profiles}


def load_metal_catalogue(path=None, *, world_definitions, alloy_property_tags):
    """Load complete, stable-ID metal records from the authored source of truth."""
    path = Path(path) if path is not None else METAL_CATALOGUE_FILE
    payload = load_catalogue_document(path, "metals", ("schema_version", "catalogue", "metals"))
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError(f"invalid metals catalogue {path}: schema_version must be integer 1")
    if payload["catalogue"] != "metals":
        raise ValueError("invalid metals catalogue: catalogue must be metals")
    if not isinstance(payload["metals"], list):
        raise ValueError(f"invalid metals catalogue {path}: metals must be a list")
    required_fields = (
        "id", "ru", "en", "genitive_ru", "adjective_ru", "color", "catalogue_order",
        "dust", "vanilla_base", "ore_enabled", "world", "attempts", "rarity",
        "hardness", "resistance", "plate_ingot_cost", "equipment_profile", "alloy_tags",
    )
    string_fields = ("id", "ru", "en", "genitive_ru", "color", "world", "equipment_profile")
    result, seen, seen_orders = [], set(), set()
    for index, entry in enumerate(payload["metals"]):
        ident = validate_catalogue_entry(entry, path, "metals", index, required_fields, string_fields, seen)
        adjective = entry["adjective_ru"]
        if not isinstance(adjective, dict) or set(adjective) != {"base", "plural", "feminine"}:
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} adjective_ru must contain base, plural and feminine")
        if any(not isinstance(adjective[key], str) or not adjective[key].strip() for key in ("base", "plural", "feminine")):
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} adjective_ru values must be non-empty strings")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", entry["color"]):
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} has invalid color")
        order = entry["catalogue_order"]
        if type(order) is not int or order < 0 or order in seen_orders:
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} catalogue_order must be a unique non-negative integer")
        seen_orders.add(order)
        for field in ("dust", "vanilla_base", "ore_enabled"):
            if type(entry[field]) is not bool:
                raise ValueError(f"invalid metals catalogue {path}: entry {ident} field {field} must be boolean")
        if entry["world"] not in world_definitions:
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} has unknown world")
        for field in ("attempts", "rarity"):
            if type(entry[field]) is not int or entry[field] < 1:
                raise ValueError(f"invalid metals catalogue {path}: entry {ident} field {field} must be a positive integer")
        for field in ("hardness", "resistance"):
            validate_positive_finite_number(entry[field], path, "metals", ident, field)
        if entry["plate_ingot_cost"] not in (3, 6, 9):
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} plate_ingot_cost must be 3, 6 or 9")
        tags = entry["alloy_tags"]
        if (not isinstance(tags, list)
                or any(not isinstance(tag, str) or tag not in alloy_property_tags for tag in tags)
                or len(tags) != len(set(tags))):
            raise ValueError(f"invalid metals catalogue {path}: entry {ident} has invalid alloy_tags")
        if entry["vanilla_base"] and entry["ore_enabled"]:
            raise ValueError(f"invalid metals catalogue {path}: vanilla base metal {ident} cannot generate a duplicate ore chain")
        result.append(entry)
    return sorted(result, key=lambda metal: metal["catalogue_order"])


def load_alloy_compatibility_catalogue(path=None, *, alloy_property_tags):
    """Load the bounded, authored allow-list for alloy candidate generation."""
    path = Path(path) if path is not None else ALLOY_COMPATIBILITY_FILE
    payload = load_catalogue_document(
        path, "alloy_compatibility", ("schema_version", "catalogue", "description", "rules")
    )
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError(f"invalid alloy compatibility catalogue {path}: schema_version must be integer 1")
    if payload["catalogue"] != "alloy_compatibility":
        raise ValueError("invalid alloy compatibility catalogue name")
    if not isinstance(payload["description"], str) or not payload["description"].strip():
        raise ValueError("alloy compatibility description must be non-empty")
    if not isinstance(payload["rules"], list) or not payload["rules"]:
        raise ValueError("alloy compatibility rules must be a non-empty list")
    seen = set()
    rules = []
    for index, rule in enumerate(payload["rules"]):
        if not isinstance(rule, dict) or set(rule) != {"id", "left", "right", "result_tags", "max_candidates"}:
            raise ValueError(f"invalid alloy compatibility rule at index {index}")
        ident = rule["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", ident) or ident in seen:
            raise ValueError(f"invalid or duplicate alloy compatibility rule id: {ident!r}")
        seen.add(ident)
        if rule["left"] not in alloy_property_tags or rule["right"] not in alloy_property_tags:
            raise ValueError(f"unknown property tag in alloy compatibility rule {ident}")
        result_tags = rule["result_tags"]
        if (not isinstance(result_tags, list) or not result_tags
                or any(not isinstance(tag, str) or tag not in alloy_property_tags for tag in result_tags)
                or len(result_tags) != len(set(result_tags))):
            raise ValueError(f"invalid result_tags in alloy compatibility rule {ident}")
        if type(rule["max_candidates"]) is not int or not 1 <= rule["max_candidates"] <= 100:
            raise ValueError(f"max_candidates for {ident} must be an integer from 1 to 100")
        rules.append(dict(rule))
    return rules


def find_compatible_alloy_candidates(materials, rules):
    """Build a bounded deterministic candidate pool; candidates are not registered content."""
    ordered = sorted(materials, key=lambda item: item["id"])
    candidates = {}
    for rule in rules:
        matched = 0
        for index, first in enumerate(ordered):
            for second in ordered[index + 1:]:
                first_tags, second_tags = set(first["alloy_tags"]), set(second["alloy_tags"])
                left, right = rule["left"], rule["right"]
                compatible = (left in first_tags and right in second_tags) or (right in first_tags and left in second_tags)
                if not compatible:
                    continue
                matched += 1
                if matched > rule["max_candidates"]:
                    break
                pair = (first["id"], second["id"])
                candidate = candidates.setdefault(pair, {
                    "id": "candidate_" + pair[0] + "_" + pair[1],
                    "composition": [{"metal": pair[0], "parts": 1}, {"metal": pair[1], "parts": 1}],
                    "matched_rules": [], "alloy_tags": set(),
                })
                candidate["matched_rules"].append(rule["id"])
                candidate["alloy_tags"].update(rule["result_tags"])
            if matched > rule["max_candidates"]:
                break
    return [dict(item, alloy_tags=sorted(item["alloy_tags"]))
            for _, item in sorted(candidates.items())]


ENCHANTMENT_CATEGORIES = {
    "armor", "shield", "bow", "crossbow", "ranged", "melee",
    "pickaxe", "axe", "shovel", "hoe", "shears", "fishing_rod",
}


def load_enchantment_catalogue(path=None):
    path = Path(path) if path is not None else ENCHANTMENT_CATALOGUE_FILE
    root_fields = ("schema_version", "release", "max_level", "enchantments")
    payload = load_catalogue_document(path, "enchantments", root_fields)

    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError(f"invalid enchantment catalogue {path}: schema_version must be integer 1")
    if not isinstance(payload["release"], str) or not payload["release"].strip():
        raise ValueError(f"invalid enchantment catalogue {path}: release must be a non-empty string")
    root_max_level = payload["max_level"]
    if type(root_max_level) is not int or root_max_level < 1:
        raise ValueError(f"invalid enchantment catalogue {path}: max_level must be a positive integer")
    entries = payload["enchantments"]
    if not isinstance(entries, list):
        raise ValueError(f"invalid enchantment catalogue {path}: enchantments must be a list")

    required_fields = (
        "id", "ru", "en", "category", "effect", "scale", "max_level",
        "values", "negative", "description_ru", "description_en",
    )
    string_fields = (
        "id", "ru", "en", "category", "effect", "description_ru", "description_en",
    )
    result = []
    seen = set()
    for index, entry in enumerate(entries):
        ident = validate_catalogue_entry(
            entry, path, "enchantments", index, required_fields, string_fields, seen,
        )
        if entry["category"] not in ENCHANTMENT_CATEGORIES:
            raise ValueError(
                f"invalid enchantment catalogue {path}: entry {ident} "
                f"has unsupported category {entry['category']!r}"
            )

        max_level = entry["max_level"]
        if type(max_level) is not int or max_level < 1 or max_level > root_max_level:
            raise ValueError(
                f"invalid enchantment catalogue {path}: entry {ident} "
                f"max_level must be a positive integer no greater than {root_max_level}"
            )
        values = entry["values"]
        if not isinstance(values, list) or len(values) != max_level:
            raise ValueError(
                f"invalid enchantment catalogue {path}: entry {ident} "
                f"values must contain exactly max_level ({max_level}) entries"
            )
        validate_positive_finite_number(
            entry["scale"], path, "enchantments", ident, "scale"
        )
        for value_index, value in enumerate(values):
            validate_positive_finite_number(
                value, path, "enchantments", ident, f"values[{value_index}]"
            )
        if type(entry["negative"]) is not bool:
            raise ValueError(
                f"invalid enchantment catalogue {path}: entry {ident} negative must be a boolean"
            )
        result.append(entry)
    return result
