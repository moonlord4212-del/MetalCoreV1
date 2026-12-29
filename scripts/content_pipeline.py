"""Shared, deterministic validation and compilation for authored Arcon content.

Family-specific catalogues keep their domain processors. This module owns only
the cross-family content contract, registry identity and dependency graph.
"""
import json
import math
import re
import material_pipeline
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
CONTENT_CATALOGUE_FILE = ROOT / "src/main/resources/data/metalcore/catalog/content.json"
VALID_TABS = {
    "ores", "ingots", "dust", "crystals", "blocks", "alloys",
    "melee_weapons", "ranged_weapons", "tools", "armor",
    "ammunition", "enchantment_books", "industrial_blocks", "pipes",
}
RESOURCE_ID = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")
STABLE_ID = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
ROOT_REQUIRED_FIELDS = {"schema_version", "catalogue", "items", "blocks", "recipes", "assets"}
ROOT_OPTIONAL_FIELDS = {"materials"}
ITEM_FIELDS = {"id", "registry_id", "ru", "en", "creative_tab", "model"}
BLOCK_FIELDS = {
    "id", "registry_id", "ru", "en", "creative_tab",
    "hardness", "resistance", "sound", "tool_tier", "model",
}
RECIPE_FIELDS = {
    "id", "registry_id", "type", "pattern", "key",
    "ingredients", "output", "count", "experience", "cookingtime",
}
ASSET_FIELDS = {
    "id", "target", "role", "source", "resource", "format",
    "provenance", "license", "version", "scale", "pivot", "replace",
}


def _fail(where, message):
    raise ValueError(f"invalid Arcon content {where}: {message}")


def _require_exact_fields(record, fields, where):
    if not isinstance(record, dict):
        _fail(where, "record must be an object")
    if set(record) != fields:
        _fail(where, f"unknown fields={sorted(set(record) - fields)}, missing fields={sorted(fields - set(record))}")


def _nonempty_string(value, where, field):
    if not isinstance(value, str) or not value.strip():
        _fail(where, f"{field} must be a non-empty string")
    return value


def _resource_id(value, where, field="resource ID"):
    _nonempty_string(value, where, field)
    if not RESOURCE_ID.fullmatch(value):
        _fail(where, f"{field} must be a namespaced resource location")
    namespace, path = value.split(":", 1)
    if path.startswith("/") or path.endswith("/") or "//" in path or any(part in {".", ".."} for part in path.split("/")):
        _fail(where, f"{field} contains an invalid path segment")
    return value


def _metalcore_resource_id(value, where, field):
    resource_id = _resource_id(value, where, field)
    if not resource_id.startswith("metalcore:"):
        _fail(where, f"{field} must use the metalcore namespace")
    return resource_id


