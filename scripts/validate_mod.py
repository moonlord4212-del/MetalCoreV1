#!/usr/bin/env python3
"""Validate the packaged Arcon 0.5.5 JAR against its embedded catalogue and texture manifest."""
import argparse,hashlib,json,math,re,struct,sys,zipfile
from io import BytesIO
from pathlib import Path
from PIL import Image

EXPECTED_CRYSTAL_IDS = set(['amethyst','ruby','sapphire','topaz','emeraldine','garnet','opal','tourmaline','zircon','quartz_crystal','void_crystal','energy_crystal','xenocrystal','luminite','heliodor','selenite','mars_opal','red_beryl','sulfur_crystal','obsidian_crystal','ice_crystal','iridescent_crystal','plasma_crystal','deep_core_crystal'])

CREATIVE_TAB_IDS = (
    "ores", "ingots", "dust", "crystals", "blocks", "alloys",
    "melee_weapons", "ranged_weapons", "tools", "armor",
    "ammunition", "enchantment_books", "industrial_blocks", "pipes",
)

AK47_DISPLAY_EXPECTATIONS = {
    "thirdperson_righthand": {
        "rotation": [90, 0, 90],
        "translation": [0, -5.628103136663823, 1.874953754865575],
        "scale": [0.6, 0.6, 0.6],
    },
    "firstperson_righthand": {
        "rotation": [0, -55, 0],
        "translation": [-3.2281473405437806, 1.874953754865575, -4.610272189867457],
        "scale": [0.6, 0.6, 0.6],
    },
}


def validate_ak47_display(display):
    errors = []
    if not isinstance(display, dict):
        return ["AK-47 item model has no valid display transform object"]
    for transform, expected in AK47_DISPLAY_EXPECTATIONS.items():
        actual = display.get(transform)
        if not isinstance(actual, dict):
            errors.append("AK-47 item model is missing display transform: " + transform)
            continue
        for property_name, expected_value in expected.items():
            if actual.get(property_name) != expected_value:
                errors.append(
                    "AK-47 " + transform + " has incorrect " + property_name
                    + ": expected " + str(expected_value)
                    + ", found " + str(actual.get(property_name))
                )
    return errors


ATTACHMENT_FAMILIES = {
    "optic", "laser", "flashlight", "magazine", "stock",
    "barrel", "muzzle_device", "foregrip", "bayonet",
}
ATTACHMENT_MOUNT_TYPES = {
    "optic_rail", "side_rail", "magazine_well", "stock_socket",
    "barrel_socket", "muzzle", "underbarrel_rail",
}
AK47_ATTACHMENT_MOUNT_IDS = {
    "optic_top", "side_left", "side_right", "magazine_well",
    "stock_socket", "barrel_socket", "muzzle", "underbarrel_rail",
}


def validate_attachment_layout(layout):
    errors = []
    if not isinstance(layout, dict):
        return ["weapon attachment layout must be a JSON object"]
    if layout.get("weapon") != "metalcore:ak47":
        errors.append("AK-47 attachment layout has incorrect weapon id")
    if layout.get("coordinate_space") != "blockbench_pixels":
        errors.append("AK-47 attachment layout must use blockbench_pixels coordinates")
    if layout.get("origin") != [8, 8, 8]:
        errors.append("AK-47 attachment layout origin must be [8, 8, 8]")

    points = layout.get("mount_points")
    if not isinstance(points, list):
        return errors + ["AK-47 attachment layout mount_points must be an array"]

    ids = [point.get("id") for point in points if isinstance(point, dict)]
    if len(ids) != len(points):
        errors.append("AK-47 attachment layout contains a non-object mount point")
    if any(not isinstance(ident, str) for ident in ids):
        errors.append("AK-47 attachment mount point ids must be strings")
    else:
        if len(ids) != len(set(ids)):
            errors.append("AK-47 attachment layout contains duplicate mount point ids")
        if set(ids) != AK47_ATTACHMENT_MOUNT_IDS or len(points) != len(AK47_ATTACHMENT_MOUNT_IDS):
            errors.append("AK-47 attachment mount point roster does not match the approved eight points")

    for point in points:
        if not isinstance(point, dict):
            continue
        mount_id = str(point.get("id"))
        if point.get("type") not in ATTACHMENT_MOUNT_TYPES:
            errors.append("unknown attachment mount type on " + mount_id)
        for field in ("position", "rotation"):
            vector = point.get(field)
            if (
                not isinstance(vector, list) or len(vector) != 3
                or any(not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value)
                       for value in vector)
            ):
                errors.append("invalid " + field + " vector on attachment mount " + mount_id)
        accepted = point.get("accepts")
        if not isinstance(accepted, list) or not accepted:
            errors.append("attachment mount must accept at least one family: " + mount_id)
        elif len(accepted) != len(set(accepted)):
            errors.append("duplicate accepted attachment family on " + mount_id)
        else:
            for family in accepted:
                if family not in ATTACHMENT_FAMILIES:
                    errors.append("unknown attachment family on " + mount_id + ": " + str(family))

    limits = layout.get("family_limits")
    if not isinstance(limits, dict):
        errors.append("AK-47 attachment layout family_limits must be an object")
        limits = {}
    for family, limit in limits.items():
        if family not in ATTACHMENT_FAMILIES:
            errors.append("unknown attachment family limit: " + str(family))
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            errors.append("attachment family limit must be a positive integer: " + str(family))

    accepted_families = set()
    for point in points:
        if not isinstance(point, dict):
            continue
        accepted = point.get("accepts")
        if isinstance(accepted, list):
            accepted_families.update(family for family in accepted if isinstance(family, str))
    for family in accepted_families:
        if family not in limits:
            errors.append("missing attachment family limit: " + str(family))

    by_id = {point.get("id"): point for point in points if isinstance(point, dict)}
    for side_id in ("side_left", "side_right"):
        side = by_id.get(side_id)
        if side and set(side.get("accepts", [])) != {"laser", "flashlight"}:
            errors.append(side_id + " must accept exactly one laser or one flashlight")
    if limits.get("laser") != 1 or limits.get("flashlight") != 1:
        errors.append("AK-47 must allow at most one laser and one flashlight")
    underbarrel = by_id.get("underbarrel_rail")
    if underbarrel and set(underbarrel.get("accepts", [])) != {"foregrip"}:
        errors.append("AK-47 underbarrel rail must accept only a foregrip; bayonet is not approved")
    return errors


