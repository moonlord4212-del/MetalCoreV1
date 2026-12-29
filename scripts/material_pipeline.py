"""Typed material-family processor for Arcon's unified content pipeline.

One material record expands into registered forms, processing recipes and
optional world-generation metadata. It emits ordinary content descriptors;
the generic validator, asset pipeline and Forge registration stay shared.
"""
import hashlib
import heapq
import json
import math
import re

STABLE_ID = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
FORMS = {
    "ore", "raw_chunk", "ingot", "nugget", "storage_block",
    "dust", "plate", "alloy", "alloy_plate",
}
RECIPE_GROUPS = {
    "ore_smelting", "raw_chunk_smelting", "raw_chunk_blasting",
    "nugget_conversion", "storage_block_conversion", "dust", "plate",
    "alloy", "alloy_plate",
}
ORE_FIELDS = {"world", "attempts", "rarity", "tool_tier", "hardness", "resistance"}
COMPONENT_FIELDS = {"kind", "id", "parts"}
VALID_TOOL_TIERS = {"wood", "stone", "iron", "diamond", "netherite"}


def _fail(where, message):
    raise ValueError(f"invalid Arcon material {where}: {message}")


def _compact_component_name(value, ident, max_length=48):
    if len(value) <= max_length:
        return value
    suffix = ident[-6:]
    return value[:max_length - len(suffix) - 1].rstrip() + "…" + suffix