def _positive_number(value, where, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(where, f"{field} must be a positive finite number")
    try:
        numeric = float(value)
    except OverflowError:
        _fail(where, f"{field} exceeds the maximum Java float value")
    if not math.isfinite(numeric) or numeric <= 0:
        _fail(where, f"{field} must be a positive finite number")
    if numeric > 3.4028235e38:
        _fail(where, f"{field} exceeds the maximum Java float value")


def _validate_model(model, where, allowed_kinds):
    if not isinstance(model, dict) or set(model) != {"kind", "texture"}:
        _fail(where, "model must contain exactly kind and texture")
    if not isinstance(model["kind"], str) or model["kind"] not in allowed_kinds:
        _fail(where, f"unsupported model kind {model['kind']!r}")
    _resource_id(model["texture"], where, "model.texture")


PROCESSOR_OUTPUT_KEYS = ("items", "blocks", "recipes", "assets", "materials", "worldgen")
CONTENT_PROCESSORS = {}
TRUSTED_CONTENT_PROCESSORS = set()


def register_content_processor(name, processor, *, trusted_output=False):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ValueError(f"invalid content processor name {name!r}")
    if not callable(processor):
        raise TypeError("content processor must be callable")
    if name in CONTENT_PROCESSORS:
        raise ValueError(f"content processor {name!r} is already registered")
    CONTENT_PROCESSORS[name] = processor
    if trusted_output:
        TRUSTED_CONTENT_PROCESSORS.add(name)
    else:
        TRUSTED_CONTENT_PROCESSORS.discard(name)


def unregister_content_processor(name):
    CONTENT_PROCESSORS.pop(name, None)
    TRUSTED_CONTENT_PROCESSORS.discard(name)


def _material_processor(payload, context):
    return material_pipeline.expand_materials(
        payload.get("materials", []),
        known_metal_ids=context["known_metal_ids"],
        known_alloy_ids=context["known_alloy_ids"],
        known_item_ids=context["known_item_ids"],
        known_material_names=context["known_material_names"],
        known_material_colors=context["known_material_colors"],
        known_alloy_compositions=context["known_alloy_compositions"],
        world_definitions=context["world_definitions"],
    )


register_content_processor("materials", _material_processor, trusted_output=True)


def load_content_catalogue(path=None, *, known_metal_ids=(), known_alloy_ids=(), known_item_ids=(), known_block_ids=(), known_material_names=None, known_material_colors=None, known_alloy_compositions=(), world_definitions=None):
    """Load the one authored generic-content document and compile its references."""
    source = Path(path) if path is not None else CONTENT_CATALOGUE_FILE
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read Arcon content catalogue {source}: {exc}") from exc
    return compile_content_catalogue(
        payload, source=str(source), known_metal_ids=known_metal_ids,
        known_alloy_ids=known_alloy_ids, known_item_ids=known_item_ids,
        known_block_ids=known_block_ids, known_material_names=known_material_names,
        known_material_colors=known_material_colors,
        known_alloy_compositions=known_alloy_compositions, world_definitions=world_definitions,
    )


def compile_content_catalogue(payload, *, source="<memory>", known_metal_ids=(), known_alloy_ids=(), known_item_ids=(), known_block_ids=(), known_material_names=None, known_material_colors=None, known_alloy_compositions=(), world_definitions=None):
    """Validate all records/references and return stable, sorted descriptors."""
    if not isinstance(payload, dict):
        _fail(source, "root must be an object")
    unknown_root_fields = set(payload) - ROOT_REQUIRED_FIELDS - ROOT_OPTIONAL_FIELDS
    missing_root_fields = ROOT_REQUIRED_FIELDS - set(payload)
    if unknown_root_fields or missing_root_fields:
        _fail(source, f"unknown root fields={sorted(unknown_root_fields)}, missing root fields={sorted(missing_root_fields)}")
    if "materials" in payload and not isinstance(payload["materials"], list):
        _fail(source, "materials must be an array")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        _fail(source, "schema_version must be integer 1")
    if payload["catalogue"] != "content":
        _fail(source, "catalogue must be 'content'")

    for collection_name in ("items", "blocks", "recipes", "assets"):
        if not isinstance(payload[collection_name], list):
            _fail(source, f"{collection_name} must be an array")

    known_metal_ids = set(known_metal_ids)
    known_alloy_ids = set(known_alloy_ids)
    known_item_ids = set(known_item_ids)
    known_block_ids = set(known_block_ids)
    legacy_registry_ids = known_item_ids | known_block_ids

    processor_context = {
        "known_metal_ids": known_metal_ids,
        "known_alloy_ids": known_alloy_ids,
        "known_item_ids": known_item_ids,
        "known_block_ids": known_block_ids,
        "known_material_names": known_material_names or {},
        "known_material_colors": known_material_colors or {},
        "known_alloy_compositions": known_alloy_compositions,
        "world_definitions": world_definitions,
    }
    expanded = {key: [] for key in PROCESSOR_OUTPUT_KEYS}
    expanded_trusted = {key: [] for key in PROCESSOR_OUTPUT_KEYS}
    for processor_name, processor in sorted(CONTENT_PROCESSORS.items()):
        processor_result = processor(payload, processor_context)
        if not isinstance(processor_result, dict) or set(processor_result) != set(PROCESSOR_OUTPUT_KEYS):
            _fail(source, f"processor {processor_name!r} returned an invalid output contract")
        for key in PROCESSOR_OUTPUT_KEYS:
            if not isinstance(processor_result[key], list):
                _fail(source, f"processor {processor_name!r} output {key!r} must be an array")
            if key == "materials" and processor_name != "materials" and processor_result[key]:
                _fail(source, f"processor {processor_name!r} cannot bypass the material-family validator")
            expanded[key].extend(processor_result[key])
            expanded_trusted[key].extend([processor_name in TRUSTED_CONTENT_PROCESSORS] * len(processor_result[key]))
    source_records = {
        "items": list(payload["items"]) + expanded["items"],
        "blocks": list(payload["blocks"]) + expanded["blocks"],
        "recipes": list(payload["recipes"]) + expanded["recipes"],
        "assets": list(payload["assets"]) + expanded["assets"],
    }
    source_trust = {
        kind: [False] * len(payload[kind]) + expanded_trusted[kind]
        for kind in ("items", "blocks", "recipes", "assets")
    }
    collections = {}
    seen_logical = set()
    seen_registry = set()
    seen_recipe_registry = set()
    seen_asset_resources = set()
    for kind, fields in (("items", ITEM_FIELDS), ("blocks", BLOCK_FIELDS), ("recipes", RECIPE_FIELDS), ("assets", ASSET_FIELDS)):
        records = source_records[kind]
        if not isinstance(records, list):
            _fail(source, f"{kind} must be an array")
        normalized = []
        authored_count = len(payload[kind])
        for index, record in enumerate(records):
            where = f"{source} {kind}[{index}]"
            trusted_generated = source_trust[kind][index]
            if not trusted_generated:
                _require_exact_fields(record, fields, where)
            ident = _nonempty_string(record["id"], where, "id")
            if not trusted_generated and not STABLE_ID.fullmatch(ident):
                _fail(where, f"invalid stable id {ident!r}")
            logical_key = (kind, ident)
            if logical_key in seen_logical:
                _fail(where, f"duplicate logical id {ident!r}")
            seen_logical.add(logical_key)

            if kind in ("items", "blocks", "recipes"):
                if trusted_generated:
                    registry_id = record["registry_id"]
                    if not isinstance(registry_id, str) or not registry_id.startswith("metalcore:"):
                        _fail(where, "trusted processor registry IDs must use the metalcore namespace")
                else:
                    registry_id = _metalcore_resource_id(record["registry_id"], where, "registry_id")
                if kind in ("items", "blocks") and registry_id in legacy_registry_ids:
                    _fail(where, f"registry ID {registry_id!r} collides with existing Arcon content")
                if kind == "recipes":
                    if registry_id in seen_recipe_registry:
                        _fail(where, f"duplicate recipe registry identity {registry_id!r}")
                    seen_recipe_registry.add(registry_id)
                else:
                    if registry_id in seen_registry:
                        _fail(where, f"duplicate Forge registry identity {registry_id!r}")
                    seen_registry.add(registry_id)
                if kind in ("items", "blocks") and not trusted_generated:
                    _nonempty_string(record["ru"], where, "ru")
                    _nonempty_string(record["en"], where, "en")

            if kind == "items":
                if not trusted_generated:
                    if not isinstance(record["creative_tab"], str) or record["creative_tab"] not in VALID_TABS:
                        _fail(where, f"unknown creative_tab {record['creative_tab']!r}")
                    _validate_model(record["model"], where, {"generated", "custom"})
            elif kind == "blocks":
                if not trusted_generated:
                    if not isinstance(record["creative_tab"], str) or record["creative_tab"] not in VALID_TABS:
                        _fail(where, f"unknown creative_tab {record['creative_tab']!r}")
                    _positive_number(record["hardness"], where, "hardness")
                    _positive_number(record["resistance"], where, "resistance")
                    if not isinstance(record["sound"], str) or record["sound"] not in {"stone", "metal", "wood"}:
                        _fail(where, f"unknown block sound {record['sound']!r}")
                    if record["tool_tier"] is not None and (
                        not isinstance(record["tool_tier"], str)
                        or record["tool_tier"] not in {"wood", "stone", "iron", "diamond", "netherite"}
                    ):
                        _fail(where, f"unknown block tool tier {record['tool_tier']!r}")
                    _validate_model(record["model"], where, {"cube_all", "custom"})
            elif kind == "recipes" and not trusted_generated:
                if not isinstance(record["type"], str) or record["type"] not in {"shaped", "shapeless", "press", "smelting", "blasting"}:
                    _fail(where, f"unsupported recipe type {record['type']!r}")
                if not isinstance(record["ingredients"], list) or not record["ingredients"]:
                    _fail(where, "ingredients must be a non-empty array")
                if record["type"] in {"press", "shapeless"} and len(record["ingredients"]) > 9:
                    limit_name = "press" if record["type"] == "press" else "shapeless crafting"
                    _fail(where, f"{limit_name} recipes support at most 9 ingredient entries")
                for ingredient in record["ingredients"]:
                    _resource_id(ingredient, where, "ingredient")
                _resource_id(record["output"], where, "output")
                if type(record["count"]) is not int or not 1 <= record["count"] <= 64:
                    _fail(where, "count must be an integer from 1 to 64")
                if record["type"] in {"smelting", "blasting"}:
                    if record["count"] != 1:
                        _fail(where, "smelting/blasting recipes support exactly one output item")
                    if record["pattern"] is not None or record["key"] is not None or len(record["ingredients"]) != 1:
                        _fail(where, "smelting/blasting recipes require one ingredient and null pattern/key")
                    experience = record["experience"]
                    if isinstance(experience, bool) or not isinstance(experience, (int, float)) or not math.isfinite(experience) or experience < 0:
                        _fail(where, "experience must be a non-negative finite number")
                    if type(record["cookingtime"]) is not int or record["cookingtime"] < 1:
                        _fail(where, "cookingtime must be a positive integer")
                elif record["experience"] is not None or record["cookingtime"] is not None:
                    _fail(where, "experience and cookingtime must be null for crafting/press recipes")
                if record["type"] == "shaped":
                    pattern, key = record["pattern"], record["key"]
                    if (not isinstance(pattern, list) or not 1 <= len(pattern) <= 3
                            or any(not isinstance(row, str) or not 1 <= len(row) <= 3 for row in pattern)
                            or len({len(row) for row in pattern}) != 1):
                        _fail(where, "shaped pattern must be a rectangular 1-to-3 by 1-to-3 grid")
                    if not isinstance(key, dict) or not key:
                        _fail(where, "shaped key must be a non-empty object")
                    if any(not isinstance(symbol, str) or len(symbol) != 1 or symbol == " " for symbol in key):
                        _fail(where, "shaped key symbols must be single non-space characters")
                    symbols = {char for row in pattern for char in row if char != " "}
                    if symbols != set(key):
                        _fail(where, "shaped key symbols must exactly match the pattern")
                    if set(record["ingredients"]) != set(key.values()):
                        _fail(where, "shaped ingredients must exactly match the key ingredient set")
                    for ingredient in key.values():
                        _resource_id(ingredient, where, "key ingredient")
                elif record["pattern"] is not None or record["key"] is not None:
                    _fail(where, "pattern and key must be null for shapeless/press recipes")
            elif kind == "assets":
                _resource_id(record["target"], where, "target")
                if not isinstance(record["role"], str) or record["role"] not in {"item_model", "block_model", "texture"}:
                    _fail(where, f"unsupported asset role {record['role']!r}")
                source_path = _nonempty_string(record["source"], where, "source")
                parsed_source = PurePosixPath(source_path)
                if parsed_source.is_absolute() or ".." in parsed_source.parts or "\\" in source_path or ":" in source_path:
                    _fail(where, "source must be a repository-relative path without traversal")
                resource = _metalcore_resource_id(record["resource"], where, "resource")
                expected_formats = {
                    "item_model": {"json", "bbmodel"},
                    "block_model": {"json", "bbmodel"},
                    "texture": {"png"},
                }[record["role"]]
                if not isinstance(record["format"], str) or record["format"] not in expected_formats:
                    _fail(where, f"asset role {record['role']} requires one of {sorted(expected_formats)} formats")
                if parsed_source.suffix.lower() != "." + record["format"]:
                    _fail(where, f"source extension must match declared format {record['format']!r}")
                for optional in ("provenance", "license", "version"):
                    if record[optional] is not None and not isinstance(record[optional], str):
                        _fail(where, f"{optional} must be text or null")
                if record["scale"] is not None:
                    scale = record["scale"]
                    if not isinstance(scale, list) or len(scale) != 3 or any(
                        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0 for value in scale
                    ):
                        _fail(where, "scale must be three positive numbers or null")
                if type(record["replace"]) is not bool:
                    _fail(where, "replace must be a boolean")
                if record["pivot"] is not None:
                    pivot = record["pivot"]
                    if not isinstance(pivot, list) or len(pivot) != 3 or any(
                        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in pivot
                    ):
                        _fail(where, "pivot must be three numbers or null")
            # Processor outputs are freshly allocated and owned by this compilation.
            # Keep authored records defensive-copied, but avoid duplicating thousands of
            # generated item/recipe dictionaries in large material catalogues.
            normalized.append(dict(record) if index < authored_count else record)
        normalized.sort(key=lambda value: value["id"])
        collections[kind] = normalized

    item_ids = {record["registry_id"] for record in collections["items"]}
    block_item_ids = {record["registry_id"] for record in collections["blocks"]}
    known_outputs = item_ids | block_item_ids | legacy_registry_ids
    known_inputs = known_outputs
    for recipe in collections["recipes"]:
        where = f"{source} recipe {recipe['id']}"
        if recipe["output"] not in known_outputs and not recipe["output"].startswith("minecraft:"):
            _fail(where, f"unknown recipe output {recipe['output']!r}")
        for ingredient in recipe["ingredients"]:
            if ingredient.startswith("metalcore:") and ingredient not in known_inputs:
                _fail(where, f"unknown recipe ingredient {ingredient!r}")
        if recipe["type"] == "shaped":
            for ingredient in recipe["key"].values():
                if ingredient.startswith("metalcore:") and ingredient not in known_inputs:
                    _fail(where, f"unknown recipe ingredient {ingredient!r}")

    known_targets = item_ids | block_item_ids | known_item_ids | known_block_ids
    assets_by_target_role = {}
    worldgen = []
    seen_worldgen_blocks = set()
    seen_worldgen_ids = set()
    for index, record in enumerate(expanded["worldgen"]):
        where = f"{source} worldgen[{index}]"
        fields = {"id", "block_id", "drop_id", "world", "attempts", "rarity", "tool_tier", "hardness", "resistance"}
        _require_exact_fields(record, fields, where)
        worldgen_id = _nonempty_string(record["id"], where, "id")
        if not STABLE_ID.fullmatch(worldgen_id):
            _fail(where, f"invalid stable worldgen id {worldgen_id!r}")
        if worldgen_id in seen_worldgen_ids:
            _fail(where, f"duplicate worldgen id {worldgen_id!r}")
        seen_worldgen_ids.add(worldgen_id)
        block_id = _metalcore_resource_id(record["block_id"], where, "block_id")
        drop_id = _metalcore_resource_id(record["drop_id"], where, "drop_id")
        if block_id not in block_item_ids and block_id not in set(known_block_ids):
            _fail(where, f"unknown ore block reference {block_id!r}")
        if drop_id not in known_outputs:
            _fail(where, f"unknown ore drop item {drop_id!r}")
        if not isinstance(record["world"], str) or not record["world"].strip():
            _fail(where, "world must be non-empty text")
        if world_definitions is not None and record["world"] not in world_definitions:
            _fail(where, f"unknown world {record['world']!r}")
        for field in ("attempts", "rarity"):
            if type(record[field]) is not int or record[field] < 1:
                _fail(where, f"{field} must be a positive integer")
        if not isinstance(record["tool_tier"], str) or record["tool_tier"] not in {"wood", "stone", "iron", "diamond", "netherite"}:
            _fail(where, f"unknown tool tier {record['tool_tier']!r}")
        _positive_number(record["hardness"], where, "hardness")
        _positive_number(record["resistance"], where, "resistance")
        if block_id in seen_worldgen_blocks:
            _fail(where, f"duplicate worldgen block {block_id!r}")
        seen_worldgen_blocks.add(block_id)
        worldgen.append(record)
    worldgen.sort(key=lambda entry: entry["id"])

    for asset in collections["assets"]:
        where = f"{source} asset {asset['id']}"
        if asset["target"] not in known_targets:
            _fail(where, f"unknown asset target {asset['target']!r}")
        if asset["role"] == "item_model" and asset["target"] not in item_ids | known_item_ids:
            _fail(where, "item_model asset target must be a registered item")
        if asset["role"] == "block_model" and asset["target"] not in block_item_ids | known_block_ids:
            _fail(where, "block_model asset target must be a registered block")
        if asset["role"] in {"item_model", "block_model"}:
            target_path = asset["target"].split(":", 1)[1]
            expected_prefix = "item/" if asset["role"] == "item_model" else "block/"
            if asset["resource"] != "metalcore:" + expected_prefix + target_path:
                _fail(where, f"{asset['role']} resource must exactly match its target registry path")
        if asset["target"] in legacy_registry_ids and asset["role"] in {"item_model", "block_model"} and not asset["replace"]:
            _fail(where, "replacing a legacy model requires replace=true")
        if asset["role"] == "texture":
            resource_path = asset["resource"].split(":", 1)[1]
            if not (resource_path.startswith("item/") or resource_path.startswith("block/")):
                _fail(where, "texture resource must be under item/ or block/")
            target_path = asset["target"].split(":", 1)[1]
            texture_path = resource_path.split("/", 1)[1]
            if not (
                texture_path == target_path
                or texture_path.startswith(target_path + "_")
                or texture_path.startswith(target_path + "/")
            ):
                _fail(where, "texture resource path must be scoped to its target ID")
        resource_key = (asset["role"], asset["resource"])
        if resource_key in seen_asset_resources:
            _fail(where, f"duplicate asset resource {asset['resource']!r} for role {asset['role']}")
        seen_asset_resources.add(resource_key)
        assets_by_target_role.setdefault((asset["target"], asset["role"]), []).append(asset)
    for record in collections["items"]:
        if record["model"]["kind"] == "custom":
            target = record["registry_id"]
            model_assets = assets_by_target_role.get((target, "item_model"), [])
            expected_model = "metalcore:item/" + target.split(":", 1)[1]
            if len(model_assets) != 1 or model_assets[0]["resource"] != expected_model:
                _fail(f"{source} item {record['id']}", f"custom model requires one item_model asset at {expected_model}")
    for record in collections["blocks"]:
        if record["model"]["kind"] == "custom":
            target = record["registry_id"]
            model_assets = assets_by_target_role.get((target, "block_model"), [])
            expected_model = "metalcore:block/" + target.split(":", 1)[1]
            if len(model_assets) != 1 or model_assets[0]["resource"] != expected_model:
                _fail(f"{source} block {record['id']}", f"custom model requires one block_model asset at {expected_model}")
    return {
        "schema_version": 1,
        "catalogue": "content",
        "items": collections["items"],
        "blocks": collections["blocks"],
        "recipes": collections["recipes"],
        "assets": collections["assets"],
        "materials": expanded["materials"],
        "worldgen": worldgen,
    }