def validate_localizations(en, ru, required_keys):
    """Check locale parity, non-empty values, format placeholders, and required registry names."""
    errors=[]
    if not isinstance(en,dict) or not isinstance(ru,dict):
        return ["missing EN/RU locale files"]
    if set(en)!=set(ru):
        errors.append("EN/RU translation keys differ")
    for locale_name, locale in (("EN",en),("RU",ru)):
        for key,value in locale.items():
            if not isinstance(value,str) or not value.strip():
                errors.append(locale_name+" translation is empty or not text: "+str(key))
    for key in sorted(set(required_keys)):
        if key not in en or key not in ru:
            errors.append("missing required localization key: "+key)
    placeholder_pattern=re.compile(r"%(?:[0-9]+\$)?[a-zA-Z]")
    for key in sorted(set(en).intersection(ru)):
        if isinstance(en[key],str) and isinstance(ru[key],str):
            en_tokens=sorted(placeholder_pattern.findall(en[key]))
            ru_tokens=sorted(placeholder_pattern.findall(ru[key]))
            if en_tokens!=ru_tokens:
                errors.append("EN/RU format placeholders differ: "+key)
    return errors

def expected_texture_size(name, claude_texture_dimensions):
    if name in claude_texture_dimensions:
        return claude_texture_dimensions[name]
    if "/textures/models/armor/" in name:
        return (64, 32)
    if "/textures/mob_effect/" in name:
        return (18, 18)
    if name.endswith("/textures/item/ak47.png") or name.endswith("/textures/block/press_front.png"):
        return (32, 32)
    # User-supplied pressed-metal and alloy inventory sprites are intentionally 32x32.
    # Preserve the source PNG bytes; do not resize them to the legacy 16x16 convention.
    if "/textures/item/" in name:
        filename = name.rsplit("/", 1)[-1]
        if filename.endswith("_plate.png") or filename.endswith("_alloy.png") or filename.endswith("_alloy_plate.png"):
            return (32, 32)
    if name.endswith("/textures/block/press_front_on.png"):
        return (32, 256)
    if name.endswith("/textures/block/press_top_on.png"):
        return (16, 128)
    if name.endswith("/textures/gui/press_panel.png"):
        return (176, 86)
    if name.endswith("/textures/gui/press_arrow_full.png"):
        return (22, 15)
    if name.endswith("/textures/gui/press_energy_fill.png"):
        return (8, 53)
    if name.endswith("/textures/gui/crusher_panel.png"):
        return (176, 86)
    if name.endswith("/textures/gui/crusher_arrow_full.png"):
        return (22, 15)
    if name.endswith("/textures/gui/crusher_energy_fill.png"):
        return (13, 55)
    if name.endswith("/textures/block/crusher_top.png"):
        return (64, 64)
    if name.endswith("/textures/block/crusher_top_on.png"):
        return (64, 512)
    return (16, 16)


def validate_alloy_catalogue_counts(alloys):
    tier1 = {x["id"] for x in alloys if x.get("tier") == 1}
    tier2 = [x for x in alloys if x.get("tier") == 2]
    errors = []
    if len(alloys) != 250:
        errors.append(f"Arcon alloy catalogue must contain exactly 250 entries, found {len(alloys)}")
    if len(tier1) != 100 or len(tier2) != 150:
        errors.append(f"alloy tier counts mismatch: tier1={len(tier1)}, tier2={len(tier2)}")
    return errors


def validate_press_recipe_catalogue(archive, names, expected_count=599):
    recipe_paths = sorted(
        name for name in names
        if name.startswith("data/metalcore/recipes/press/") and name.endswith(".json")
    )
    errors = []
    if len(recipe_paths) != expected_count:
        errors.append(f"press recipe catalogue must contain {expected_count} machine recipes, found {len(recipe_paths)}")
    if any(name.startswith("data/metalcore/press_recipes/") for name in names):
        errors.append("obsolete unloaded press_recipes folder must not be packaged")
    for path in recipe_paths:
        try:
            recipe = json.loads(archive.read(path).decode("utf-8"))
            if recipe.get("type") != "metalcore:press":
                errors.append("press recipe has incorrect machine-only type: " + path)
            ingredients = recipe.get("ingredients")
            if not isinstance(ingredients, list) or not 1 <= len(ingredients) <= 9:
                errors.append("press recipe must have 1–9 shapeless ingredients: " + path)
            result = recipe.get("result")
            if not isinstance(result, dict) or not isinstance(result.get("item"), str) or not result.get("item", "").startswith("metalcore:") or result.get("count", 1) < 1:
                errors.append("press recipe has invalid result: " + path)
        except Exception as e:
            errors.append("invalid press recipe " + path + ": " + str(e))
    return errors


def validate_recipe_sets(names, metals, minerals, crystals, equipment_parts, alloys):
    recipe_prefix = "data/metalcore/recipes/"
    vanilla_recipe_ids = {
        name.rsplit("/", 1)[-1][:-5]
        for name in names
        if name.startswith(recipe_prefix)
        and "/" not in name[len(recipe_prefix):]
        and name.endswith(".json")
    }
    press_recipe_ids = {
        name.rsplit("/", 1)[-1][:-5]
        for name in names
        if name.startswith(recipe_prefix + "press/")
        and name.endswith(".json")
    }

    expected_vanilla = set()
    for metal in metals:
        ident = metal["id"]
        if ident not in {"iron", "copper", "gold"}:
            expected_vanilla.update({
                f"{ident}_ore_smelting", f"{ident}_raw_chunk_smelting",
                f"{ident}_raw_chunk_blasting", f"{ident}_ingot_to_nuggets",
                f"{ident}_nuggets_to_ingot", f"{ident}_ingots_to_block",
                f"{ident}_block_to_ingots",
            })
        if metal.get("dust"):
            expected_vanilla.add(ident + "_dust")
    expected_vanilla.update(ore["id"] + "_ore_smelting" for ore in minerals + crystals)
    expected_vanilla.add("coal_generator")
    expected_vanilla.add("metal_crafting_table")
    expected_vanilla.update(metal["id"] + "_" + part for metal in metals for part in equipment_parts)

    expected_press = {metal["id"] + "_plate" for metal in metals}
    expected_press.update(alloy["id"] + "_alloy" for alloy in alloys)
    expected_press.update(alloy["id"] + "_alloy_plate" for alloy in alloys)

    errors = []
    if vanilla_recipe_ids != expected_vanilla:
        errors.append(
            f"recipe set mismatch; missing={sorted(expected_vanilla - vanilla_recipe_ids)[:10]}, "
            f"unexpected={sorted(vanilla_recipe_ids - expected_vanilla)[:10]}"
        )
    if press_recipe_ids != expected_press:
        errors.append(
            f"press recipe set mismatch; missing={sorted(expected_press - press_recipe_ids)[:10]}, "
            f"unexpected={sorted(press_recipe_ids - expected_press)[:10]}"
        )
    for alloy in alloys:
        if alloy["id"] + "_alloy" in vanilla_recipe_ids or alloy["id"] + "_alloy_plate" in vanilla_recipe_ids:
            errors.append("alloy recipes must remain machine-only: " + alloy["id"])
    return errors