def canonical_composition(composition):
    """Canonicalize component order and reduce equivalent integer ratios by their GCD."""
    if not isinstance(composition, (list, tuple)):
        raise ValueError("alloy composition must be a list or tuple")
    entries = []
    for component in composition:
        if isinstance(component, dict):
            if set(component) != COMPONENT_FIELDS:
                raise ValueError("alloy composition component fields are invalid")
            entry = (component["kind"], component["id"], component["parts"])
        elif isinstance(component, (list, tuple)) and len(component) == 3:
            entry = tuple(component)
        else:
            raise ValueError("alloy composition components must contain kind, id and parts")
        kind, ident, parts = entry
        if not isinstance(kind, str) or kind not in {"metal", "alloy"}:
            raise ValueError("alloy component kind must be metal or alloy")
        if not isinstance(ident, str) or not STABLE_ID.fullmatch(ident):
            raise ValueError("alloy component ID must be a stable identifier")
        if type(parts) is not int or parts < 1:
            raise ValueError("alloy component parts must be a positive integer")
        entries.append((kind, ident, parts))
    if not entries:
        raise ValueError("alloy composition cannot be empty")
    divisor = math.gcd(*(entry[2] for entry in entries))
    if divisor < 1:
        raise ValueError("alloy component parts must have a positive common divisor")
    return tuple(sorted((kind, ident, parts // divisor) for kind, ident, parts in entries))


def _stable_alloy_id_from_canonical(composition):
    # Component kinds and IDs are restricted to ASCII identifiers, so this compact
    # encoding is byte-for-byte identical to json.dumps(..., separators=(",", ":"))
    # without paying for JSON encoder setup on thousands of derived alloy IDs.
    encoded = ("[" + ",".join(
        f'["{kind}","{ident}",{parts}]' for kind, ident, parts in composition
    ) + "]").encode("ascii")
    return "alloy_" + hashlib.sha256(encoded).hexdigest()[:16]


def stable_alloy_id(composition):
    """Stable composition-derived alloy ID, independent of order, ratio scaling and names."""
    return _stable_alloy_id_from_canonical(canonical_composition(composition))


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


def _item(ident, path, ru, en, tab):
    registry_path = "raw_" + ident + "_chunk" if path == "raw_chunk" else ident + "_" + path
    return {
        "id": registry_path,
        "registry_id": "metalcore:" + registry_path,
        "ru": ru,
        "en": en,
        "creative_tab": tab,
        "model": {"kind": "generated", "texture": "metalcore:item/" + registry_path},
    }


def _block(ident, path, ru, en, tab, hardness, resistance, sound, tool_tier):
    return {
        "id": ident + "_" + path,
        "registry_id": "metalcore:" + ident + "_" + path,
        "ru": ru,
        "en": en,
        "creative_tab": tab,
        "hardness": hardness,
        "resistance": resistance,
        "sound": sound,
        "tool_tier": tool_tier,
        "model": {"kind": "cube_all", "texture": "metalcore:block/" + ident + "_" + path},
    }


def _recipe(ident, suffix, kind, ingredients, output, count=1, pattern=None, key=None,
            experience=None, cookingtime=None):
    return {
        "id": ident + "_" + suffix,
        "registry_id": "metalcore:" + ident + "_" + suffix,
        "type": kind,
        "pattern": pattern,
        "key": key,
        "ingredients": ingredients,
        "output": output,
        "count": count,
        "experience": experience,
        "cookingtime": cookingtime,
    }


def expand_materials(materials, *, known_metal_ids=(), known_alloy_ids=(), known_item_ids=(), known_material_names=None, known_material_colors=None, known_alloy_compositions=(), world_definitions=None):
    """Expand high-level material profiles into generic items, blocks, recipes and ores."""
    if not isinstance(materials, list):
        _fail("catalogue", "materials must be an array")
    known_metals = set(known_metal_ids)
    known_alloys = set(known_alloy_ids)
    known_items = set(known_item_ids)
    known_names = known_material_names or {}
    known_colors = known_material_colors or {}
    local_by_id = {}
    canonical_by_id = {}
    for index, record in enumerate(materials):
        where = f"materials[{index}]"
        fields = {
            "id", "kind", "ru", "en", "color", "forms", "recipes",
            "composition", "ore", "plate_input_count", "component_plate_count",
        }
        if not isinstance(record, dict) or set(record) != fields:
            unknown = sorted(set(record) - fields) if isinstance(record, dict) else []
            missing = sorted(fields - set(record)) if isinstance(record, dict) else sorted(fields)
            _fail(where, f"unknown fields={unknown}, missing fields={missing}")
        kind = record["kind"]
        if not isinstance(kind, str) or kind not in {"metal", "alloy"}:
            _fail(where, "kind must be metal or alloy")
        composition = record["composition"]
        normalized_composition = None
        ident = record["id"]
        if ident is None and kind == "alloy" and isinstance(composition, list):
            try:
                normalized_composition = canonical_composition(composition)
                ident = _stable_alloy_id_from_canonical(normalized_composition)
            except (KeyError, TypeError, ValueError) as exc:
                _fail(where, "cannot derive alloy ID from malformed composition")
        if not isinstance(ident, str) or not STABLE_ID.fullmatch(ident):
            _fail(where, f"invalid stable id {ident!r}")
        if ident in local_by_id or ident in known_metals or ident in known_alloys:
            _fail(where, f"duplicate material identity {ident!r}")
        if kind == "metal":
            for field in ("ru", "en"):
                if not isinstance(record[field], str) or not record[field].strip():
                    _fail(where, f"{field} must be non-empty text for a metal")
            if not isinstance(record["color"], str) or not COLOR.fullmatch(record["color"]):
                _fail(where, "metal color must be a six-digit hexadecimal color")
        else:
            if (record["ru"] is None) != (record["en"] is None):
                _fail(where, "alloy ru and en names must both be supplied or both be null")
            if record["ru"] is not None and (
                not isinstance(record["ru"], str) or not record["ru"].strip()
                or not isinstance(record["en"], str) or not record["en"].strip()
            ):
                _fail(where, "alloy names must be non-empty text or both null")
            if record["color"] is not None and (
                not isinstance(record["color"], str) or not COLOR.fullmatch(record["color"])
            ):
                _fail(where, "alloy color must be a six-digit hexadecimal color or null")
        forms = record["forms"]
        if not isinstance(forms, list) or not forms or any(not isinstance(form, str) for form in forms) or len(forms) != len(set(forms)):
            _fail(where, "forms must be a non-empty array of strings without duplicates")
        recipe_groups = record["recipes"]
        if not isinstance(recipe_groups, list) or any(not isinstance(group, str) for group in recipe_groups) or len(recipe_groups) != len(set(recipe_groups)):
            _fail(where, "recipes must be an array of unique recipe-group strings")
        unknown_recipe_groups = set(recipe_groups) - RECIPE_GROUPS
        if unknown_recipe_groups:
            _fail(where, f"unsupported recipe groups {sorted(unknown_recipe_groups)}")
        unknown_forms = set(forms) - FORMS
        if unknown_forms:
            _fail(where, f"unsupported forms {sorted(unknown_forms)}")
        for field in ("plate_input_count", "component_plate_count"):
            value = record[field]
            if type(value) is not int or value < 1:
                _fail(where, f"{field} must be a positive integer")
        if "plate" in recipe_groups and record["plate_input_count"] > 9:
            _fail(where, "plate press recipes support at most 9 ingredient entries")
        if "ore" in forms:
            if "raw_chunk" not in forms:
                _fail(where, "ore form requires raw_chunk")
            ore = record["ore"]
            if not isinstance(ore, dict) or set(ore) != ORE_FIELDS:
                _fail(where, f"ore must contain exactly {sorted(ORE_FIELDS)}")
            if not isinstance(ore["world"], str) or not ore["world"].strip():
                _fail(where, "ore.world must be non-empty text")
            if world_definitions is not None and ore["world"] not in world_definitions:
                _fail(where, f"unknown ore world {ore['world']!r}")
            for field in ("attempts", "rarity"):
                if type(ore[field]) is not int or ore[field] < 1:
                    _fail(where, f"ore.{field} must be a positive integer")
            if not isinstance(ore["tool_tier"], str) or ore["tool_tier"] not in VALID_TOOL_TIERS:
                _fail(where, f"unknown ore.tool_tier {ore['tool_tier']!r}")
            _positive_number(ore["hardness"], where, "ore.hardness")
            _positive_number(ore["resistance"], where, "ore.resistance")
        elif record["ore"] is not None:
            _fail(where, "ore must be null when the ore form is disabled")
        composition = record["composition"]
        primary_form = "ingot" if kind == "metal" else "alloy"
        if any(form in forms for form in ("raw_chunk", "nugget", "storage_block", "dust", "plate", "ore")) and primary_form not in forms:
            _fail(where, f"raw_chunk, ore, nugget, storage_block, dust and plate forms require {primary_form}")
        required_recipe_forms = {
            "ore_smelting": {"ore", primary_form},
            "raw_chunk_smelting": {"raw_chunk", primary_form},
            "raw_chunk_blasting": {"raw_chunk", primary_form},
            "nugget_conversion": {"nugget", primary_form},
            "storage_block_conversion": {"storage_block", primary_form},
            "dust": {"dust", primary_form},
            "plate": {"plate", primary_form},
            "alloy": {"alloy"},
            "alloy_plate": {"alloy", "alloy_plate"},
        }
        for group in recipe_groups:
            missing_forms = required_recipe_forms[group] - set(forms)
            if missing_forms:
                _fail(where, f"recipe group {group!r} requires forms {sorted(missing_forms)}")
        if record["kind"] == "metal":
            if composition is not None:
                _fail(where, "metal composition must be null")
            if "alloy" in forms or "alloy_plate" in forms:
                _fail(where, "metal cannot use alloy forms")
        else:
            if not isinstance(composition, list) or len(composition) < 2:
                _fail(where, "alloy requires at least two composition components")
            if "alloy" not in forms:
                _fail(where, "alloy form is required for alloy materials")
            if "ingot" in forms:
                _fail(where, "alloy materials use the alloy form, not ingot")
            if "alloy_plate" in forms and "alloy" not in forms:
                _fail(where, "alloy_plate requires alloy form")
            seen_components = set()
            for component in composition:
                if not isinstance(component, dict) or set(component) != COMPONENT_FIELDS:
                    _fail(where, f"composition components must contain exactly {sorted(COMPONENT_FIELDS)}")
                if not isinstance(component["kind"], str) or component["kind"] not in {"metal", "alloy"}:
                    _fail(where, "composition component kind must be metal or alloy")
                component_id = component["id"]
                if not isinstance(component_id, str) or not STABLE_ID.fullmatch(component_id):
                    _fail(where, f"invalid component id {component_id!r}")
                if type(component["parts"]) is not int or component["parts"] < 1:
                    _fail(where, "composition parts must be a positive integer")
                key = (component["kind"], component_id)
                if key in seen_components:
                    _fail(where, f"duplicate composition component {key!r}")
                seen_components.add(key)
            normalized_composition = canonical_composition(composition)
            if "alloy" in recipe_groups:
                required_plate_entries = record["component_plate_count"] * sum(
                    parts for _, _, parts in normalized_composition
                )
                if required_plate_entries > 9:
                    _fail(where, "alloy press recipe requires "
                          f"{required_plate_entries} ingredient entries after ratio normalization; the current press serializer supports at most 9")
        normalized_record = dict(record)
        normalized_record["id"] = ident
        if kind == "alloy":
            if normalized_composition is None:
                normalized_composition = canonical_composition(composition)
            canonical_by_id[ident] = normalized_composition
            normalized_record["composition"] = [
                {"kind": component_kind, "id": component_id, "parts": parts}
                for component_kind, component_id, parts in normalized_composition
            ]
        local_by_id[ident] = normalized_record

    local_metals = {ident for ident, record in local_by_id.items() if record["kind"] == "metal"}
    local_alloys = {ident for ident, record in local_by_id.items() if record["kind"] == "alloy"}
    ordered_material_ids = sorted(local_by_id)
    for ident, record in local_by_id.items():
        if record["kind"] != "alloy":
            continue
        for component in record["composition"]:
            if component["kind"] == "metal":
                if component["id"] not in known_metals and component["id"] not in local_metals:
                    _fail(ident, f"unknown metal component {component['id']!r}")
            elif component["id"] not in known_alloys and component["id"] not in local_alloys:
                _fail(ident, f"unknown alloy component {component['id']!r}")
    composition_keys = {canonical_composition(composition) for composition in known_alloy_compositions}
    alloy_dependencies = {}
    dependents = {}
    has_local_dependencies = False
    for ident, record in local_by_id.items():
        if record["kind"] == "alloy":
            dependencies = {
                component["id"] for component in record["composition"]
                if component["kind"] == "alloy" and component["id"] in local_alloys
            }
            if dependencies:
                has_local_dependencies = True
                alloy_dependencies[ident] = dependencies
                for dependency in dependencies:
                    dependents.setdefault(dependency, set()).add(ident)

    # Independent alloys are already fully resolvable; avoid building a heap for this common case.
    # Kahn's algorithm remains in place for nested alloy chains and avoids recursion limits.
    if not has_local_dependencies:
        resolution_order = [ident for ident in ordered_material_ids if ident in local_alloys]
    else:
        remaining_dependencies = {
            ident: set(alloy_dependencies.get(ident, ())) for ident in local_alloys
        }
        ready = [ident for ident, dependencies in remaining_dependencies.items() if not dependencies]
        heapq.heapify(ready)
        resolution_order = []
        while ready:
            dependency = heapq.heappop(ready)
            resolution_order.append(dependency)
            for parent in sorted(dependents.get(dependency, ())):
                remaining_dependencies[parent].remove(dependency)
                if not remaining_dependencies[parent]:
                    heapq.heappush(ready, parent)
        if len(resolution_order) != len(local_alloys):
            cyclic_ids = sorted(ident for ident, dependencies in remaining_dependencies.items() if dependencies)
            _fail(cyclic_ids[0], "cyclic alloy composition dependency")

    for ident in resolution_order:
        record = local_by_id[ident]
        need_names = record["ru"] is None
        need_color = record["color"] is None
        component_names, component_colors = [], []
        # Composition was canonicalized once during intake, so this order is already stable.
        ordered_components = record["composition"]
        for component in ordered_components:
            component_id = component["id"]
            component_kind = component["kind"]
            if component_id in local_by_id:
                source_record = local_by_id[component_id]
                if need_names:
                    component_names.append((
                        _compact_component_name(source_record["ru"], component_id),
                        _compact_component_name(source_record["en"], component_id),
                    ))
                if need_color:
                    component_colors.append((source_record["color"], component["parts"]))
            else:
                if need_names:
                    name = known_names.get((component_kind, component_id))
                    if name is None:
                        _fail(ident, f"missing name metadata for {component_kind} component {component_id!r}")
                    component_names.append((
                        _compact_component_name(name[0], component_id),
                        _compact_component_name(name[1], component_id),
                    ))
                if need_color:
                    color = known_colors.get((component_kind, component_id))
                    if color is None:
                        _fail(ident, f"missing color metadata for {component_kind} component {component_id!r}")
                    component_colors.append((color, component["parts"]))
        if need_names:
            record["ru"] = "Сплав " + " + ".join(name[0] for name in component_names)
            record["en"] = " + ".join(name[1] for name in component_names) + " Alloy"
        if need_color:
            channels = []
            total_parts = sum(parts for _, parts in component_colors)
            for offset in (1, 3, 5):
                mixed = round(sum(int(color[offset:offset+2], 16) * parts
                                   for color, parts in component_colors) / total_parts)
                channels.append(f"{mixed:02X}")
            record["color"] = "#" + "".join(channels)

    for ident, record in local_by_id.items():
        if record["kind"] != "alloy":
            continue
        key = canonical_by_id[ident]
        if key in composition_keys:
            _fail(ident, "duplicate alloy composition")
        composition_keys.add(key)
        for component in record["composition"]:
            if component["kind"] == "metal":
                if "alloy" in record["recipes"]:
                    if component["id"] in local_by_id:
                        has_plate = "plate" in local_by_id[component["id"]]["forms"]
                    else:
                        has_plate = "metalcore:" + component["id"] + "_plate" in known_items
                    if not has_plate:
                        _fail(ident, f"metal component {component['id']!r} has no plate form required by the alloy recipe")
            else:
                if "alloy" in record["recipes"]:
                    if component["id"] in local_by_id:
                        has_plate = "alloy_plate" in local_by_id[component["id"]]["forms"]
                    else:
                        has_plate = "metalcore:" + component["id"] + "_alloy_plate" in known_items
                    if not has_plate:
                        _fail(ident, f"alloy component {component['id']!r} has no alloy_plate form required by the alloy recipe")

    items, blocks, recipes, worldgen = [], [], [], []
    for ident in ordered_material_ids:
        record = local_by_id[ident]
        ru, en, forms = record["ru"], record["en"], set(record["forms"])
        primary_item = "metalcore:" + ident + ("_ingot" if record["kind"] == "metal" else "_alloy")
        if "raw_chunk" in forms:
            items.append(_item(ident, "raw_chunk", "Кусок " + ru, en + " Raw Chunk", "ores"))
        if "ingot" in forms:
            items.append(_item(ident, "ingot", "Слиток " + ru, en + " Ingot", "ingots"))
        if "nugget" in forms:
            items.append(_item(ident, "nugget", "Самородок " + ru, en + " Nugget", "ingots"))
        if "dust" in forms:
            items.append(_item(ident, "dust", "Пыль " + ru, en + " Dust", "dust"))
        if "plate" in forms:
            items.append(_item(ident, "plate", "Пластина " + ru, en + " Plate", "ingots"))
        if "alloy" in forms:
            items.append(_item(ident, "alloy", ru, en, "alloys"))
        if "alloy_plate" in forms:
            items.append(_item(ident, "alloy_plate", "Пластина: " + ru, en + " Plate", "alloys"))
        if "ore" in forms:
            ore = record["ore"]
            blocks.append(_block(ident, "ore", "Руда: " + ru, en + " Ore", "ores",
                                 ore["hardness"], ore["resistance"], "stone", ore["tool_tier"]))
            worldgen.append({
                "id": ident, "block_id": "metalcore:" + ident + "_ore", "drop_id": "metalcore:raw_" + ident + "_chunk",
                **ore,
            })
        if "storage_block" in forms:
            blocks.append(_block(ident, "block", "Блок " + ru, en + " Block", "blocks",
                                 5.0, 6.0, "metal", "iron"))
        if "ore_smelting" in record["recipes"]:
            recipes.append(_recipe(ident, "ore_smelting", "smelting",
                ["metalcore:" + ident + "_ore"], primary_item,
                experience=0.7, cookingtime=200))
        if "raw_chunk_smelting" in record["recipes"]:
            recipes.append(_recipe(ident, "raw_chunk_smelting", "smelting",
                ["metalcore:raw_" + ident + "_chunk"], primary_item,
                experience=0.7, cookingtime=200))
        if "raw_chunk_blasting" in record["recipes"]:
            recipes.append(_recipe(ident, "raw_chunk_blasting", "blasting",
                ["metalcore:raw_" + ident + "_chunk"], primary_item,
                experience=0.7, cookingtime=100))
        if "nugget_conversion" in record["recipes"]:
            base_item = primary_item
            nugget = "metalcore:" + ident + "_nugget"
            recipes.append(_recipe(ident, "base_to_nuggets", "shaped", [base_item], nugget, 9,
                ["III", "III", "III"], {"I": base_item}))
            recipes.append(_recipe(ident, "nuggets_to_base", "shaped", [nugget], base_item, 1,
                ["NNN", "NNN", "NNN"], {"N": nugget}))
        if "storage_block_conversion" in record["recipes"]:
            base_item = primary_item
            block = "metalcore:" + ident + "_block"
            primary_suffix = "ingots" if record["kind"] == "metal" else "alloys"
            recipes.append(_recipe(ident, primary_suffix + "_to_block", "shaped", [base_item], block, 1,
                ["III", "III", "III"], {"I": base_item}))
            recipes.append(_recipe(ident, "block_to_" + primary_suffix, "shapeless", [block], base_item, 9))
        if "dust" in record["recipes"]:
            recipes.append(_recipe(ident, "dust", "shapeless",
                [primary_item], "metalcore:" + ident + "_dust"))
        if "plate" in record["recipes"]:
            ingredients = [primary_item] * record["plate_input_count"]
            recipes.append(_recipe(ident, "plate", "press", ingredients,
                "metalcore:" + ident + "_plate"))
        if "alloy" in record["recipes"]:
            ingredients = []
            # Composition was canonicalized and sorted during intake; sorting these
            # same two-component lists again for every generated alloy is redundant.
            for component in record["composition"]:
                suffix = "_plate" if component["kind"] == "metal" else "_alloy_plate"
                ingredient = "metalcore:" + component["id"] + suffix
                ingredients.extend([ingredient] * (record["component_plate_count"] * component["parts"]))
            recipes.append(_recipe(ident, "alloy", "press", ingredients,
                "metalcore:" + ident + "_alloy"))
        if "alloy_plate" in record["recipes"]:
            recipes.append(_recipe(ident, "alloy_plate", "press",
                ["metalcore:" + ident + "_alloy"], "metalcore:" + ident + "_alloy_plate"))
    return {"items": items, "blocks": blocks, "recipes": recipes, "assets": [],
            "worldgen": worldgen, "materials": [local_by_id[key] for key in sorted(local_by_id)]}