def validate_metal_crafting_table_recipe(archive, names):
    path = "data/metalcore/recipes/metal_crafting_table.json"
    if path not in names:
        return ["missing metal crafting table recipe"]
    errors = []
    try:
        recipe = json.loads(archive.read(path).decode("utf-8"))
        if recipe.get("pattern") != ["PPP", "PWP", "PPP"]:
            errors.append("metal crafting table recipe must place eight iron plates around a central crafting table")
        expected_key = {
            "P": {"item": "metalcore:iron_plate"},
            "W": {"item": "minecraft:crafting_table"},
        }
        if recipe.get("key") != expected_key:
            errors.append("metal crafting table recipe ingredients do not match the approved recipe")
        if recipe.get("result", {}).get("item") != "metalcore:metal_crafting_table":
            errors.append("metal crafting table recipe output is incorrect")
    except Exception as error:
        errors.append("invalid metal crafting table recipe: " + str(error))
    return errors


def validate(jar):
    jar=Path(jar); errors=[]
    if not jar.is_file(): return [f"JAR not found: {jar}"]
    try: z=zipfile.ZipFile(jar)
    except zipfile.BadZipFile as e: return [f"Invalid JAR: {e}"]
    with z:
        names=[x.filename for x in z.infolist()]; have=set(names)
        seen=set()
        for name in names:
            if name in seen: errors.append("duplicate ZIP entry: "+name)
            seen.add(name)
        for n in ("META-INF/mods.toml","pack.mcmeta","com/metalcore/MetalCore.class","com/metalcore/ModItems.class","com/metalcore/ModBlocks.class","com/metalcore/ModCreativeTabs.class","com/metalcore/ArconEnchantment.class","com/metalcore/ModEnchantments.class","com/metalcore/ArconEnchantmentEvents.class","com/metalcore/ArconPickaxeEnchantments.class","com/metalcore/ArconAxeEnchantments.class","com/metalcore/ArconPlacedWoodData.class","com/metalcore/mixin/DiggerItemMixin.class","com/metalcore/mixin/BlockDropResourcesMixin.class","com/metalcore/ArconBowEnchantments.class","com/metalcore/ArconCrossbowEnchantments.class","com/metalcore/ArconDamageOverTimeEffect.class","com/metalcore/ArconMobEffects.class","com/metalcore/mixin/BowItemMixin.class","com/metalcore/mixin/CrossbowItemMixin.class","com/metalcore/mixin/AbstractArrowMixin.class","com/metalcore/GeneratedCatalog.class","com/metalcore/ArconRunnerZombie.class","com/metalcore/ModEntities.class","com/metalcore/ArconClientEvents.class","com/metalcore/BoltItem.class","com/metalcore/ArconBoltEntity.class","com/metalcore/ArconBoltRenderer.class","com/metalcore/AttachmentFamily.class","com/metalcore/AttachmentMountType.class","com/metalcore/AttachmentMountPoint.class","com/metalcore/WeaponAttachmentLayout.class","com/metalcore/WeaponAttachmentLayouts.class","com/metalcore/CoalGeneratorBlock.class","com/metalcore/CoalGeneratorBlockEntity.class","com/metalcore/PressBlock.class","com/metalcore/PressBlockEntity.class","com/metalcore/PressMenu.class","com/metalcore/PressScreen.class","com/metalcore/ModRecipes.class","com/metalcore/PressRecipe.class","com/metalcore/PressRecipeSerializer.class","com/metalcore/CrusherBlock.class","com/metalcore/CrusherBlockEntity.class","com/metalcore/CrusherMenu.class","com/metalcore/CrusherScreen.class","com/metalcore/EnergyCableBlock.class","com/metalcore/EnergyCableBlockEntity.class","com/metalcore/ModBlockEntities.class","com/metalcore/CoalGeneratorMenu.class","com/metalcore/CoalGeneratorScreen.class","com/metalcore/ModMenuTypes.class","assets/metalcore/models/block/press.json","assets/metalcore/models/block/press_on.json","assets/metalcore/models/block/crusher.json","assets/metalcore/models/block/crusher_on.json","assets/metalcore/models/item/crusher.json","assets/metalcore/blockstates/crusher.json","assets/metalcore/models/item/stone_pebble.json","assets/metalcore/textures/item/stone_pebble.png","assets/metalcore/models/item/press.json","assets/metalcore/blockstates/press.json","assets/metalcore/textures/block/press_front.png","assets/metalcore/textures/block/press_back.png","assets/metalcore/textures/block/press_side.png","assets/metalcore/textures/block/press_top.png","assets/metalcore/textures/block/press_front_on.png","assets/metalcore/textures/block/press_front_on.png.mcmeta","assets/metalcore/textures/block/press_top_on.png","assets/metalcore/textures/block/press_top_on.png.mcmeta","assets/metalcore/textures/gui/press_panel.png","assets/metalcore/textures/gui/press_arrow_full.png","assets/metalcore/textures/gui/press_energy_fill.png","assets/metalcore/textures/block/crusher_front.png","assets/metalcore/textures/block/crusher_front_on.png","assets/metalcore/textures/block/crusher_back.png","assets/metalcore/textures/block/crusher_side.png","assets/metalcore/textures/block/crusher_top.png","assets/metalcore/textures/block/crusher_top_on.png","assets/metalcore/textures/block/crusher_top_on.png.mcmeta","assets/metalcore/textures/gui/crusher_panel.png","assets/metalcore/textures/gui/crusher_arrow_full.png","assets/metalcore/textures/gui/crusher_energy_fill.png","assets/metalcore/models/item/bolt.json","assets/metalcore/models/item/ak47.json","data/metalcore/weapon_attachments/ak47.json","assets/metalcore/textures/item/ak47.png","data/minecraft/tags/items/arrows.json","assets/metalcore/textures/item/bolt.png","data/metalcore/loot_tables/entities/runner_zombie.json","data/metalcore/catalog/claude_texture_manifest.json","data/metalcore/catalog/claude_full_texture_manifest.json"):
            if n not in have: errors.append("missing required entry: "+n)
        for n in names:
            if n.endswith(".json") or n=="pack.mcmeta":
                try: json.loads(z.read(n).decode("utf-8"))
                except Exception as e: errors.append(f"invalid JSON {n}: {e}")
        errors.extend(validate_press_recipe_catalogue(z, names))
        try: data=json.loads(z.read("data/metalcore/catalog/resources.json").decode("utf-8"))
        except Exception as e:
            errors.append("missing or invalid packaged catalogue: "+str(e)); return errors
        try: enchant_data=json.loads(z.read("data/metalcore/catalog/enchantments.json").decode("utf-8"))
        except Exception as e:
            errors.append("missing or invalid Arcon enchantment catalogue: "+str(e)); return errors
        if enchant_data.get("release") != "0.4.9": errors.append("packaged enchantment catalogue release is not 0.4.9")
        try:
            arrow_tag=json.loads(z.read("data/minecraft/tags/items/arrows.json").decode("utf-8"))
            if "metalcore:bolt" not in arrow_tag.get("values",[]): errors.append("custom bolt is missing from minecraft:arrows")
        except Exception as e:
            errors.append("missing or invalid minecraft:arrows item tag: "+str(e))
        enchantments=enchant_data.get("enchantments",[])
        if len(enchantments)!=36: errors.append(f"expected 36 active Arcon enchantments, found {len(enchantments)}")
        enchant_ids=[x.get("id") for x in enchantments]
        if len(enchant_ids)!=len(set(enchant_ids)): errors.append("duplicate Arcon enchantment IDs")
        allowed_categories={"armor","shield","melee","pickaxe","axe","shovel","hoe","shears","fishing_rod"}
        if any(x.get("category") in {"bow","crossbow","ranged"} for x in enchantments):
            errors.append("Arcon bow/crossbow enchantments must remain deferred")
        for enchantment in enchantments:
            if enchantment.get("category") not in allowed_categories: errors.append("invalid enchantment category: "+str(enchantment.get("id")))
            if not enchantment.get("effect") or not enchantment.get("ru") or not enchantment.get("en") or "negative" not in enchantment: errors.append("incomplete enchantment definition: "+str(enchantment.get("id")))
            if enchantment.get("max_level") not in (1,10): errors.append("invalid enchantment max level: "+str(enchantment.get("id")))
            if len(enchantment.get("values",[]))!=enchantment.get("max_level"): errors.append("incorrect level progression length: "+str(enchantment.get("id")))
        metals=data["metals"]; minerals=data["mineral_dusts"]; crystals=data["crystals"]; alloys=data["alloys"]
        if len(metals) != 99: errors.append(f"Arcon 0.5.5 requires 99 metals, found {len(metals)}")
        if len(minerals) != 24: errors.append(f"Arcon 0.5.5 requires 24 natural mineral dusts, found {len(minerals)}")
        if set(x.get("id") for x in crystals) != EXPECTED_CRYSTAL_IDS:
            missing = sorted(EXPECTED_CRYSTAL_IDS - {x.get("id") for x in crystals})
            unexpected = sorted({x.get("id") for x in crystals} - EXPECTED_CRYSTAL_IDS)
            errors.append(f"crystal roster mismatch: missing={missing}, unexpected={unexpected}")
        if any("_planetary_" in x.get("id", "") for x in crystals):
            errors.append("planet-prefixed duplicate crystal IDs are forbidden")
        if any(not m.get("dust") for m in metals): errors.append("every base metal must have a dust item")
        if any(m.get("world") != "overworld" for m in metals + minerals): errors.append("metals and natural minerals must be Overworld-only")
        if any("_planetary_" in m.get("id", "") for m in minerals): errors.append("planetary mineral duplicates are forbidden")
        errors.extend(validate_alloy_catalogue_counts(alloys))
        if len({x["id"] for x in metals+minerals+crystals+alloys}) != len(metals)+len(minerals)+len(crystals)+len(alloys):
            errors.append("duplicate resource catalogue IDs")
        tier1={x["id"] for x in alloys if x.get("tier")==1}
        tier2=[x for x in alloys if x.get("tier")==2]
        for a in alloys:
            comp=a.get("composition",[])
            if a.get("tier")==1 and (len(comp)!=2 or any(x.get("metal") not in {m["id"] for m in metals} or x.get("parts",0)<1 for x in comp)):
                errors.append("invalid first-stage alloy composition: "+a["id"])
            if a.get("tier")==2 and (len(comp)!=2 or any(x.get("alloy") not in tier1 or x.get("parts",0)<1 for x in comp) or len({x.get("alloy") for x in comp})!=2):
                errors.append("invalid second-stage alloy composition: "+a["id"])

        # Every Arcon-generated base-metal ore must use the same tier as its corresponding metal pickaxe.
        tier_entries = {tier: set(json.loads(z.read(f"data/minecraft/tags/blocks/needs_{tier}_tool.json")).get("values", []))
                        for tier in ("stone", "iron", "diamond")}
        for metal in metals:
            if metal["id"] in {"iron", "copper", "gold"}:
                continue
            expected_tier = metal.get("tool_tier")
            if expected_tier not in tier_entries:
                errors.append("invalid base metal harvest tier: " + metal["id"])
            elif "metalcore:" + metal["id"] + "_ore" not in tier_entries[expected_tier]:
                errors.append("base metal ore missing from its declared harvest tier: " + metal["id"])
            for other_tier, values in tier_entries.items():
                if other_tier != expected_tier and "metalcore:" + metal["id"] + "_ore" in values:
                    errors.append("base metal ore appears in conflicting harvest tier: " + metal["id"])
        metal_ids=[m["id"] for m in metals]; mineral_ids=[m["id"] for m in minerals]; crystal_ids=[m["id"] for m in crystals]; alloy_ids=[m["id"] for m in alloys]
        arcon_metal_ids=[m for m in metal_ids if m not in {"iron", "copper", "gold"}]
        ore_ids=arcon_metal_ids+mineral_ids+crystal_ids
        ore_blocks=[x+"_ore" for x in ore_ids]; storage=[x+"_block" for x in arcon_metal_ids]
        ordinary=[]
        for m in metal_ids:
            ordinary.append(m+"_plate")
            if m not in {"iron", "copper", "gold"}:
                ordinary += ["raw_"+m+"_chunk",m+"_ingot",m+"_nugget"]
        ordinary += [m+"_dust" for m in metal_ids if next(x for x in metals if x["id"]==m)["dust"]]
        ordinary += [m+"_dust" for m in mineral_ids]+[m+"_crystal" for m in crystal_ids]+[m+"_alloy" for m in alloy_ids]
        ordinary += [m+"_alloy_plate" for m in alloy_ids]
        equipment_parts=("helmet","chestplate","leggings","boots","sword","pickaxe","axe","shovel","hoe")
        equipment_ids=[m["id"]+"_"+part for m in metals for part in equipment_parts]
        ordinary += equipment_ids + ["ak47"]
        block_ids=ore_blocks+storage
        for ident in ordinary+block_ids:
            p=f"assets/metalcore/models/item/{ident}.json"
            if p not in have: errors.append("missing item model: "+p)
            if ident not in block_ids and f"assets/metalcore/textures/item/{ident}.png" not in have: errors.append("missing item texture: "+ident)
        for ident in block_ids:
            for p in (f"assets/metalcore/blockstates/{ident}.json",f"assets/metalcore/models/block/{ident}.json",f"assets/metalcore/textures/block/{ident}.png",f"data/metalcore/loot_tables/blocks/{ident}.json"):
                if p not in have: errors.append("missing block resource: "+p)
        # Validate the user-supplied Blockbench model export and its 32x32 UV atlas.
        try:
            ak47_model=json.loads(z.read("assets/metalcore/models/item/ak47.json"))
            if ak47_model.get("credit") != "AK-47":
                errors.append("AK-47 model credit metadata is missing")
            if ak47_model.get("texture_size") != [32,32]:
                errors.append("AK-47 model texture_size must be 32x32")
            ak47_textures=ak47_model.get("textures",{})
            if ak47_textures.get("0") != "metalcore:item/ak47" or ak47_textures.get("particle") != "metalcore:item/ak47":
                errors.append("AK-47 model texture references must use metalcore:item/ak47")
            ak47_elements=ak47_model.get("elements",[])
            if len(ak47_elements) != 31:
                errors.append("AK-47 Blockbench model must retain all 31 geometry elements")
            for element in ak47_elements:
                for face in element.get("faces",{}).values():
                    uv=face.get("uv")
                    if face.get("texture") != "#0":
                        errors.append("AK-47 face references an unexpected texture: "+str(element.get("name")))
                        break
                    if not isinstance(uv,list) or len(uv)!=4 or any(not isinstance(v,(int,float)) or v<0 or v>32 for v in uv):
                        errors.append("AK-47 face has UV coordinates outside the 32x32 atlas: "+str(element.get("name")))
                        break
            ak47_display=ak47_model.get("display",{})
            errors.extend(validate_ak47_display(ak47_display))
            if "gui" not in ak47_display:
                errors.append("AK-47 item model is missing display transform: gui")
        except Exception as e:
            errors.append("invalid AK-47 Blockbench model resources: " + str(e))
        # Validate the data-driven AK-47 attachment mount layout.
        try:
            attachment_layout=json.loads(z.read("data/metalcore/weapon_attachments/ak47.json").decode("utf-8"))
            errors.extend(validate_attachment_layout(attachment_layout))
        except Exception as e:
            errors.append("missing or invalid AK-47 attachment mount layout: " + str(e))
        # Model texture references must resolve.
        for n in names:
            if "/models/" not in n or not n.endswith(".json"): continue
            try: model=json.loads(z.read(n))
            except Exception: continue
            for value in model.get("textures",{}).values():
                if isinstance(value,str) and not value.startswith("#"):
                    ns,path=value.split(":",1) if ":" in value else ("minecraft",value)
                    if f"assets/{ns}/textures/{path}.png" not in have: errors.append(f"unresolved model texture {value} in {n}")
        tab_class=z.read("com/metalcore/ModCreativeTabs.class") if "com/metalcore/ModCreativeTabs.class" in have else b""
        for tab in CREATIVE_TAB_IDS:
            if tab.encode() not in tab_class: errors.append("missing Creative tab registry id: "+tab)
        en=json.loads(z.read("assets/metalcore/lang/en_us.json")) if "assets/metalcore/lang/en_us.json" in have else None
        ru=json.loads(z.read("assets/metalcore/lang/ru_ru.json")) if "assets/metalcore/lang/ru_ru.json" in have else None
        item_model_ids={n.rsplit("/",1)[-1][:-5] for n in names
                        if n.startswith("assets/metalcore/models/item/") and n.endswith(".json")}
        block_ids={n.rsplit("/",1)[-1][:-5] for n in names
                   if n.startswith("assets/metalcore/blockstates/") and n.endswith(".json")}
        required_locales=set()
        for ident in item_model_ids:
            key_type="block" if ident in block_ids else "item"
            required_locales.add(key_type+".metalcore."+ident)
        required_locales.update("block.metalcore."+ident for ident in block_ids)
        for ident in enchant_ids:
            required_locales.add("enchantment.metalcore."+ident)
            required_locales.add("tooltip.metalcore.enchantment.description."+ident)
        for tab in CREATIVE_TAB_IDS:
            required_locales.add("itemGroup.metalcore."+tab)
        for ident in ("bow_poison","bow_wither","bow_bleeding"):
            required_locales.add("effect.metalcore."+ident)
            if "assets/metalcore/textures/mob_effect/"+ident+".png" not in have:
                errors.append("missing bow status effect icon: "+ident)
        required_locales.add("item.metalcore.bolt")
        errors.extend(validate_localizations(en,ru,required_locales))
        if isinstance(en,dict) and isinstance(ru,dict):
            if en.get("item.metalcore.bolt") != "Crossbow Bolt" or ru.get("item.metalcore.bolt") != "Арбалетный болт":
                errors.append("missing or incorrect bolt localization")
        # Vanilla crafting and machine-only press recipes are validated separately.
        errors.extend(validate_recipe_sets(names, metals, minerals, crystals, equipment_parts, alloys))
        errors.extend(validate_metal_crafting_table_recipe(z, names))
        generator_recipe_path="data/metalcore/recipes/coal_generator.json"
        if generator_recipe_path in have:
            try:
                generator_recipe=json.loads(z.read(generator_recipe_path))
                if generator_recipe.get("pattern") != ["IOI","OBO","COC"]:
                    errors.append("coal generator recipe must use iron/obsidian, blast furnace centre, copper/obsidian/copper bottom row")
                expected_generator_key={"I":{"item":"minecraft:iron_block"},"O":{"item":"minecraft:obsidian"},
                                        "B":{"item":"minecraft:blast_furnace"},"C":{"item":"minecraft:copper_block"}}
                if generator_recipe.get("key") != expected_generator_key:
                    errors.append("coal generator recipe ingredients do not match the approved recipe")
                if generator_recipe.get("result",{}).get("item") != "metalcore:coal_generator":
                    errors.append("coal generator recipe output is incorrect")
            except Exception as error:
                errors.append("invalid coal generator recipe: "+str(error))
        for texture in ("coal_generator_front.png","coal_generator_front_on.png","coal_generator_back.png",
                        "coal_generator_top.png","coal_generator_side.png","energy_cable.png",
                        "fluid_pipe.png","gas_pipe.png","item_pipe.png"):
            if "assets/metalcore/textures/block/"+texture not in have:
                errors.append("missing industrial texture: "+texture)
        for m in metal_ids:
            expected_ingot = ("minecraft:" if m in {"iron", "copper", "gold"} else "metalcore:") + m + "_ingot"
            suffixes = ("plate",) if m in {"iron", "copper", "gold"} else ("ore_smelting","raw_chunk_smelting","raw_chunk_blasting","ingot_to_nuggets","nuggets_to_ingot","ingots_to_block","block_to_ingots","plate")
            for suffix in suffixes:
                name=f"data/metalcore/recipes/{m}_{suffix}.json"
                if name not in have: continue
                try: r=json.loads(z.read(name))
                except Exception: continue
                if suffix=="ore_smelting":
                    if r.get("type")!="minecraft:smelting" or r.get("ingredient",{}).get("item")!="metalcore:"+m+"_ore" or r.get("result")!=expected_ingot: errors.append("incorrect intact ore smelting recipe: "+name)
                elif suffix in ("raw_chunk_smelting","raw_chunk_blasting"):
                    if r.get("ingredient",{}).get("item")!="metalcore:raw_"+m+"_chunk" or r.get("result")!=expected_ingot: errors.append("incorrect smelting recipe: "+name)
                elif suffix=="plate":
                    if r.get("pattern")!=["II","II"] or r.get("key",{}).get("I",{}).get("item")!="metalcore:"+m+"_ingot" or r.get("result",{}).get("item")!="metalcore:"+m+"_plate": errors.append("incorrect temporary 2x2 plate recipe: "+name)
                elif suffix=="ingot_to_nuggets":
                    if r.get("pattern")!=["III","III","III"] or r.get("result",{}).get("item")!="metalcore:"+m+"_nugget" or r.get("result",{}).get("count")!=9: errors.append("incorrect nugget recipe: "+name)
                elif suffix=="nuggets_to_ingot":
                    if r.get("pattern")!=["NNN","NNN","NNN"] or r.get("result",{}).get("item")!=expected_ingot: errors.append("incorrect reverse nugget recipe: "+name)
                elif suffix=="ingots_to_block":
                    if r.get("result",{}).get("item")!="metalcore:"+m+"_block": errors.append("incorrect storage block recipe: "+name)
                elif suffix=="block_to_ingots":
                    if r.get("ingredients",[{}])[0].get("item")!="metalcore:"+m+"_block" or r.get("result",{}).get("count")!=9: errors.append("incorrect reverse storage recipe: "+name)
        # Natural mineral ore smelting is deterministic: one intact ore block -> one matching dust.
        for mineral in minerals:
            ident=mineral["id"]
            name=f"data/metalcore/recipes/{ident}_ore_smelting.json"
            if name not in have:
                errors.append("missing natural mineral ore smelting recipe: "+ident)
                continue
            try:
                recipe=json.loads(z.read(name))
                if (recipe.get("type")!="minecraft:smelting"
                        or recipe.get("ingredient",{}).get("item")!="metalcore:"+ident+"_ore"
                        or recipe.get("result")!="metalcore:"+ident+"_dust"
                        or recipe.get("cookingtime")!=200):
                    errors.append("natural mineral ore must smelt to exactly one matching dust: "+ident)
            except Exception as e:
                errors.append("invalid natural mineral ore smelting recipe: "+ident+": "+str(e))
        # Crystal ore smelting is deterministic: one intact ore block -> one matching crystal.
        for crystal in crystals:
            ident=crystal["id"]
            name=f"data/metalcore/recipes/{ident}_ore_smelting.json"
            if name not in have:
                errors.append("missing crystal ore smelting recipe: "+ident)
                continue
            try:
                recipe=json.loads(z.read(name))
                if (recipe.get("type")!="minecraft:smelting"
                        or recipe.get("ingredient",{}).get("item")!="metalcore:"+ident+"_ore"
                        or recipe.get("result")!="metalcore:"+ident+"_crystal"
                        or recipe.get("cookingtime")!=200):
                    errors.append("crystal ore must smelt to exactly one matching crystal: "+ident)
            except Exception as e:
                errors.append("invalid crystal ore smelting recipe: "+ident+": "+str(e))
        # Equipment crafting: each metal uses its own ingots; tool handles use vanilla sticks.
        for metal in metals:
            ident=metal["id"]
            for part in equipment_parts:
                name=f"data/metalcore/recipes/{ident}_{part}.json"
                if name not in have: continue
                try:
                    recipe=json.loads(z.read(name))
                    if recipe.get("result",{}).get("item")!="metalcore:"+ident+"_"+part:
                        errors.append("incorrect equipment recipe output: "+name)
                    if recipe.get("key",{}).get("I",{}).get("item")!=(("minecraft:" if ident in {"iron", "copper", "gold"} else "metalcore:")+ident+"_ingot"):
                        errors.append("equipment recipe does not use matching metal ingot: "+name)
                    if part in ("sword","pickaxe","axe","shovel","hoe") and recipe.get("key",{}).get("S",{}).get("item")!="minecraft:stick":
                        errors.append("tool recipe does not use vanilla stick: "+name)
                except Exception as e: errors.append("invalid equipment recipe "+name+": "+str(e))
            for layer in (1,2):
                texture=f"assets/metalcore/textures/models/armor/{ident}_layer_{layer}.png"
                if texture not in have: errors.append("missing armor layer texture: "+texture)
        # One configured feature, placed feature, modifier and loot drop per ore.
        drops={m["id"]+"_ore":"raw_"+m["id"]+"_chunk" for m in metals if m["id"] not in {"iron", "copper", "gold"}}
        drops.update({m["id"]+"_ore":m["id"]+"_dust" for m in minerals})
        drops.update({m["id"]+"_ore":m["id"]+"_crystal" for m in crystals})
        generated_ores=[m for m in metals if m["id"] not in {"iron", "copper", "gold"}]+minerals+crystals
        for ore in generated_ores:
            ident=ore["id"]; block=ident+"_ore"
            root_path=f"data/metalcore/worldgen/configured_feature/ore_{ident}.json"
            placed_path=f"data/metalcore/worldgen/placed_feature/ore_{ident}.json"
            modifier_path=f"data/metalcore/forge/biome_modifier/ore_{ident}.json"
            for p in (root_path,placed_path,modifier_path):
                if p not in have: errors.append("missing worldgen resource: "+p)
            if root_path in have:
                try:
                    root=json.loads(z.read(root_path))
                    if root.get("type")!="minecraft:random_selector": errors.append("ore must use random vein-size selector: "+ident)
                    config=root.get("config",{})
                    features=config.get("features",[])
                    expected_chances=[1/8,1/7,1/6,1/5,1/4,1/3,1/2]
                    if len(features)!=7 or [x.get("chance") for x in features]!=expected_chances:
                        errors.append("ore random selector must provide equal 1..8 vein-size chances: "+ident)
                    if config.get("default")!="metalcore:ore_"+ident+"_size_8": errors.append("ore random selector default must be size 8: "+ident)
                    if [x.get("feature") for x in features] != ["metalcore:ore_"+ident+"_size_"+str(size) for size in range(1,8)]:
                        errors.append("ore random selector references incorrect placed-feature variants: "+ident)
                    for size in range(1,9):
                        variant=f"data/metalcore/worldgen/configured_feature/ore_{ident}_size_{size}.json"
                        placed_variant=f"data/metalcore/worldgen/placed_feature/ore_{ident}_size_{size}.json"
                        if variant not in have:
                            errors.append("missing ore vein-size configured feature: "+variant)
                            continue
                        feature=json.loads(z.read(variant))
                        if feature.get("type")!="minecraft:ore" or feature.get("config",{}).get("size")!=size:
                            errors.append("incorrect ore vein-size configured feature: "+variant)
                        targets=feature.get("config",{}).get("targets",[])
                        if not targets or targets[0].get("state",{}).get("Name")!="metalcore:"+block:
                            errors.append("ore vein-size configured feature targets wrong block: "+variant)
                        if placed_variant not in have:
                            errors.append("missing ore vein-size placed feature: "+placed_variant)
                        else:
                            placed_size=json.loads(z.read(placed_variant))
                            if placed_size.get("feature")!="metalcore:ore_"+ident+"_size_"+str(size) or placed_size.get("placement")!=[]:
                                errors.append("incorrect ore vein-size placed feature wrapper: "+placed_variant)
                except Exception as e: errors.append("invalid ore random selector: "+ident+": "+str(e))
            if placed_path in have:
                try:
                    placed=json.loads(z.read(placed_path))
                    if placed.get("feature")!="metalcore:ore_"+ident: errors.append("placed feature points to wrong selector: "+ident)
                    placement=placed.get("placement",[])
                    count=next((x.get("count") for x in placement if x.get("type")=="minecraft:count"),None)
                    rarity=next((x.get("chance") for x in placement if x.get("type")=="minecraft:rarity_filter"),None)
                    if count!=ore.get("attempts") or rarity!=ore.get("rarity"):
                        errors.append("ore placement frequency differs from catalogue: "+ident)
                except Exception as e: errors.append("invalid placed ore feature: "+ident+": "+str(e))
            loot_path=f"data/metalcore/loot_tables/blocks/{block}.json"
            if loot_path in have:
                try:
                    loot=json.loads(z.read(loot_path))
                    if "metalcore:"+drops[block] not in json.dumps(loot): errors.append("incorrect ore drop: "+block)
                    if ident in {m["id"] for m in minerals}:
                        expected_mineral_loot={
                            "type":"minecraft:block",
                            "pools":[{"rolls":1,"entries":[
                                {"type":"minecraft:item","name":"metalcore:"+ident+"_dust","weight":80,
                                 "functions":[{"function":"minecraft:set_count","count":1}]},
                                {"type":"minecraft:item","name":"metalcore:"+ident+"_dust","weight":15,
                                 "functions":[{"function":"minecraft:set_count","count":2}]},
                                {"type":"minecraft:item","name":"metalcore:"+ident+"_dust","weight":5,
                                 "functions":[{"function":"minecraft:set_count","count":3}]}
                            ]}]
                        }
                        if loot != expected_mineral_loot:
                            errors.append("mineral ore must use fixed 80/15/5 dust distribution: "+ident)
                    if ident in {x["id"] for x in crystals}:
                        expected_crystal_loot={
                            "type":"minecraft:block",
                            "pools":[{"rolls":1,"entries":[
                                {"type":"minecraft:item","name":"metalcore:"+ident+"_crystal","weight":80,
                                 "functions":[{"function":"minecraft:set_count","count":1}]},
                                {"type":"minecraft:item","name":"metalcore:"+ident+"_crystal","weight":15,
                                 "functions":[{"function":"minecraft:set_count","count":2}]},
                                {"type":"minecraft:item","name":"metalcore:"+ident+"_crystal","weight":5,
                                 "functions":[{"function":"minecraft:set_count","count":3}]}
                            ]}]
                        }
                        if loot != expected_crystal_loot:
                            errors.append("crystal ore must use fixed 80/15/5 crystal distribution: "+ident)
                except Exception as e:
                    errors.append("invalid ore loot table: "+block+": "+str(e))
        for planet in ("moon","mars","venus","mercury"):
            for p in (f"data/metalcore/tags/worldgen/biome/planet/{planet}.json",f"data/metalcore/tags/blocks/planet/{planet}_host.json"):
                if p not in have: errors.append("missing planet tag: "+p)
        # Every active texture source PNG must be present in the JAR byte-for-byte.
        # The dedicated dust pack supersedes the legacy dust icons in the resource pack.
        full_manifest_path="data/metalcore/catalog/claude_full_texture_manifest.json"
        full_texture_destinations=set()
        claude_texture_dimensions={}
        try:
            full_manifest=json.loads(z.read(full_manifest_path).decode("utf-8"))
            full_entries=full_manifest.get("entries",[])
            if full_manifest.get("schema_version")!=1:
                errors.append("unsupported full Claude texture manifest schema")
            if (
                full_manifest.get("source_sha256")!="5fbc12b63462ba99e184b17cde5c9292b63a602c70be20f2ba79f3bdc91ae39b"
                or full_manifest.get("source_pngs")!=1779
                or full_manifest.get("copied_pngs")!=1779
                or full_manifest.get("family_png_counts")!={"metal":1683,"mineral":48,"crystal":48}
            ):
                errors.append("full Claude texture manifest has incorrect archive hash or PNG counts")
            if (
                set(full_manifest.get("metal_ids",[]))!={item["id"] for item in metals}
                or set(full_manifest.get("mineral_ids",[]))!={item["id"] for item in minerals}
                or set(full_manifest.get("crystal_ids",[]))!={item["id"] for item in crystals}
                or full_manifest.get("alloys_and_pressed_metal_sheets_included") is not False
            ):
                errors.append("full Claude texture manifest has incorrect material rosters or includes out-of-scope assets")
            expected_full_destinations=set()
            for metal in metals:
                ident=metal["id"]
                expected_full_destinations.update(
                    f"assets/metalcore/textures/item/{ident}_{suffix}.png"
                    for suffix in ("ingot","nugget","dust","sword","pickaxe","axe","shovel","hoe",
                                   "boots","leggings","chestplate","helmet")
                )
                expected_full_destinations.add(f"assets/metalcore/textures/item/raw_{ident}_chunk.png")
                expected_full_destinations.update({
                    f"assets/metalcore/textures/block/{ident}_ore.png",
                    f"assets/metalcore/textures/block/{ident}_block.png",
                    f"assets/metalcore/textures/models/armor/{ident}_layer_1.png",
                    f"assets/metalcore/textures/models/armor/{ident}_layer_2.png",
                })
            for mineral in minerals:
                ident=mineral["id"]
                expected_full_destinations.update({
                    f"assets/metalcore/textures/block/{ident}_ore.png",
                    f"assets/metalcore/textures/item/{ident}_dust.png",
                })
            for crystal in crystals:
                ident=crystal["id"]
                expected_full_destinations.update({
                    f"assets/metalcore/textures/block/{ident}_ore.png",
                    f"assets/metalcore/textures/item/{ident}_crystal.png",
                })
            full_destinations=[entry.get("destination") for entry in full_entries]
            if (
                len(full_entries)!=1779
                or len(full_destinations)!=len(set(full_destinations))
                or set(full_destinations)!=expected_full_destinations
            ):
                errors.append("full Claude texture manifest does not cover the exact Arcon texture roster")
            for entry in full_entries:
                destination=entry.get("destination")
                expected_hash=entry.get("sha256")
                if not isinstance(destination,str) or not destination.startswith("assets/metalcore/textures/"):
                    errors.append("invalid destination in full Claude texture manifest")
                    continue
                full_texture_destinations.add(destination)
                dimensions=(entry.get("width"),entry.get("height"))
                if not all(isinstance(value,int) and value>0 for value in dimensions):
                    errors.append("invalid dimensions in full Claude texture manifest: "+destination)
                else:
                    claude_texture_dimensions[destination]=dimensions
                if destination not in have:
                    errors.append("missing full Claude texture in JAR: "+destination)
                elif hashlib.sha256(z.read(destination)).hexdigest()!=expected_hash:
                    errors.append("full Claude texture bytes differ from source archive: "+destination)
        except Exception as e:
            errors.append("missing or invalid full Claude texture manifest: "+str(e))
        manifest_path="data/metalcore/catalog/claude_texture_manifest.json"
        try:
            manifest=json.loads(z.read(manifest_path).decode("utf-8"))
            entries=manifest.get("entries",[])
            if manifest.get("schema_version")!=2: errors.append("unsupported Claude texture manifest schema")
            if (
                manifest.get("resource_pngs")!=534
                or manifest.get("tool_pngs")!=445
                or manifest.get("dust_pngs")!=123
                or manifest.get("copied_pngs")!=1013
                or manifest.get("superseded_resource_dust_pngs")!=89
            ):
                errors.append("Claude texture manifest has incorrect source PNG counts")
            if len(manifest.get("material_ids",[]))!=89: errors.append("Claude texture manifest must preserve all 89 legacy material IDs")
            if len(manifest.get("dust_metal_ids",[]))!=99: errors.append("Claude dust manifest must include all 99 metal dust IDs")
            if len(manifest.get("dust_mineral_ids",[]))!=24: errors.append("Claude dust manifest must include all 24 mineral dust IDs")
            if len(entries)!=1013: errors.append("Claude texture manifest must list all 1013 active PNGs")
            destinations=[entry.get("destination") for entry in entries]
            if len(destinations)!=len(set(destinations)): errors.append("duplicate destination in Claude texture manifest")
            for entry in entries:
                destination=entry.get("destination")
                expected_hash=entry.get("sha256")
                if not isinstance(destination,str) or not destination.startswith("assets/metalcore/textures/"):
                    errors.append("invalid destination in Claude texture manifest")
                    continue
                dimensions=(entry.get("width"),entry.get("height"))
                if not all(isinstance(value,int) and value>0 for value in dimensions):
                    errors.append("invalid dimensions in Claude texture manifest: "+destination)
                elif destination not in full_texture_destinations:
                    claude_texture_dimensions[destination]=dimensions
                if destination not in have:
                    errors.append("missing Claude texture in JAR: "+destination)
                elif destination not in full_texture_destinations and hashlib.sha256(z.read(destination)).hexdigest()!=expected_hash:
                    errors.append("Claude texture bytes differ from source archive: "+destination)
            expected_archives={
                "resources":"4d4f6b72d0f951ee0950e3bd64996115ebf3fc13204f638ca5a69a783009c1b3",
                "tools":"06877d8af3e4169258dfe89f5ed0778a7c7675603f6b01024e74ef3c6441e996",
                "dust":"97d56524a78a8d3481a25d30f119a81936ab05babcd3858ee62cddcc17fd2b88",
            }
            for key,expected_hash in expected_archives.items():
                if manifest.get("source_archives",{}).get(key,{}).get("sha256")!=expected_hash:
                    errors.append("Claude "+key+" archive SHA-256 does not match the approved source")
        except Exception as e:
            errors.append("missing or invalid Claude texture manifest: "+str(e))
        expected_press_animation_metadata = {
            "assets/metalcore/textures/block/press_front_on.png.mcmeta":
                {"animation": {"frametime": 3, "interpolate": True}},
            "assets/metalcore/textures/block/press_top_on.png.mcmeta":
                {"animation": {"frametime": 3, "interpolate": False}},
            "assets/metalcore/textures/block/crusher_top_on.png.mcmeta":
                {"animation": {"frametime": 2}},
        }
        for metadata_path, expected_metadata in expected_press_animation_metadata.items():
            try:
                actual_metadata=json.loads(z.read(metadata_path).decode("utf-8"))
                if actual_metadata != expected_metadata:
                    errors.append("press animation metadata differs from approved source: "+metadata_path)
            except Exception as e:
                errors.append("invalid press animation metadata "+metadata_path+": "+str(e))
        # Inventory, ore, dust and tool sprites are 16x16; storage blocks are 32x32.
        for n in names:
            if n.startswith("assets/metalcore/textures/") and n.endswith(".png"):
                try:
                    h=z.read(n)[:24]
                    expected_size=expected_texture_size(n,claude_texture_dimensions)
                    actual_size = struct.unpack(">II", h[16:24]) if h[:8] == b"\x89PNG\r\n\x1a\n" else None
                    if actual_size != expected_size:
                        errors.append("texture has incorrect dimensions (expected "+str(expected_size)+", found "+str(actual_size)+"): "+n)
                    if n.endswith("/textures/item/ak47.png"):
                        with Image.open(BytesIO(z.read(n))) as ak47_texture:
                            ak47_texture.verify()
                except Exception: errors.append("invalid texture: "+n)
        # Alloys are machine products, never natural ore blocks or vanilla crafting-table recipes.
        for a in alloys:
            if a["id"]+"_ore" in ore_blocks: errors.append("alloy cannot be a natural ore: "+a["id"])
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("jar",type=Path); args=p.parse_args()
    errors=validate(args.jar)
    if errors:
        print("Arcon validation FAILED:",file=sys.stderr)
        for e in errors: print(" - "+e,file=sys.stderr)
        return 1
    print("Arcon validation PASSED:",args.jar); return 0
if __name__=="__main__": raise SystemExit(main())
