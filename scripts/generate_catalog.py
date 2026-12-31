#!/usr/bin/env python3
"""Build the Arcon 0.4.x resource catalogue, registrations, JSON data and 16x16 textures."""
import base64, binascii, json, colorsys, math, shutil
from pathlib import Path, PurePosixPath
import catalogue_sources
import content_pipeline
from PIL import Image, ImageDraw
from claude_armor import ARCHIVE_PATH, apply_claude_armor
from claude_texture_packs import (
    RESOURCE_ARCHIVE_PATH, TOOL_ARCHIVE_PATH, EXPECTED_ARCHIVE_HASHES,
    DUST_ARCHIVE_PATH, EXPECTED_DUST_ARCHIVE_SHA256, apply_claude_texture_packs,
)
from claude_full_texture_pack import (
    ARCHIVE_PATH as FULL_TEXTURE_ARCHIVE_PATH,
    EXPECTED_SHA256 as FULL_TEXTURE_ARCHIVE_SHA256,
    apply_full_texture_pack,
)
from texture_overlays import apply_texture_overlays

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"build/generated/resources/catalog"
JAVA=ROOT/"build/generated/sources/catalog/java/com/metalcore/GeneratedCatalog.java"
CONTENT_JAVA=ROOT/"build/generated/sources/catalog/java/com/metalcore/GeneratedContentCatalog.java"
REF=ROOT/"assets/reference"
METAL_CATALOGUE_FILE=ROOT/"src/main/resources/data/metalcore/catalog/metals.json"
ALLOY_COMPATIBILITY_FILE=ROOT/"src/main/resources/data/metalcore/catalog/alloy_compatibility.json"
ALLOY_PROPERTY_TAGS={"structural","lightweight","wear_resistant","corrosion_resistant","heat_resistant","conductive","magnetic","refractory","chemical_resistant"}
MINERAL_CATALOGUE_FILE=ROOT/"src/main/resources/data/metalcore/catalog/mineral_dusts.json"
CRYSTAL_CATALOGUE_FILE=ROOT/"src/main/resources/data/metalcore/catalog/crystals.json"
ENCHANTMENT_CATALOGUE_FILE=ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json"
METAL_EQUIPMENT_CATALOGUE_FILE=ROOT/"src/main/resources/data/metalcore/catalog/metal_equipment.json"


ALLOY_ROWS="""tin_zinc|Оловянно-цинковый сплав|Tin-Zinc Alloy|tin:1,zinc:1
zinc_nickel|Цинк-никелевый сплав|Zinc-Nickel Alloy|zinc:2,nickel:1
chromium_nickel_titanium|Хром-никель-титановый сплав|Chromium-Nickel-Titanium Alloy|chromium:2,nickel:1,titanium:1
vanadium_molybdenum_chromium|Ванадий-молибден-хромовый сплав|Vanadium-Molybdenum-Chromium Alloy|vanadium:1,molybdenum:1,chromium:1
duralumin|Дюралюминий|Duralumin|aluminum:3,magnesium:1
aluminum_magnesium|Алюминий-магниевый сплав|Aluminum-Magnesium Alloy|aluminum:2,magnesium:1
nickel_zinc_cobalt|Никель-цинк-кобальтовый сплав|Nickel-Zinc-Cobalt Alloy|nickel:2,zinc:1,cobalt:1
bismuth_silver|Висмут-серебряный сплав|Bismuth-Silver Alloy|silver:2,bismuth:1
nichrome|Нихром|Nichrome|nickel:2,chromium:1
nickel_cobalt|Никель-кобальтовый сплав|Nickel-Cobalt Alloy|nickel:2,cobalt:1
nickel_cobalt_tungsten|Никель-кобальт-вольфрамовый сплав|Nickel-Cobalt-Tungsten Alloy|nickel:2,cobalt:1,tungsten:1
alnico|Альнико|Alnico|aluminum:1,nickel:1,cobalt:2
titanium_aluminide|Титаналюм|Titanium Aluminide|titanium:1,aluminum:1
titanium_niobium|Титан-ниобий|Titanium Niobium|titanium:2,niobium:1
zircaloy|Циркалой|Zircaloy|zirconium:3,tin:1
stellite|Стеллит|Stellite|cobalt:3,chromium:1
hastelloy|Хастеллой|Hastelloy|nickel:3,molybdenum:1,chromium:1
nickel_cobalt_rich|Высоконикелевый кобальтовый сплав|Nickel-Cobalt Rich Alloy|nickel:3,cobalt:1
nichrome_80|Нихром-80|Nichrome 80|nickel:4,chromium:1
cobalt_vanadium|Кобальт-ванадиевый сплав|Cobalt-Vanadium Alloy|cobalt:3,vanadium:1
mischmetal|Мишметалл|Mischmetal|cerium:2,lanthanum:1
superalloy_x|Суперсплав X|Superalloy X|rhenium:1,tungsten:1,nickel:2
osmiridium|Осмиридий|Osmiridium|osmium:1,iridium:1
platinum_iridium|Платиноиридий|Platinum Iridium|platinum:3,iridium:1
palladium_silver|Палладиевое серебро|Palladium Silver|palladium:1,silver:2
bismuth_telluride|Теллурид висмута|Bismuth Telluride|bismuth:2,tellurium:3
lead_free_solder|Бессвинцовый припой|Lead-free Solder|tin:2,bismuth:1
tungsten_cobalt|Вольфрам-кобальтовый сплав|Tungsten-Cobalt Alloy|tungsten:3,cobalt:1
rhenium_tungsten|Рений-вольфрам|Rhenium Tungsten|rhenium:1,tungsten:2
vanadium_titanium|Ванадий-титан|Vanadium Titanium|vanadium:1,titanium:2
magnesium_lithium|Магний-литий|Magnesium Lithium|magnesium:3,lithium:1
rare_earth_alloy|Редкоземельный сплав|Rare-earth Alloy|neodymium:2,samarium:1,dysprosium:1"""

WORLD={
 "overworld":("minecraft:is_overworld","minecraft:stone_ore_replaceables",-48,64),
 "nether":("minecraft:is_nether","minecraft:base_stone_nether",8,120),
 "end":("minecraft:is_end","metalcore:planet/end_host",0,120),
 "moon":("metalcore:planet/moon","metalcore:planet/moon_host",-48,80),
 "mars":("metalcore:planet/mars","metalcore:planet/mars_host",-32,96),
 "venus":("metalcore:planet/venus","metalcore:planet/venus_host",-16,112),
 "mercury":("metalcore:planet/mercury","metalcore:planet/mercury_host",-64,48)}

def rows(source):
    return [line.split("|") for line in source.strip().splitlines() if line.strip()]

# Source-data loading lives in catalogue_sources; wrappers preserve the legacy API.
def load_mineral_catalogue(path=None):
    return catalogue_sources.load_mineral_catalogue(
        path if path is not None else MINERAL_CATALOGUE_FILE
    )


def load_crystal_catalogue(path=None):
    return catalogue_sources.load_crystal_catalogue(
        path if path is not None else CRYSTAL_CATALOGUE_FILE,
        world_definitions=WORLD,
    )


def load_metal_equipment_catalogue(path=None):
    return catalogue_sources.load_metal_equipment_catalogue(
        path if path is not None else METAL_EQUIPMENT_CATALOGUE_FILE
    )


def load_metal_catalogue(path=None):
    return catalogue_sources.load_metal_catalogue(
        path if path is not None else METAL_CATALOGUE_FILE,
        world_definitions=WORLD,
        alloy_property_tags=ALLOY_PROPERTY_TAGS,
    )


def load_alloy_compatibility_catalogue(path=None):
    return catalogue_sources.load_alloy_compatibility_catalogue(
        path if path is not None else ALLOY_COMPATIBILITY_FILE,
        alloy_property_tags=ALLOY_PROPERTY_TAGS,
    )


def find_compatible_alloy_candidates(materials, rules):
    return catalogue_sources.find_compatible_alloy_candidates(materials, rules)


ENCHANTMENT_CATEGORIES = catalogue_sources.ENCHANTMENT_CATEGORIES


def load_enchantment_catalogue(path=None):
    return catalogue_sources.load_enchantment_catalogue(
        path if path is not None else ENCHANTMENT_CATALOGUE_FILE
    )


def colour(i,s=0.42,v=0.86):
    r,g,b=colorsys.hsv_to_rgb((i*0.61803398875)%1,s,v)
    return "#%02X%02X%02X"%(int(r*255),int(g*255),int(b*255))
def write_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def item_ref(i): return {"item":i if ":" in i else "metalcore:"+i}
def shaped(pattern,key,result,count=1):
    return {"type":"minecraft:crafting_shaped","pattern":pattern,"key":key,"result":{"item":result if ":" in result else "metalcore:"+result,"count":count}}
def shapeless(inputs,result,count=1,recipe_type="minecraft:crafting_shapeless"):
    return {"type":recipe_type,"ingredients":[item_ref(x) for x in inputs],"result":{"item":result if ":" in result else "metalcore:"+result,"count":count}}
def item_model(i):
    # Vanilla generated sprites use Minecraft's default display transforms.
    write_json(OUT/f"assets/metalcore/models/item/{i}.json",{
        "parent":"minecraft:item/generated",
        "textures":{"layer0":f"metalcore:item/{i}"}
    })
def block_model(i, texture=None):
    texture=texture or f"metalcore:block/{i}"
    write_json(OUT/f"assets/metalcore/blockstates/{i}.json",{"variants":{"":{"model":f"metalcore:block/{i}"}}})
    write_json(OUT/f"assets/metalcore/models/block/{i}.json",{"parent":"minecraft:block/cube_all","textures":{"all":texture}})
    write_json(OUT/f"assets/metalcore/models/item/{i}.json",{"parent":f"metalcore:block/{i}"})
ORE_DROP_WEIGHTS = ((1, 80), (2, 15), (3, 5))

def loot(i,drop,weighted_counts=None):
    if weighted_counts:
        entries=[
            {"type":"minecraft:item","name":"metalcore:"+drop,"weight":weight,
             "functions":[{"function":"minecraft:set_count","count":count}]}
            for count,weight in weighted_counts
        ]
    else:
        entries=[{"type":"minecraft:item","name":"metalcore:"+drop}]
    write_json(OUT/f"data/metalcore/loot_tables/blocks/{i}.json",{"type":"minecraft:block","pools":[{"rolls":1,"entries":entries}]})
def loot_ore(block,drop,weighted_counts=None):
    silk_touch={
        "condition":"minecraft:match_tool",
        "predicate":{"enchantments":[{"enchantment":"minecraft:silk_touch","levels":{"min":1}}]},
    }
    normal_drop={"condition":"minecraft:inverted","term":silk_touch}
    entries=[{
        "type":"minecraft:item","name":"metalcore:"+block,
        "conditions":[silk_touch],
    }]
    if weighted_counts:
        entries.extend({
            "type":"minecraft:item","name":"metalcore:"+drop,"weight":weight,
            "functions":[{"function":"minecraft:set_count","count":count}],
            "conditions":[normal_drop],
        } for count,weight in weighted_counts)
    else:
        entries.append({
            "type":"minecraft:item","name":"metalcore:"+drop,
            "conditions":[normal_drop],
        })
    write_json(OUT/f"data/metalcore/loot_tables/blocks/{block}.json",{
        "type":"minecraft:block","pools":[{"rolls":1,"entries":entries}]
    })

def worldgen(ore,block):
    ident=ore["id"]
    configured=OUT/"data/metalcore/worldgen/configured_feature"
    placed=OUT/"data/metalcore/worldgen/placed_feature"
    target={"target":{"predicate_type":"minecraft:tag_match","tag":ore["host_tag"]},"state":{"Name":"metalcore:"+block}}
    # RandomSelectorConfiguration resolves its choices from the placed_feature registry.
    # Each size-specific placed feature wraps one configured ore feature without extra placement modifiers.
    selector_features=[]
    for size in range(1,9):
        variant=f"ore_{ident}_size_{size}"
        write_json(configured/f"{variant}.json",{"type":"minecraft:ore","config":{"size":size,"discard_chance_on_air_exposure":0.0,"targets":[target]}})
        write_json(placed/f"{variant}.json",{"feature":"metalcore:"+variant,"placement":[]})
        if size < 8:
            selector_features.append({"chance":1/(9-size),"feature":"metalcore:"+variant})
    write_json(configured/f"ore_{ident}.json",{"type":"minecraft:random_selector","config":{"features":selector_features,"default":"metalcore:ore_"+ident+"_size_8"}})
    write_json(placed/f"ore_{ident}.json",{"feature":"metalcore:ore_"+ident,"placement":[{"type":"minecraft:count","count":ore["attempts"]},{"type":"minecraft:in_square"},{"type":"minecraft:rarity_filter","chance":ore["rarity"]},{"type":"minecraft:height_range","height":{"type":"minecraft:uniform","min_inclusive":{"absolute":ore["y_min"]},"max_inclusive":{"absolute":ore["y_max"]}}},{"type":"minecraft:biome"}]})
    write_json(OUT/f"data/metalcore/forge/biome_modifier/ore_{ident}.json",{"type":"forge:add_features","biomes":"#"+ore["biome_tag"] if ":" in ore["biome_tag"] and not ore["biome_tag"].startswith("#") else ore["biome_tag"],"features":"metalcore:ore_"+ident,"step":"underground_ores"})

def validate(data):
    ids=[]
    for group in ("metals","mineral_dusts","crystals","alloys"):
        ids.extend(x["id"] for x in data[group])
    if len(ids)!=len(set(ids)): raise ValueError("duplicate resource catalogue ID")
    metal_ids={x["id"] for x in data["metals"]}
    for group in ("metals","mineral_dusts","crystals"):
        for ore in data[group]:
            if ore["world"] not in WORLD or ore["y_min"]>=ore["y_max"] or ore["vein_size_min"]!=1 or ore["vein_size_max"]!=8 or min(ore["attempts"],ore["rarity"])<1: raise ValueError("invalid ore worldgen: "+ore["id"])
    for metal in data["metals"]:
        if metal.get("plate_ingot_cost") not in (3, 6, 9):
            raise ValueError("invalid plate ingot cost: " + metal["id"])
    tier1=[a for a in data["alloys"] if a["tier"] == 1]
    tier2=[a for a in data["alloys"] if a["tier"] == 2]
    if len(tier1) != 100 or len(tier2) != 150:
        raise ValueError("alloy catalogue must contain exactly 100 tier-1 and 150 tier-2 alloys")
    first_pairs=[]
    for alloy in tier1:
        if len(alloy["composition"]) != 2 or any(x["metal"] not in metal_ids or x["parts"]<1 for x in alloy["composition"]):
            raise ValueError("invalid tier-1 alloy composition: "+alloy["id"])
        first_pairs.append(tuple(sorted(x["metal"] for x in alloy["composition"])))
    if len(first_pairs) != len(set(first_pairs)):
        raise ValueError("duplicate unordered tier-1 alloy pair")
    first_ids={a["id"] for a in tier1}
    for alloy in tier2:
        if len(alloy["composition"]) != 2 or any(x["alloy"] not in first_ids or x["parts"]<1 for x in alloy["composition"]):
            raise ValueError("invalid tier-2 alloy composition: "+alloy["id"])

def make_java(data):
    def list_java(values): return ",\n        ".join('"'+x+'"' for x in values)
    def java_float(value): return f"{float(value):.8g}F"
    metals=[x["id"] for x in data["metals"]]
    equipment_rows=[]
    for metal in data["metals"]:
        stats=metal["equipment"]
        defense=stats["defense"]
        values=(stats["harvest_level"],stats["enchantability"],stats["armor_multiplier"],stats["durability"],
                java_float(stats["mining_speed"]),java_float(stats["attack_bonus"]),
                java_float(stats["toughness"]),java_float(stats["knockback"]),
                defense[0],defense[1],defense[2],defense[3])
        equipment_rows.append('Map.entry("%s", new EquipmentStats(%s))' % (
            metal["id"], ", ".join(str(value) for value in values)
        ))
    equipment_java=",\n        ".join(equipment_rows)
    metal_dusts=[x["id"] for x in data["metals"] if x["dust"]]
    vanilla_base_metals=[x["id"] for x in data["metals"] if x["vanilla_base"]]
    minerals=[x["id"] for x in data["mineral_dusts"]]
    crystals=[x["id"] for x in data["crystals"]]
    alloys=[x["id"] for x in data["alloys"]]
    ore_rows=[]
    for group,drop_suffix in ((data["metals"],"raw_chunk"),(data["mineral_dusts"],"dust"),(data["crystals"],"crystal")):
        for ore in group:
            if group is data["metals"] and not ore["ore_enabled"]:
                continue
            drop=("raw_"+ore["id"]+"_chunk") if drop_suffix=="raw_chunk" else ore["id"]+"_"+drop_suffix
            ore_rows.append((ore["id"]+"_ore",drop,ore["hardness"],ore["resistance"],ore["tool_tier"]))
    ore_java=",\n        ".join('new Ore("%s", "%s", %.2fF, %.2fF, "%s")'%x for x in ore_rows)
    JAVA.parent.mkdir(parents=True,exist_ok=True)
    JAVA.write_text("""package com.metalcore;
import java.util.List;
import java.util.Map;
/** Generated from the Arcon catalogue. */
public final class GeneratedCatalog {
 public record Ore(String blockId,String dropId,float hardness,float resistance,String toolTier) {}
 public record EquipmentStats(int harvestLevel,int enchantability,int armorMultiplier,int durability,
     float miningSpeed,float attackBonus,float toughness,float knockback,
     int helmetDefense,int chestplateDefense,int leggingsDefense,int bootsDefense) {}
 public static final Map<String, EquipmentStats> METAL_EQUIPMENT=Map.ofEntries(
        """+equipment_java+""");
 public static final List<String> METALS=List.of(
        """+list_java(metals)+""");
 public static final List<String> VANILLA_BASE_METALS=List.of(
        """+list_java(vanilla_base_metals)+""");
 public static final List<String> METAL_DUSTS=List.of(
        """+list_java(metal_dusts)+""");
 public static final List<String> MINERAL_DUSTS=List.of(
        """+list_java(minerals)+""");
 public static final List<String> CRYSTALS=List.of(
        """+list_java(crystals)+""");
 public static final List<String> ALLOYS=List.of(
        """+list_java(alloys)+""");
 public static final List<Ore> ORES=List.of(
        """+ore_java+""");
 private GeneratedCatalog() {}
}
""",encoding="utf-8")
    make_content_java(data)

def make_content_java(data):
    content=data["content"]
    items=[]
    for entry in content["items"]:
        path=entry["registry_id"].split(":",1)[1]
        items.append('values.add(new Item("%s", "%s"));' % (path, entry["creative_tab"]))
    blocks=[]
    for entry in content["blocks"]:
        path=entry["registry_id"].split(":",1)[1]
        tool_tier="null" if entry["tool_tier"] is None else '"'+entry["tool_tier"]+'"'
        blocks.append('values.add(new Block("%s", "%s", %.8gF, %.8gF, "%s", %s));' % (
            path, entry["creative_tab"], entry["hardness"], entry["resistance"], entry["sound"], tool_tier))

    def chunk_methods(kind, statements, chunk_size=200):
        methods=[]
        for index in range(0,len(statements),chunk_size):
            method_name=f"add{kind}{index//chunk_size}"
            body="\n".join("  "+line for line in statements[index:index+chunk_size])
            methods.append(f" private static void {method_name}(List<{kind[:-1]}> values) {{\n{body}\n }}")
        return methods, [f"  add{kind}{index} (values);" for index in range((len(statements)+chunk_size-1)//chunk_size)]

    item_methods,item_calls=chunk_methods("Items",items)
    block_methods,block_calls=chunk_methods("Blocks",blocks)
    CONTENT_JAVA.parent.mkdir(parents=True,exist_ok=True)
    source="""package com.metalcore;
import java.util.ArrayList;
import java.util.List;
/** Generated from data/metalcore/catalog/content.json. */
public final class GeneratedContentCatalog {
 public record Item(String id, String creativeTab) {}
 public record Block(String id, String creativeTab, float hardness, float resistance, String sound, String toolTier) {}
 public static final List<Item> ITEMS=createItems();
 public static final List<Block> BLOCKS=createBlocks();
 private static List<Item> createItems() {
  List<Item> values=new ArrayList<>(%d);
%s
  return List.copyOf(values);
 }
 private static List<Block> createBlocks() {
  List<Block> values=new ArrayList<>(%d);
%s
  return List.copyOf(values);
 }
%s
%s
 private GeneratedContentCatalog() {}
}
""" % (
        len(items), "\n".join(item_calls),
        len(blocks), "\n".join(block_calls),
        "\n".join(item_methods), "\n".join(block_methods),
    )
    CONTENT_JAVA.write_text(source,encoding="utf-8")

def gen_resources(data):
    if OUT.exists(): shutil.rmtree(OUT)
    en={"itemGroup.metalcore.industrial_blocks":"Arcon | Industrial Blocks","itemGroup.metalcore.pipes":"Arcon | Pipes","item.metalcore.coal_generator":"Coal Generator","item.metalcore.energy_cable":"Energy Cable","item.metalcore.fluid_pipe":"Fluid Pipe","item.metalcore.gas_pipe":"Gas Pipe","item.metalcore.item_pipe":"Item Pipe","itemGroup.metalcore.ores":"Arcon | Ores","itemGroup.metalcore.ingots":"Arcon | Metals","itemGroup.metalcore.alloys":"Arcon | Alloys","itemGroup.metalcore.blocks":"Arcon | Blocks","itemGroup.metalcore.dust":"Arcon | Dust","itemGroup.metalcore.crystals":"Arcon | Crystals","itemGroup.metalcore.melee_weapons":"Arcon | Melee Weapons","itemGroup.metalcore.armor":"Arcon | Armor","itemGroup.metalcore.tools":"Arcon | Tools","itemGroup.metalcore.ammunition":"Arcon | Ammunition","itemGroup.metalcore.ranged_weapons":"Arcon | Ranged Weapons","item.metalcore.ak47":"AK-47","itemGroup.metalcore.enchantment_books":"Arcon | Enchantment Books","item.metalcore.bolt":"Crossbow Bolt","screen.metalcore.coal_generator.heat":"Heat: %s%%","screen.metalcore.coal_generator.output":"Output: %s FE/s","item.metalcore.press":"Industrial Press","item.metalcore.stone_pebble":"Stone Pebble","item.metalcore.weapon_station":"Weapon Station","block.metalcore.metal_crafting_table":"Metal Crafting Table","item.metalcore.pistol_blueprint":"Pistol Blueprint","item.metalcore.smg_blueprint":"SMG Blueprint","item.metalcore.rifle_blueprint":"Rifle Blueprint","item.metalcore.sniper_blueprint":"Sniper Blueprint","item.metalcore.shotgun_blueprint":"Shotgun Blueprint","item.metalcore.chemical_blueprint":"Chemical Weapon Blueprint","item.metalcore.machinegun_blueprint":"Machinegun Blueprint"}
    ru={"itemGroup.metalcore.industrial_blocks":"Arcon | Промышленные блоки","itemGroup.metalcore.pipes":"Arcon | Трубы","item.metalcore.coal_generator":"Угольный генератор","item.metalcore.energy_cable":"Энергокабель","item.metalcore.fluid_pipe":"Труба для жидкостей","item.metalcore.gas_pipe":"Газовая труба","item.metalcore.item_pipe":"Предметная труба","itemGroup.metalcore.ores":"Arcon | Руда","itemGroup.metalcore.ingots":"Arcon | Слитки","itemGroup.metalcore.alloys":"Arcon | Сплавы","itemGroup.metalcore.blocks":"Arcon | Блоки","itemGroup.metalcore.dust":"Arcon | Пыль","itemGroup.metalcore.crystals":"Arcon | Кристаллы","itemGroup.metalcore.melee_weapons":"Arcon | Ближний бой","itemGroup.metalcore.armor":"Arcon | Броня","itemGroup.metalcore.tools":"Arcon | Инструменты","itemGroup.metalcore.ammunition":"Arcon | Боеприпасы","itemGroup.metalcore.ranged_weapons":"Arcon | Оружие дальнего боя","item.metalcore.ak47":"АК-47","itemGroup.metalcore.enchantment_books":"Arcon | Книги зачарований","item.metalcore.bolt":"Арбалетный болт","screen.metalcore.coal_generator.heat":"Нагрев: %s%%","screen.metalcore.coal_generator.output":"Выработка: %s FE/с","item.metalcore.press":"Промышленный пресс","item.metalcore.stone_pebble":"Камешек","item.metalcore.weapon_station":"Оружейный станок","block.metalcore.metal_crafting_table":"Металлический верстак","item.metalcore.pistol_blueprint":"Чертёж пистолета","item.metalcore.smg_blueprint":"Чертёж пистолета-пулемёта","item.metalcore.rifle_blueprint":"Чертёж винтовки","item.metalcore.sniper_blueprint":"Чертёж снайперской винтовки","item.metalcore.shotgun_blueprint":"Чертёж дробовика","item.metalcore.chemical_blueprint":"Чертёж химического оружия","item.metalcore.machinegun_blueprint":"Чертёж пулемёта"}
    write_json(OUT/"assets/metalcore/models/item/bolt.json",{"parent":"minecraft:item/generated","textures":{"layer0":"metalcore:item/bolt"}})
    write_json(OUT/"assets/metalcore/models/item/stone_pebble.json",{"parent":"minecraft:item/generated","textures":{"layer0":"metalcore:item/stone_pebble"}})
    stone_pebble_source=REF/"crusher"/"stone_pebble.png"
    if not stone_pebble_source.is_file(): raise FileNotFoundError("missing approved stone pebble texture: "+str(stone_pebble_source))
    stone_pebble_destination=OUT/"assets/metalcore/textures/item/stone_pebble.png"
    stone_pebble_destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(stone_pebble_source,stone_pebble_destination)
    write_json(OUT/"data/minecraft/tags/items/arrows.json",{"replace":False,"values":["metalcore:bolt"]})
    for enchantment in load_enchantment_catalogue():
        key="enchantment.metalcore."+enchantment["id"]
        en[key]=enchantment["en"]
        ru[key]=enchantment["ru"]
        description_key="tooltip.metalcore.enchantment.description."+enchantment["id"]
        en[description_key]=enchantment["description_en"]
        ru[description_key]=enchantment["description_ru"]
    blocks=[]; tool={"stone":[],"iron":[],"diamond":[]}
    # Industrial blocks are authored here so generated resources stay reproducible.
    industrial_ids=("coal_generator","press","crusher","weapon_station","metal_crafting_table","energy_cable","fluid_pipe","gas_pipe","item_pipe")
    for ident in industrial_ids:
        blocks.append(ident)
        if ident != "weapon_station":
            loot(ident,ident)
        ru["block.metalcore."+ident]={"coal_generator":"Угольный генератор","energy_cable":"Энергокабель","fluid_pipe":"Труба для жидкостей","gas_pipe":"Газовая труба","item_pipe":"Предметная труба","press":"Промышленный пресс","crusher":"Дробилка","weapon_station":"Оружейный станок","metal_crafting_table":"Металлический верстак"}[ident]
        en["block.metalcore."+ident]={"coal_generator":"Coal Generator","energy_cable":"Energy Cable","fluid_pipe":"Fluid Pipe","gas_pipe":"Gas Pipe","item_pipe":"Item Pipe","press":"Industrial Press","crusher":"Crusher","weapon_station":"Weapon Station","metal_crafting_table":"Metal Crafting Table"}[ident]
    # Weapon station keeps its unlock bitmask on the dropped block item.
    write_json(OUT/"data/metalcore/loot_tables/blocks/weapon_station.json", {
        "type":"minecraft:block",
        "pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"metalcore:weapon_station","functions":[
            {"function":"minecraft:copy_nbt","source":"block_entity","ops":[
                {"source":"UnlockedCategories","target":"BlockEntityTag.UnlockedCategories","op":"replace"}
            ]}
        ]}]}]
    })
    # Two-block station blockstate is generated here to avoid duplicate resource
    # entries and to keep all eight facing/part variants reproducible.
    weapon_station_variants = {}
    for facing, rotation in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        for part in ("left", "right"):
            variant = {"model":f"metalcore:block/weapon_station_{part}"}
            if rotation:
                variant["y"] = rotation
            weapon_station_variants[f"facing={facing},part={part}"] = variant
    write_json(OUT/"assets/metalcore/blockstates/weapon_station.json", {"variants":weapon_station_variants})
    write_json(OUT/"assets/metalcore/models/item/weapon_station.json", {"parent":"metalcore:block/weapon_station"})
    for category in ("pistol", "smg", "rifle", "sniper", "shotgun", "chemical", "machinegun"):
        write_json(OUT/f"assets/metalcore/models/item/{category}_blueprint.json", {
            "parent":"minecraft:item/generated", "textures":{"layer0":"metalcore:item/weapon_blueprint"}
        })

    metal_table_variants = {}
    for facing, rotation in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        variant = {"model":"metalcore:block/metal_crafting_table"}
        if rotation:
            variant["y"] = rotation
        metal_table_variants["facing=" + facing] = variant
    write_json(OUT/"assets/metalcore/blockstates/metal_crafting_table.json", {"variants":metal_table_variants})
    write_json(OUT/"assets/metalcore/models/block/metal_crafting_table.json", {
        "parent":"minecraft:block/cube_all", "textures":{"all":"metalcore:block/press_side"}
    })
    write_json(OUT/"assets/metalcore/models/item/metal_crafting_table.json", {
        "parent":"metalcore:block/metal_crafting_table"
    })

    # The generator has distinct front/back/top/side artwork and horizontal facing.
    for lit, model in ((False,"coal_generator"),(True,"coal_generator_on")):
        variants={}
        for facing,rotation in (("north",0),("east",90),("south",180),("west",270)):
            variant={"model":"metalcore:block/"+model}
            if rotation: variant["y"]=rotation
            variants["facing="+facing+",lit="+str(lit).lower()]=variant
        if lit is False:
            generator_variants=variants
        else:
            generator_variants.update(variants)
    write_json(OUT/"assets/metalcore/blockstates/coal_generator.json",{"variants":generator_variants})
    for model_name,front_texture in (("coal_generator","coal_generator_front"),("coal_generator_on","coal_generator_front_on")):
        write_json(OUT/f"assets/metalcore/models/block/{model_name}.json",{
            "parent":"minecraft:block/cube",
            "textures":{
                "particle":"metalcore:block/coal_generator_side",
                "down":"metalcore:block/coal_generator_side",
                "up":"metalcore:block/coal_generator_top",
                "north":"metalcore:block/"+front_texture,
                "south":"metalcore:block/coal_generator_back",
                "east":"metalcore:block/coal_generator_side",
                "west":"metalcore:block/coal_generator_side"
            }
        })
    write_json(OUT/"assets/metalcore/models/item/coal_generator.json",{"parent":"metalcore:block/coal_generator"})

    press_variants = {}
    for facing, rotation in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        for lit, model in ((False, "press"), (True, "press_on")):
            variant = {"model": "metalcore:block/" + model}
            if rotation:
                variant["y"] = rotation
            press_variants["facing=" + facing + ",lit=" + str(lit).lower()] = variant
    write_json(OUT/"assets/metalcore/blockstates/press.json", {"variants": press_variants})
    press_faces = {
        "down":{"texture":"#side","uv":[0,0,16,16]},
        "up":{"texture":"#top","uv":[0,0,16,16]},
        "north":{"texture":"#front","uv":[0,0,16,16]},
        "south":{"texture":"#back","uv":[0,0,16,16]},
        "east":{"texture":"#side","uv":[0,0,16,16]},
        "west":{"texture":"#side","uv":[0,0,16,16]}}
    for model_name, front_texture, top_texture in (
        ("press", "press_front", "press_top"),
        ("press_on", "press_front_on", "press_top_on")):
        write_json(OUT/f"assets/metalcore/models/block/{model_name}.json", {
            "parent": "minecraft:block/block",
            "textures": {"particle":"metalcore:block/press_side","side":"metalcore:block/press_side",
                         "front":"metalcore:block/"+front_texture,"back":"metalcore:block/press_back",
                         "top":"metalcore:block/"+top_texture},
            "elements": [{"from":[0,0,0],"to":[16,16,16],"faces":press_faces}]})
    write_json(OUT/"assets/metalcore/models/item/press.json", {"parent":"metalcore:block/press"})
    press_gui_dir = OUT/"assets/metalcore/textures/gui"
    press_gui_dir.mkdir(parents=True, exist_ok=True)
    for texture_name in ("press_panel.png","press_arrow_full.png","press_energy_fill.png"):
        source = REF/"industrial"/texture_name
        if not source.is_file(): raise FileNotFoundError("missing approved press GUI texture: "+str(source))
        shutil.copy2(source, press_gui_dir/texture_name)

    # Crusher uses the supplied front/back/side/top textures without modification.
    crusher_variants = {}
    for facing, rotation in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        for lit, model in ((False, "crusher"), (True, "crusher_on")):
            variant = {"model": "metalcore:block/" + model}
            if rotation:
                variant["y"] = rotation
            crusher_variants["facing=" + facing + ",lit=" + str(lit).lower()] = variant
    write_json(OUT/"assets/metalcore/blockstates/crusher.json", {"variants": crusher_variants})
    crusher_faces = {
        "down":{"texture":"#side","uv":[0,0,16,16]},
        "up":{"texture":"#top","uv":[0,0,16,16]},
        "north":{"texture":"#front","uv":[0,0,16,16]},
        "south":{"texture":"#back","uv":[0,0,16,16]},
        "east":{"texture":"#side","uv":[0,0,16,16]},
        "west":{"texture":"#side","uv":[0,0,16,16]}}
    for model_name, front_texture, top_texture in (
        ("crusher", "crusher_front", "crusher_top"),
        ("crusher_on", "crusher_front_on", "crusher_top_on")):
        write_json(OUT/f"assets/metalcore/models/block/{model_name}.json", {
            "parent": "minecraft:block/block",
            "textures": {"particle":"metalcore:block/crusher_side","side":"metalcore:block/crusher_side",
                         "front":"metalcore:block/"+front_texture,"back":"metalcore:block/crusher_back",
                         "top":"metalcore:block/"+top_texture},
            "elements": [{"from":[0,0,0],"to":[16,16,16],"faces":crusher_faces}]})
    write_json(OUT/"assets/metalcore/models/item/crusher.json", {"parent":"metalcore:block/crusher"})
    crusher_gui_dir = OUT/"assets/metalcore/textures/gui"
    crusher_gui_dir.mkdir(parents=True, exist_ok=True)
    for texture_name in ("crusher_panel.png","crusher_arrow_full.png","crusher_energy_fill.png"):
        source = REF/"crusher"/texture_name
        if not source.is_file(): raise FileNotFoundError("missing approved crusher GUI texture: "+str(source))
        shutil.copy2(source, crusher_gui_dir/texture_name)

    # Directional network models are based on FIX_PROVODA_modeli.zip.
    # The archive uses the old "arcon" namespace; all generated resources use this mod's "metalcore" ID.
    for ident, width in (("energy_cable", 4), ("fluid_pipe", 5.6), ("gas_pipe", 5.6), ("item_pipe", 5.6)):
        half = width // 2 if ident == "energy_cable" else width / 2
        textures = {
            "p": "metalcore:block/" + ident,
            "j": "metalcore:block/" + ident + "_joint",
            "particle": "metalcore:block/" + ident,
        }
        core_faces = {
            face: {"uv": [0, 0, width, width], "texture": "#p"}
            for face in ("north", "south", "east", "west", "up", "down")
        }
        write_json(OUT/f"assets/metalcore/models/block/{ident}_core.json", {
            "parent": "block/block",
            "textures": textures,
            "elements": [{
                "from": [8-half, 8-half, 8-half],
                "to": [8+half, 8+half, 8+half],
                "faces": core_faces,
            }],
        })

        side_depth = 5 if width == 4 else 4
        arm_uv = {
            "north": [0, 0, width, width],
            "south": [0, 0, width, width],
            "east": [0, 0, side_depth, width],
            "west": [0, 0, side_depth, width],
            "up": [0, 0, width, side_depth],
            "down": [0, 0, width, side_depth],
        }
        joint_uv = {
            "north": [0, 0, width, width],
            "south": [0, 0, width, width],
            "east": [0, 0, 1, width],
            "west": [0, 0, 1, width],
            "up": [0, 0, width, 1],
            "down": [0, 0, width, 1],
        }
        write_json(OUT/f"assets/metalcore/models/block/{ident}_arm.json", {
            "parent": "block/block",
            "textures": textures,
            "elements": [
                {
                    "from": [8-half, 8-half, 1],
                    "to": [8+half, 8+half, 8-half],
                    "faces": {face: {"uv": uv, "texture": "#p"} for face, uv in arm_uv.items()},
                },
                {
                    "from": [8-half, 8-half, 0],
                    "to": [8+half, 8+half, 1],
                    "faces": {face: {"uv": uv, "texture": "#j"} for face, uv in joint_uv.items()},
                },
            ],
        })

        item_uv = {
            "north": [0, 0, width, width],
            "south": [0, 0, width, width],
            "east": [0, 0, 16, width],
            "west": [0, 0, 16, width],
            "up": [0, 0, width, 16],
            "down": [0, 0, width, 16],
        }
        write_json(OUT/f"assets/metalcore/models/item/{ident}.json", {
            "parent": "block/block",
            "textures": textures,
            "elements": [{
                "from": [8-half, 8-half, 0],
                "to": [8+half, 8+half, 16],
                "faces": {face: {"uv": uv, "texture": "#p"} for face, uv in item_uv.items()},
            }],
        })

        multipart = [{"apply": {"model": f"metalcore:block/{ident}_core"}}]
        for direction, rotation in (
            ("north", {}), ("east", {"y": 90}), ("south", {"y": 180}),
            ("west", {"y": 270}), ("up", {"x": 270}), ("down", {"x": 90}),
        ):
            apply = {"model": f"metalcore:block/{ident}_arm"}
            apply.update(rotation)
            multipart.append({"when": {direction: "true"}, "apply": apply})
        write_json(OUT/f"assets/metalcore/blockstates/{ident}.json", {"multipart": multipart})
    write_json(OUT/"data/metalcore/recipes/coal_generator.json",shaped(
        ["IOI","OBO","COC"],
        {"I":{"item":"minecraft:iron_block"},"O":{"item":"minecraft:obsidian"},
         "B":{"item":"minecraft:blast_furnace"},"C":{"item":"minecraft:copper_block"}},
        "coal_generator"))
    write_json(OUT/"data/metalcore/recipes/metal_crafting_table.json",shaped(
        ["PPP","PWP","PPP"],
        {"P":item_ref("iron_plate"),"W":item_ref("minecraft:crafting_table")},
        "metal_crafting_table"))
    industrial_textures=(
        "coal_generator_front.png","coal_generator_front_on.png","coal_generator_back.png",
        "coal_generator_top.png","coal_generator_side.png","energy_cable.png",
        "fluid_pipe.png","gas_pipe.png","item_pipe.png",
        "energy_cable_joint.png","fluid_pipe_joint.png","gas_pipe_joint.png","item_pipe_joint.png",
        "press_front.png","press_back.png","press_side.png","press_top.png",
        "press_front_on.png","press_top_on.png",
        "crusher_front.png","crusher_front_on.png","crusher_back.png","crusher_side.png",
        "crusher_top.png","crusher_top_on.png")
    industrial_texture_dir=OUT/"assets/metalcore/textures/block"
    industrial_texture_dir.mkdir(parents=True,exist_ok=True)
    for texture_name in industrial_textures:
        source_root = REF/"crusher" if texture_name.startswith("crusher_") else REF/"industrial"
        source=source_root/texture_name
        if not source.is_file():
            raise FileNotFoundError("missing approved industrial texture source: "+str(source))
        shutil.copy2(source,industrial_texture_dir/texture_name)
    for metadata_name in ("press_front_on.png.mcmeta","press_top_on.png.mcmeta","crusher_top_on.png.mcmeta"):
        source_root = REF/"crusher" if metadata_name.startswith("crusher_") else REF/"industrial"
        source=source_root/metadata_name
        if not source.is_file():
            raise FileNotFoundError("missing approved press animation metadata: "+str(source))
        shutil.copy2(source,industrial_texture_dir/metadata_name)
    for m in data["metals"]:
        i=m["id"]; block=i+"_ore"; genitive = m["genitive_ru"]
        is_vanilla_base = m["vanilla_base"]
        ingot_item = "minecraft:"+i+"_ingot" if is_vanilla_base else "metalcore:"+i+"_ingot"
        ingot_result = ingot_item
        # Vanilla already owns iron, copper and gold raw chunks, ingots, nuggets,
        # ores and storage blocks. Arcon keeps only its unique dust and pressed plate.
        item_forms = []
        if not is_vanilla_base:
            item_forms.extend([
                ("raw_"+i+"_chunk","Кусок "+genitive,"Raw "+m["en"]+" Chunk"),
                (i+"_ingot","Слиток "+genitive,m["en"]+" Ingot"),
                (i+"_nugget","Самородок "+genitive,m["en"]+" Nugget"),
            ])
        item_forms.append((i+"_plate","Пластина "+genitive,m["en"]+" Plate"))
        for suffix,ru_name,en_name in item_forms:
            item_model(suffix); ru["item.metalcore."+suffix]=ru_name; en["item.metalcore."+suffix]=en_name
        # Base-metal plates are industrial-press products: 9/6/3 ingots
        # according to configured ore availability (frequent/medium/rare).
        write_json(OUT/"data/metalcore/recipes/press"/f"{i}_plate.json",
                   shapeless([ingot_item] * m["plate_ingot_cost"], i+"_plate", recipe_type="metalcore:press"))
        if m["dust"]:
            item_model(i+"_dust"); ru["item.metalcore."+i+"_dust"]="Пыль "+genitive; en["item.metalcore."+i+"_dust"]=m["en"]+" Dust"
            write_json(OUT/f"data/metalcore/recipes/{i}_dust.json",shapeless([ingot_item],i+"_dust"))
        if not is_vanilla_base:
            storage_block=i+"_block"
            block_model(storage_block); loot(storage_block,storage_block); blocks.append(storage_block); tool[m["tool_tier"]].append("metalcore:"+storage_block)
            ru["block.metalcore."+storage_block]="Блок "+genitive; en["block.metalcore."+storage_block]=m["en"]+" Block"
            write_json(OUT/f"data/metalcore/recipes/{i}_raw_chunk_smelting.json",{"type":"minecraft:smelting","ingredient":item_ref("raw_"+i+"_chunk"),"result":ingot_result,"experience":0.7,"cookingtime":200})
            write_json(OUT/f"data/metalcore/recipes/{i}_raw_chunk_blasting.json",{"type":"minecraft:blasting","ingredient":item_ref("raw_"+i+"_chunk"),"result":ingot_result,"experience":0.7,"cookingtime":100})
            write_json(OUT/f"data/metalcore/recipes/{i}_ingot_to_nuggets.json",shaped(["III","III","III"],{"I":item_ref(ingot_item)},i+"_nugget",9))
            write_json(OUT/f"data/metalcore/recipes/{i}_nuggets_to_ingot.json",shaped(["NNN","NNN","NNN"],{"N":item_ref(i+"_nugget")},ingot_result))
            write_json(OUT/f"data/metalcore/recipes/{i}_ingots_to_block.json",shaped(["III","III","III"],{"I":item_ref(ingot_item)},storage_block))
            write_json(OUT/f"data/metalcore/recipes/{i}_block_to_ingots.json",shapeless([storage_block],ingot_result,9))
        if m["ore_enabled"]:
            blocks.append(block); tool[m["tool_tier"]].append("metalcore:"+block)
            block_model(block); loot(block,"raw_"+i+"_chunk")
            write_json(OUT/f"data/metalcore/recipes/{i}_ore_smelting.json",{"type":"minecraft:smelting","ingredient":item_ref(block),"result":ingot_result,"experience":0.7,"cookingtime":200})
            ru["block.metalcore."+block]="Руда: "+genitive; en["block.metalcore."+block]=m["en"]+" Ore"
            worldgen(m,block)
    for group,suffix,drop_suffix in ((data["mineral_dusts"],"dust","dust"),(data["crystals"],"crystal","crystal")):
        for ore in group:
            i=ore["id"]; block=i+"_ore"; drop=i+"_"+drop_suffix; blocks.append(block); tool[ore["tool_tier"]].append("metalcore:"+block)
            item_model(drop); block_model(block)
            loot(block,drop,ORE_DROP_WEIGHTS)
            write_json(OUT/f"data/metalcore/recipes/{i}_ore_smelting.json",{
                "type":"minecraft:smelting","ingredient":item_ref(block),
                "result":"metalcore:"+drop,"experience":0.7,"cookingtime":200
            })
            worldgen(ore,block)
            en["item.metalcore."+drop]=ore["en"]+" "+drop_suffix.title(); ru["item.metalcore."+drop]=ore["ru"]
            en["block.metalcore."+block]=ore["en"]+" Ore"; ru["block.metalcore."+block]="Руда: "+ore["ru"]
    # Generate the existing vanilla-shaped equipment set for every catalogue metal.
    equipment = {
        "helmet": ["III","I I"],
        "chestplate": ["I I","III","III"],
        "leggings": ["III","I I","I I"],
        "boots": ["I I","I I"],
        "sword": ["I","I","S"],
        "pickaxe": ["III"," S "," S "],
        "axe": ["II","IS"," S"],
        "shovel": ["I","S","S"],
        "hoe": ["II"," S"," S"]
    }
    ru_parts={"helmet":"шлем","chestplate":"нагрудник","leggings":"поножи","boots":"ботинки",
              "sword":"меч","pickaxe":"кирка","axe":"топор","shovel":"лопата","hoe":"мотыга"}
    for metal in data["metals"]:
        ident=metal["id"]
        for suffix,pattern in equipment.items():
            item_id=ident+"_"+suffix
            if suffix in ("sword","pickaxe","axe","shovel","hoe"):
                write_json(OUT/f"assets/metalcore/models/item/{item_id}.json",{
                    "parent":"minecraft:item/handheld","textures":{"layer0":f"metalcore:item/{item_id}"}})
            else:
                item_model(item_id)
            en["item.metalcore."+item_id]=metal["en"]+" "+suffix.title()
            ru["item.metalcore."+item_id]=(metal["adjective_ru"]["plural"] if suffix in ("leggings", "boots") else metal["adjective_ru"]["base"] if suffix in ("helmet", "chestplate", "sword") else metal["adjective_ru"]["feminine"]).capitalize()+" "+ru_parts[suffix]
            key={"I":item_ref("minecraft:"+ident+"_ingot" if metal["vanilla_base"] else ident+"_ingot")}
            if "S" in "".join(pattern): key["S"]={"item":"minecraft:stick"}
            write_json(OUT/f"data/metalcore/recipes/{item_id}.json",shaped(pattern,key,item_id))
    for a in data["alloys"]:
        i=a["id"]
        item_model(i+"_alloy")
        en["item.metalcore."+i+"_alloy"]=a["en"]
        ru["item.metalcore."+i+"_alloy"]=a["ru"]
        # Every alloy can be rolled into a plate for the next alloy tier.
        item_model(i+"_alloy_plate")
        en["item.metalcore."+i+"_alloy_plate"]=a["en"]+" Plate"
        ru["item.metalcore."+i+"_alloy_plate"]="Пластина: "+a["ru"]
        write_json(OUT/"data/metalcore/recipes/press"/f"{i}_alloy_plate.json",
                   shapeless([i+"_alloy"], i+"_alloy_plate", recipe_type="metalcore:press"))
        if a["tier"] == 1:
            ingredients=[]
            for component in a["composition"]:
                ingredients.extend([component["metal"]+"_plate"] * 3)
        else:
            ingredients=[]
            for component in a["composition"]:
                ingredients.extend([component["alloy"]+"_alloy_plate"] * 3)
        write_json(OUT/"data/metalcore/recipes/press"/f"{i}_alloy.json",
                   shapeless(ingredients, i+"_alloy", recipe_type="metalcore:press"))
    for planet in ("moon","mars","venus","mercury"):
        write_json(OUT/f"data/metalcore/tags/worldgen/biome/planet/{planet}.json",{"replace":False,"values":[]})
        write_json(OUT/f"data/metalcore/tags/blocks/planet/{planet}_host.json",{"replace":False,"values":[]})
    write_json(OUT/"data/metalcore/tags/blocks/planet/end_host.json",{"replace":False,"values":["minecraft:end_stone"]})
    for tier,values in tool.items(): write_json(OUT/f"data/minecraft/tags/blocks/needs_{tier}_tool.json",{"replace":False,"values":values})
    write_json(OUT/"data/minecraft/tags/blocks/mineable/pickaxe.json",{"replace":False,"values":["metalcore:"+x for x in blocks]})
    categories = {
        "armor": ("Armor", "Броня"),
        "shield": ("Shields", "Щиты"),
        "melee": ("Melee weapons", "Оружие ближнего боя"),
        "pickaxe": ("Pickaxes", "Кирки"),
        "axe": ("Axes", "Топоры"),
        "shovel": ("Shovels", "Лопаты"),
        "hoe": ("Hoes", "Мотыги"),
        "shears": ("Shears", "Ножницы"),
        "fishing_rod": ("Fishing rods", "Удочки"),
    }
    en["tooltip.metalcore.enchantment.category"] = "Applies to: %s"
    ru["tooltip.metalcore.enchantment.category"] = "Подходит для: %s"
    en["tooltip.metalcore.enchantment.polarity"] = "Group: %s"
    ru["tooltip.metalcore.enchantment.polarity"] = "Группа: %s"
    en["tooltip.metalcore.enchantment.positive"] = "Positive"
    ru["tooltip.metalcore.enchantment.positive"] = "Положительное"
    en["tooltip.metalcore.enchantment.negative"] = "Negative"
    ru["tooltip.metalcore.enchantment.negative"] = "Отрицательное"
    en["tooltip.metalcore.enchantment.value"] = "Effect value at this level: %s"
    ru["tooltip.metalcore.enchantment.value"] = "Значение эффекта на этом уровне: %s"
    for category, (english, russian) in categories.items():
        en["tooltip.metalcore.category." + category] = english
        ru["tooltip.metalcore.category." + category] = russian
    en["effect.metalcore.bow_poison"] = "Poisoning"
    ru["effect.metalcore.bow_poison"] = "Отравление"
    en["effect.metalcore.bow_wither"] = "Bow Wither"
    ru["effect.metalcore.bow_wither"] = "Иссушение"
    en["effect.metalcore.bow_bleeding"] = "Bleeding"
    ru["effect.metalcore.bow_bleeding"] = "Кровотечение"
    write_json(OUT/"assets/metalcore/lang/en_us.json",en); write_json(OUT/"assets/metalcore/lang/ru_ru.json",ru)
    effect_dir=OUT/"assets/metalcore/textures/mob_effect"
    effect_dir.mkdir(parents=True,exist_ok=True)
    effect_icons={"bow_poison":((105,174,55),"poison"),"bow_wither":((92,73,108),"wither"),"bow_bleeding":((181,45,52),"bleeding")}
    for ident,(colour,kind) in effect_icons.items():
        icon=Image.new("RGBA",(18,18),(0,0,0,0)); draw=ImageDraw.Draw(icon)
        if kind=="poison":
            draw.ellipse((3,4,10,11),fill=colour,outline=(28,38,25,255))
            draw.ellipse((9,8,16,15),fill=colour,outline=(28,38,25,255))
            draw.point((6,6),fill=(205,235,150,255)); draw.point((12,10),fill=(205,235,150,255))
        elif kind=="wither":
            draw.rectangle((3,4,14,13),fill=colour,outline=(25,22,30,255))
            draw.rectangle((5,7,7,9),fill=(210,205,215,255)); draw.rectangle((11,7,13,9),fill=(210,205,215,255))
            draw.rectangle((7,11,10,13),fill=(30,25,35,255))
        else:
            draw.polygon([(9,1),(4,9),(4,12),(6,16),(9,17),(12,16),(14,12),(14,9)],fill=colour,outline=(50,20,20,255))
            draw.ellipse((7,8,9,10),fill=(255,190,190,255))
        icon.save(effect_dir/(ident+".png"))
    write_json(OUT/"data/metalcore/catalog/resources.json",{key:value for key,value in data.items() if key!="content"})
    make_java(data)

def validate_blockbench_hierarchy(payload, source_name):
    groups = payload.get("groups", [])
    outliner = payload.get("outliner", [])
    if not isinstance(groups, list) or not isinstance(outliner, list):
        raise ValueError("Blockbench groups and outliner must be arrays: " + source_name)

    groups_by_uuid = {}
    for index, group in enumerate(groups):
        if not isinstance(group, dict):
            raise ValueError("Blockbench groups[" + str(index) + "] must be an object: " + source_name)
        group_uuid = group.get("uuid")
        if not isinstance(group_uuid, str) or not group_uuid:
            raise ValueError("Blockbench groups require stable UUIDs: " + source_name)
        if group_uuid in groups_by_uuid:
            raise ValueError("Blockbench project contains duplicate group UUIDs: " + source_name)
        groups_by_uuid[group_uuid] = group
    if groups and not outliner:
        raise ValueError("Blockbench groups require an outliner hierarchy: " + source_name)

    def visit(nodes):
        for node in nodes:
            if isinstance(node, str):
                continue
            if not isinstance(node, dict):
                raise ValueError("Blockbench outliner nodes must be UUID strings or group objects: " + source_name)
            group_uuid = node.get("uuid")
            if not isinstance(group_uuid, str) or not group_uuid:
                raise ValueError("Blockbench outliner group requires a UUID: " + source_name)
            group = groups_by_uuid.get(group_uuid, node)
            rotation = group.get("rotation", node.get("rotation", [0, 0, 0]))
            if rotation is None:
                rotation = [0, 0, 0]
            if not isinstance(rotation, list) or len(rotation) != 3 or any(
                isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
                for value in rotation
            ):
                raise ValueError("Blockbench group rotation must contain three finite numbers: " + source_name)
            if any(abs(value) > 1e-6 for value in rotation):
                raise ValueError(
                    "rotated Blockbench group transforms are not supported; flatten/export the group before importing: "
                    + source_name
                )
            for field in ("visibility", "export"):
                flag = group.get(field, node.get(field, True))
                if type(flag) is not bool:
                    raise ValueError("Blockbench group " + field + " must be boolean: " + source_name)
                if not flag:
                    raise ValueError(
                        "hidden or non-exported Blockbench groups are not supported; remove them before importing: "
                        + source_name
                    )
            children = node.get("children", [])
            if not isinstance(children, list):
                raise ValueError("Blockbench group children must be an array: " + source_name)
            visit(children)

    visit(outliner)
    for index, element in enumerate(payload.get("elements", [])):
        if isinstance(element, dict) and (
            element.get("visibility") is False or element.get("export") is False
        ):
            raise ValueError(
                "hidden or non-exported Blockbench elements are not supported; remove them before importing: "
                + source_name + " elements[" + str(index) + "]"
            )


def convert_bbmodel_to_java_model(payload, asset, source, output_root, generated_texture_resources):
    if not isinstance(payload, dict):
        raise ValueError("Blockbench project root must be an object: "+asset["source"])
    meta=payload.get("meta",{})
    if not isinstance(meta,dict):
        raise ValueError("Blockbench project meta must be an object: "+asset["source"])
    model_format=meta.get("model_format")
    if model_format is not None and (not isinstance(model_format,str) or model_format not in {"free","java_block"}):
        raise ValueError("unsupported Blockbench model format "+repr(model_format)+" in "+asset["source"])
    elements=payload.get("elements")
    textures=payload.get("textures",[])
    if not isinstance(elements,list) or not isinstance(textures,list):
        raise ValueError("Blockbench project requires elements and textures arrays: "+asset["source"])
    resolution=payload.get("resolution",{"width":16,"height":16})
    if not isinstance(resolution,dict):
        raise ValueError("Blockbench project resolution must be an object: "+asset["source"])
    def positive_uv_size(value,field):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:
            raise ValueError("Blockbench "+field+" must be a positive finite number: "+asset["source"])
        return value
    project_uv_width=positive_uv_size(resolution.get("width",16),"resolution.width")
    project_uv_height=positive_uv_size(resolution.get("height",16),"resolution.height")
    validate_blockbench_hierarchy(payload, asset["source"])
    role=asset["role"]
    target_path=asset["target"].split(":",1)[1]
    texture_prefix=("item/" if role=="item_model" else "block/")+target_path
    model_textures={}
    texture_keys={}
    texture_uv_sizes={}
    for index,texture in enumerate(textures):
        if not isinstance(texture,dict):
            raise ValueError("Blockbench texture entries must be objects: "+asset["source"])
        key=("layer" if role=="item_model" else "texture")+str(index)
        texture_path=texture_prefix if index==0 else texture_prefix+"_texture_"+str(index)
        resource="metalcore:"+texture_path
        model_textures[key]=resource
        if model_format=="free":
            uv_width=positive_uv_size(texture.get("uv_width",project_uv_width),f"textures[{index}].uv_width")
            uv_height=positive_uv_size(texture.get("uv_height",project_uv_height),f"textures[{index}].uv_height")
        else:
            uv_width=project_uv_width
            uv_height=project_uv_height
        texture_uv_sizes[key]=(uv_width,uv_height)
        texture_uuid=texture.get("uuid")
        if isinstance(texture_uuid,str) and texture_uuid:
            if texture_uuid in texture_keys:
                raise ValueError("Blockbench project contains duplicate texture UUIDs: "+asset["source"])
            texture_keys[texture_uuid]=key
        embedded=texture.get("source")
        if embedded is not None and not isinstance(embedded,str):
            raise ValueError("Blockbench texture source must be text or null: "+asset["source"])
        texture_destination=output_root/"assets/metalcore/textures"/(texture_path+".png")
        if isinstance(embedded,str) and embedded.startswith("data:"):
            if not embedded.startswith("data:image/png;base64,"):
                raise ValueError("Blockbench embedded textures must be PNG data: "+asset["source"])
            try:
                raw=base64.b64decode(embedded.split(",",1)[1],validate=True)
            except (binascii.Error,ValueError) as exc:
                raise ValueError("invalid embedded Blockbench PNG texture: "+asset["source"]) from exc
            if texture_destination.exists():
                generated_fallback=(texture_path,asset["target"]) in generated_texture_resources
                if not generated_fallback and not asset["replace"]:
                    raise ValueError("embedded Blockbench texture collides with existing Arcon resource: "+resource)
            texture_destination.parent.mkdir(parents=True,exist_ok=True)
            texture_destination.write_bytes(raw)
            try:
                with Image.open(texture_destination) as image_file:
                    image_file.verify()
            except Exception as exc:
                raise ValueError("embedded Blockbench texture is not a valid PNG: "+asset["source"]) from exc
        else:
            external_ref=texture.get("relative_path") or texture.get("path") or embedded
            if external_ref is not None:
                if not isinstance(external_ref,str) or not external_ref.strip():
                    raise ValueError("Blockbench external texture path must be non-empty text: "+asset["source"])
                external_path=PurePosixPath(external_ref)
                if external_path.is_absolute() or ".." in external_path.parts or "\\" in external_ref:
                    raise ValueError("Blockbench external texture path must stay inside the repository: "+external_ref)
                external=(source.parent/external_ref).resolve()
                try:
                    external.relative_to(ROOT.resolve())
                except ValueError as exc:
                    raise ValueError("Blockbench external texture escapes repository root: "+external_ref) from exc
                if external.is_file():
                    if texture_destination.exists():
                        generated_fallback=(texture_path,asset["target"]) in generated_texture_resources
                        if not generated_fallback and not asset["replace"]:
                            raise ValueError("Blockbench texture collides with existing Arcon resource: "+resource)
                    texture_destination.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(external,texture_destination)
                    try:
                        with Image.open(texture_destination) as image_file:
                            image_file.verify()
                    except Exception as exc:
                        raise ValueError("Blockbench external texture is not a valid PNG: "+external_ref) from exc
    converted_elements=[]
    directions={"north","south","east","west","up","down"}
    scale=asset.get("scale") or [1,1,1]
    pivot=asset.get("pivot") or [8,8,8]
    def transform_vector(value):
        return [pivot[axis]+(value[axis]-pivot[axis])*scale[axis] for axis in range(3)]
    for index,element in enumerate(elements):
        where=f"{asset['source']} elements[{index}]"
        if not isinstance(element,dict):
            raise ValueError("Blockbench "+where+" must be an object")
        origin=element.get("from")
        destination=element.get("to")
        def vector(value,field):
            if not isinstance(value,list) or len(value)!=3 or any(
                isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number)
                for number in value
            ):
                raise ValueError("Blockbench "+where+" "+field+" must contain three finite numbers")
            return value
        converted={"from":transform_vector(vector(origin,"from")),"to":transform_vector(vector(destination,"to"))}
        faces=element.get("faces",{})
        if not isinstance(faces,dict):
            raise ValueError("Blockbench "+where+" faces must be an object")
        converted_faces={}
        for direction,face in faces.items():
            if direction not in directions or not isinstance(face,dict):
                raise ValueError("Blockbench "+where+" contains an invalid face")
            texture_ref=face.get("texture")
            if texture_ref is None or texture_ref == -1:
                continue
            if isinstance(texture_ref,int) and not isinstance(texture_ref,bool):
                if texture_ref < 0 or texture_ref >= len(textures):
                    raise ValueError("Blockbench "+where+" references an unknown texture index")
                texture_key=("layer" if role=="item_model" else "texture")+str(texture_ref)
            elif isinstance(texture_ref,str) and texture_ref in texture_keys:
                texture_key=texture_keys[texture_ref]
            else:
                raise ValueError("Blockbench "+where+" face texture must reference a declared texture")
            uv=face.get("uv")
            if not isinstance(uv,list) or len(uv)!=4 or any(
                isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number)
                for number in uv
            ):
                raise ValueError("Blockbench "+where+" face UV must contain four finite numbers")
            uv_width,uv_height=texture_uv_sizes[texture_key]
            converted_uv=[
                uv[0]*16/uv_width,
                uv[1]*16/uv_height,
                uv[2]*16/uv_width,
                uv[3]*16/uv_height,
            ]
            converted_face={"uv":converted_uv,"texture":"#"+texture_key}
            rotation=face.get("rotation")
            if rotation is not None:
                if type(rotation) is not int or rotation not in {0,90,180,270}:
                    raise ValueError("Blockbench "+where+" face rotation must be 0, 90, 180 or 270")
                if rotation:
                    converted_face["rotation"]=rotation
            cullface=face.get("cullface")
            if cullface is not None:
                if not isinstance(cullface,str) or cullface not in directions:
                    raise ValueError("Blockbench "+where+" has an invalid cullface")
                converted_face["cullface"]=cullface
            if "tintindex" in face:
                converted_face["tintindex"]=face["tintindex"]
            converted_faces[direction]=converted_face
        if not converted_faces:
            raise ValueError("Blockbench "+where+" has no textured faces")
        converted["faces"]=converted_faces
        rotation=element.get("rotation")
        if rotation is not None:
            if isinstance(rotation,list):
                angles=vector(rotation,"rotation")
                active_axes=[axis for axis,angle in zip(("x","y","z"),angles) if abs(angle)>1e-6]
                if len(active_axes)>1:
                    raise ValueError("Blockbench "+where+" multi-axis element rotation is not supported by Minecraft 1.20.1 models")
                if active_axes:
                    axis=active_axes[0]
                    declared_axis=element.get("rotation_axis")
                    if declared_axis is not None and declared_axis!=axis:
                        raise ValueError("Blockbench "+where+" rotation_axis does not match its rotation vector")
                    angle=angles[("x","y","z").index(axis)]
                    allowed_angles=(-45,-22.5,0,22.5,45)
                    matching_angle=next((allowed for allowed in allowed_angles if math.isclose(angle,allowed,rel_tol=0.0,abs_tol=1e-6)),None)
                    if matching_angle is None:
                        raise ValueError("Blockbench "+where+" element rotation must be -45, -22.5, 0, 22.5 or 45 degrees for Minecraft 1.20.1")
                    angle=matching_angle
                    if not all(math.isclose(scale[0],value,rel_tol=0.0,abs_tol=1e-9) for value in scale[1:]):
                        raise ValueError("Blockbench "+where+" rotated elements require uniform asset scale")
                    origin_value=element.get("origin")
                    if origin_value is None:
                        raise ValueError("Blockbench "+where+" rotated element requires an origin pivot")
                    converted["rotation"]={
                        "origin":transform_vector(vector(origin_value,"origin")),
                        "axis":axis,
                        "angle":angle,
                    }
                    rescale=element.get("rescale",False)
                    if type(rescale) is not bool:
                        raise ValueError("Blockbench "+where+" rotation rescale must be boolean")
                    if rescale:
                        converted["rotation"]["rescale"]=True
            elif isinstance(rotation,dict):
                if not isinstance(rotation.get("axis"),str) or rotation.get("axis") not in {"x","y","z"}:
                    raise ValueError("Blockbench "+where+" has an invalid element rotation")
                angle=rotation.get("angle")
                if isinstance(angle,bool) or not isinstance(angle,(int,float)) or not math.isfinite(angle):
                    raise ValueError("Blockbench "+where+" rotation angle must be finite")
                allowed_angles=(-45,-22.5,0,22.5,45)
                matching_angle=next((allowed for allowed in allowed_angles if math.isclose(angle,allowed,rel_tol=0.0,abs_tol=1e-6)),None)
                if matching_angle is None:
                    raise ValueError("Blockbench "+where+" element rotation must be -45, -22.5, 0, 22.5 or 45 degrees for Minecraft 1.20.1")
                angle=matching_angle
                if not all(math.isclose(scale[0],value,rel_tol=0.0,abs_tol=1e-9) for value in scale[1:]):
                    raise ValueError("Blockbench "+where+" rotated elements require uniform asset scale")
                converted["rotation"]={
                    "origin":transform_vector(vector(rotation.get("origin"),"rotation.origin")),
                    "axis":rotation["axis"],
                    "angle":angle,
                }
                if "rescale" in rotation:
                    if type(rotation["rescale"]) is not bool:
                        raise ValueError("Blockbench "+where+" rotation rescale must be boolean")
                    if rotation["rescale"]:
                        converted["rotation"]["rescale"]=True
            else:
                raise ValueError("Blockbench "+where+" element rotation must be a three-axis vector or Minecraft rotation object")
        if "shade" in element:
            if type(element["shade"]) is not bool:
                raise ValueError("Blockbench "+where+" shade must be boolean")
            converted["shade"]=element["shade"]
        converted_elements.append(converted)
    model={"textures":model_textures,"elements":converted_elements}
    if not converted_elements:
        if not model_textures:
            raise ValueError("Blockbench model without elements requires at least one texture: "+asset["source"])
        if role=="item_model":
            model["parent"]="minecraft:item/generated"
        else:
            if len(model_textures)!=1:
                raise ValueError("Blockbench block model without elements requires exactly one texture: "+asset["source"])
            model["parent"]="minecraft:block/cube_all"
            model["textures"]={"all":next(iter(model_textures.values()))}
    display=payload.get("display")
    if display is not None:
        if not isinstance(display,dict):
            raise ValueError("Blockbench display settings must be an object: "+asset["source"])
        model["display"]=display
    return model


def validate_minecraft_model(model, source_name):
    if not isinstance(model,dict):
        raise ValueError("imported model root must be a JSON object: "+source_name)
    if "parent" in model:
        if not isinstance(model["parent"],str) or not model["parent"].strip():
            raise ValueError("imported model parent must be non-empty text: "+source_name)
        parent_resource=model["parent"] if ":" in model["parent"] else "minecraft:"+model["parent"]
        content_pipeline._resource_id(parent_resource,source_name+" parent model")
    if "ambientocclusion" in model and type(model["ambientocclusion"]) is not bool:
        raise ValueError("imported model ambientocclusion must be boolean: "+source_name)
    if "gui_light" in model and (not isinstance(model["gui_light"],str) or model["gui_light"] not in {"front","side"}):
        raise ValueError("imported model gui_light must be front or side: "+source_name)
    textures=model.get("textures",{})
    if not isinstance(textures,dict) or any(
        not isinstance(name,str) or not name.strip()
        or not isinstance(value,str) or not value.strip()
        for name,value in textures.items()
    ):
        raise ValueError("imported model textures must map non-empty names to non-empty strings: "+source_name)
    for texture_name,texture_value in textures.items():
        if texture_value.startswith("#"):
            continue
        texture_resource=texture_value if ":" in texture_value else "minecraft:"+texture_value
        content_pipeline._resource_id(texture_resource,source_name+" texture "+texture_name)
    for texture_name in textures:
        visited=set()
        current=texture_name
        while textures[current].startswith("#"):
            if current in visited:
                raise ValueError("imported model texture alias cycle at #"+current+": "+source_name)
            visited.add(current)
            alias=textures[current][1:]
            if not alias or alias not in textures:
                raise ValueError("imported model texture alias #"+current+" references missing texture slot: "+source_name)
            current=alias
    if "elements" in model:
        if not isinstance(model["elements"],list):
            raise ValueError("imported model elements must be an array: "+source_name)
        directions={"north","south","east","west","up","down"}
        for index,element in enumerate(model["elements"]):
            where=f"{source_name} elements[{index}]"
            if not isinstance(element,dict):
                raise ValueError("imported model "+where+" must be an object")
            for field in ("from","to"):
                value=element.get(field)
                if not isinstance(value,list) or len(value)!=3 or any(
                    isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number)
                    for number in value
                ):
                    raise ValueError("imported model "+where+" "+field+" must contain three finite numbers")
            from_values=element["from"]
            to_values=element["to"]
            if any(value < -16 or value > 32 for value in from_values+to_values):
                raise ValueError("imported model "+where+" coordinates must stay within Minecraft 1.20.1 bounds [-16, 32]")
            if any(start > end for start,end in zip(from_values,to_values)):
                raise ValueError("imported model "+where+" from coordinates must not exceed to coordinates")
            faces=element.get("faces")
            if not isinstance(faces,dict) or not faces:
                raise ValueError("imported model "+where+" must contain at least one face")
            for direction,face in faces.items():
                if direction not in directions or not isinstance(face,dict):
                    raise ValueError("imported model "+where+" contains an invalid face")
                texture=face.get("texture")
                if not isinstance(texture,str) or not texture.strip():
                    raise ValueError("imported model "+where+" face texture must be non-empty text")
                if texture.startswith("#"):
                    if texture[1:] not in textures:
                        raise ValueError("imported model "+where+" face references missing texture slot "+texture)
                else:
                    texture_resource=texture if ":" in texture else "minecraft:"+texture
                    content_pipeline._resource_id(texture_resource,where+" face texture")
                uv=face.get("uv")
                if uv is not None and (
                    not isinstance(uv,list) or len(uv)!=4 or any(
                        isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number)
                        for number in uv
                    )
                ):
                    raise ValueError("imported model "+where+" face UV must contain four finite numbers")
                rotation=face.get("rotation")
                if rotation is not None and (type(rotation) is not int or rotation not in {0,90,180,270}):
                    raise ValueError("imported model "+where+" face rotation is invalid")
                cullface=face.get("cullface")
                if cullface is not None and (not isinstance(cullface,str) or cullface not in directions):
                    raise ValueError("imported model "+where+" cullface is invalid")
                tintindex=face.get("tintindex")
                if tintindex is not None and (isinstance(tintindex,bool) or not isinstance(tintindex,int)):
                    raise ValueError("imported model "+where+" tintindex must be an integer")
            if "shade" in element and type(element["shade"]) is not bool:
                raise ValueError("imported model "+where+" shade must be boolean")
            rotation=element.get("rotation")
            if rotation is not None:
                if not isinstance(rotation,dict) or not isinstance(rotation.get("axis"),str) or rotation["axis"] not in {"x","y","z"}:
                    raise ValueError("imported model "+where+" rotation axis is invalid")
                angle=rotation.get("angle")
                origin=rotation.get("origin")
                if isinstance(angle,bool) or not isinstance(angle,(int,float)) or not math.isfinite(angle):
                    raise ValueError("imported model "+where+" rotation angle must be finite")
                if angle not in (-45,-22.5,0,22.5,45):
                    raise ValueError("imported model "+where+" rotation angle must be -45, -22.5, 0, 22.5 or 45 degrees for Minecraft 1.20.1")
                if not isinstance(origin,list) or len(origin)!=3 or any(
                    isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number)
                    for number in origin
                ):
                    raise ValueError("imported model "+where+" rotation origin must contain three finite numbers")
                if "rescale" in rotation and type(rotation["rescale"]) is not bool:
                    raise ValueError("imported model "+where+" rotation rescale must be boolean")
    if "display" in model:
        display=model["display"]
        if not isinstance(display,dict):
            raise ValueError("imported model display must be an object: "+source_name)
        valid_transforms={
            "thirdperson_righthand","thirdperson_lefthand",
            "firstperson_righthand","firstperson_lefthand",
            "head","gui","ground","fixed",
        }
        for transform_name,transform in display.items():
            if transform_name not in valid_transforms or not isinstance(transform,dict):
                raise ValueError("imported model display contains an invalid transform: "+source_name)
            for vector_name in ("rotation","translation","scale"):
                vector=transform.get(vector_name)
                if vector is not None and (
                    not isinstance(vector,list) or len(vector)!=3 or any(
                        isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number)
                        for number in vector
                    )
                ):
                    raise ValueError("imported model display "+transform_name+" "+vector_name+" must contain three finite numbers: "+source_name)
    if "overrides" in model:
        overrides=model["overrides"]
        if not isinstance(overrides,list):
            raise ValueError("imported model overrides must be an array: "+source_name)
        for index,override in enumerate(overrides):
            where=source_name+" overrides["+str(index)+"]"
            if not isinstance(override,dict):
                raise ValueError("imported model override must be an object: "+where)
            predicate=override.get("predicate")
            model_reference=override.get("model")
            if not isinstance(predicate,dict) or not isinstance(model_reference,str) or not model_reference.strip():
                raise ValueError("imported model override requires a predicate object and model resource: "+where)
            for predicate_id,predicate_value in predicate.items():
                if not isinstance(predicate_id,str) or not predicate_id.strip():
                    raise ValueError("imported model override predicate keys must be resource IDs: "+where)
                predicate_resource=predicate_id if ":" in predicate_id else "minecraft:"+predicate_id
                content_pipeline._resource_id(predicate_resource,where+" predicate")
                if isinstance(predicate_value,bool) or not isinstance(predicate_value,(int,float)) or not math.isfinite(predicate_value):
                    raise ValueError("imported model override predicate values must be finite numbers: "+where)
            model_resource=model_reference if ":" in model_reference else "minecraft:"+model_reference
            content_pipeline._resource_id(model_resource,where+" model")
    if "parent" not in model and "elements" not in model:
        raise ValueError("imported model requires parent or elements: "+source_name)


def gen_generic_content_resources(data):
    content=data["content"]
    generated_texture_resources=set()
    for material in content.get("materials", []):
        ident=material["id"]
        forms=set(material["forms"])
        if "ore" in forms: generated_texture_resources.add(("block/"+ident+"_ore","metalcore:"+ident+"_ore"))
        if "raw_chunk" in forms: generated_texture_resources.add(("item/raw_"+ident+"_chunk","metalcore:raw_"+ident+"_chunk"))
        for form in ("ingot","nugget","dust","plate","alloy","alloy_plate"):
            if form in forms:
                registry_path=("raw_"+ident+"_chunk") if form=="raw_chunk" else ident+"_"+form
                generated_texture_resources.add(("item/"+ident+"_"+form,"metalcore:"+registry_path))
        if "storage_block" in forms: generated_texture_resources.add(("block/"+ident+"_block","metalcore:"+ident+"_block"))
    en_path=OUT/"assets/metalcore/lang/en_us.json"
    ru_path=OUT/"assets/metalcore/lang/ru_ru.json"
    en=json.loads(en_path.read_text(encoding="utf-8"))
    ru=json.loads(ru_path.read_text(encoding="utf-8"))
    for entry in content["items"]:
        path=entry["registry_id"].split(":",1)[1]
        if (OUT/f"assets/metalcore/models/item/{path}.json").exists():
            raise ValueError("generic item registry ID collides with existing Arcon item: "+entry["registry_id"])
        en["item.metalcore."+path]=entry["en"]
        ru["item.metalcore."+path]=entry["ru"]
        if entry["model"]["kind"]=="generated":
            write_json(OUT/f"assets/metalcore/models/item/{path}.json",{
                "parent":"minecraft:item/generated",
                "textures":{"layer0":entry["model"]["texture"]}})
    for entry in content["blocks"]:
        path=entry["registry_id"].split(":",1)[1]
        if (OUT/f"assets/metalcore/blockstates/{path}.json").exists():
            raise ValueError("generic block registry ID collides with existing Arcon block: "+entry["registry_id"])
        if (OUT/f"assets/metalcore/models/item/{path}.json").exists():
            raise ValueError("generic block item registry ID collides with existing Arcon item: "+entry["registry_id"])
        if (OUT/f"assets/metalcore/models/block/{path}.json").exists():
            raise ValueError("generic block model collides with existing Arcon resource: "+entry["registry_id"])
        loot_path=OUT/f"data/metalcore/loot_tables/blocks/{path}.json"
        if loot_path.exists():
            raise ValueError("generic block loot table collides with existing Arcon resource: "+entry["registry_id"])
        en["block.metalcore."+path]=entry["en"]
        ru["block.metalcore."+path]=entry["ru"]
        if entry["model"]["kind"]=="cube_all":
            block_model(path,entry["model"]["texture"])
        else:
            write_json(OUT/f"assets/metalcore/blockstates/{path}.json",{
                "variants":{"":{"model":f"metalcore:block/{path}"}}})
            write_json(OUT/f"assets/metalcore/models/item/{path}.json",{
                "parent":f"metalcore:block/{path}"})
        loot(path,path)
    for recipe in content["recipes"]:
        recipe_path=recipe["registry_id"].split(":",1)[1]
        recipe_file=OUT/f"data/metalcore/recipes/{recipe_path}.json"
        if recipe_file.exists():
            raise ValueError("generic recipe ID collides with existing Arcon recipe: "+recipe["registry_id"])
        if recipe["type"]=="shaped":
            recipe_data=shaped(recipe["pattern"],
                {symbol:item_ref(value) for symbol,value in recipe["key"].items()},
                recipe["output"],recipe["count"])
        elif recipe["type"] in ("smelting","blasting"):
            recipe_data={
                "type":"minecraft:"+recipe["type"],
                "ingredient":item_ref(recipe["ingredients"][0]),
                "result":recipe["output"],
                "experience":recipe["experience"],
                "cookingtime":recipe["cookingtime"],
            }
        else:
            recipe_type="metalcore:press" if recipe["type"]=="press" else "minecraft:crafting_shapeless"
            recipe_data=shapeless(recipe["ingredients"],recipe["output"],recipe["count"],recipe_type)
        write_json(recipe_file,recipe_data)
    imported_models=[]
    for asset in content["assets"]:
        source=(ROOT/asset["source"]).resolve()
        try:
            source.relative_to(ROOT.resolve())
        except ValueError as exc:
            raise ValueError("content asset source escapes repository root: "+asset["source"]) from exc
        if not source.is_file():
            raise FileNotFoundError("missing content asset source: "+str(source))
        if source.suffix.lower()!="."+asset["format"]:
            raise ValueError("content asset extension does not match declared format: "+asset["source"])
        namespace,resource_path=asset["resource"].split(":",1)
        if namespace!="metalcore":
            raise ValueError("content assets must use the metalcore namespace")
        if asset["role"]=="item_model":
            model_path=resource_path.removeprefix("item/")
            destination=OUT/f"assets/metalcore/models/item/{model_path}.json"
        elif asset["role"]=="block_model":
            model_path=resource_path.removeprefix("block/")
            destination=OUT/f"assets/metalcore/models/block/{model_path}.json"
        else:
            destination=OUT/f"assets/metalcore/textures/{resource_path}.png"
        if destination.exists():
            resource_path=asset["resource"].split(":",1)[1]
            generated_fallback=(asset["role"]=="texture" and (resource_path,asset["target"]) in generated_texture_resources)
            if not generated_fallback and not asset["replace"]:
                raise ValueError("content asset destination collides with existing Arcon resource; set replace=true only for an intentional replacement: "+asset["resource"])
        destination.parent.mkdir(parents=True,exist_ok=True)
        if asset["format"]=="bbmodel":
            try:
                project=json.loads(source.read_text(encoding="utf-8"))
            except (UnicodeDecodeError,json.JSONDecodeError) as exc:
                raise ValueError("invalid Blockbench project JSON: "+asset["source"]) from exc
            model=convert_bbmodel_to_java_model(project,asset,source,OUT,generated_texture_resources)
            validate_minecraft_model(model,asset["source"])
            write_json(destination,model)
            imported_models.append((asset["source"],model))
        elif asset["format"]=="json":
            shutil.copy2(source,destination)
            try:
                model=json.loads(destination.read_text(encoding="utf-8"))
            except (UnicodeDecodeError,json.JSONDecodeError) as exc:
                raise ValueError("invalid imported model JSON: "+asset["source"]) from exc
            validate_minecraft_model(model,asset["source"])
            imported_models.append((asset["source"],model))
        else:
            shutil.copy2(source,destination)
            try:
                with Image.open(destination) as imported_image:
                    imported_image.verify()
            except Exception as exc:
                raise ValueError("invalid imported PNG texture: "+asset["source"]) from exc
    for source_name,model in imported_models:
        parent=model.get("parent")
        if isinstance(parent,str) and parent.startswith("metalcore:"):
            content_pipeline._resource_id(parent,source_name+" parent model")
            parent_path=parent.split(":",1)[1]
            parent_file=OUT/f"assets/metalcore/models/{parent_path}.json"
            if not parent_file.is_file():
                raise ValueError("imported model references missing parent model "+parent+" from "+source_name)
        textures=model.get("textures",{})
        if not isinstance(textures,dict):
            raise ValueError("imported model textures must be an object: "+source_name)
        for texture in textures.values():
            if not isinstance(texture,str) or texture.startswith("#") or ":" not in texture:
                continue
            namespace,resource_path=texture.split(":",1)
            if namespace=="metalcore":
                texture_file=OUT/f"assets/{namespace}/textures/{resource_path}.png"
                if not texture_file.is_file():
                    raise ValueError("imported model references missing texture "+texture+" from "+source_name)
    model_root=OUT/"assets/metalcore/models"
    parent_by_model={}
    for model_file in sorted(model_root.rglob("*.json")):
        try:
            model_data=json.loads(model_file.read_text(encoding="utf-8"))
        except (UnicodeDecodeError,json.JSONDecodeError) as exc:
            raise ValueError("invalid generated model JSON: "+str(model_file)) from exc
        if not isinstance(model_data,dict):
            raise ValueError("generated model root must be an object: "+str(model_file))
        parent=model_data.get("parent")
        if isinstance(parent,str) and parent.startswith("metalcore:"):
            content_pipeline._resource_id(parent,str(model_file)+" parent model")
            parent_path=parent.split(":",1)[1]
            parent_file=model_root/(parent_path+".json")
            if not parent_file.is_file():
                raise ValueError("model references missing parent model "+parent+" from "+str(model_file))
            model_resource="metalcore:"+model_file.relative_to(model_root).with_suffix("").as_posix()
            parent_by_model[model_resource]=parent
        for override in model_data.get("overrides",[]):
            if not isinstance(override,dict):
                continue
            override_model=override.get("model")
            if not isinstance(override_model,str):
                continue
            override_resource=override_model if ":" in override_model else "minecraft:"+override_model
            if override_resource.startswith("metalcore:"):
                content_pipeline._resource_id(override_resource,str(model_file)+" override model")
                override_path=override_resource.split(":",1)[1]
                override_file=model_root/(override_path+".json")
                if not override_file.is_file():
                    raise ValueError("model references missing override model "+override_resource+" from "+str(model_file))
    completed_models=set()
    for start_model in sorted(parent_by_model):
        if start_model in completed_models:
            continue
        path_models=[]
        path_positions={}
        current_model=start_model
        while current_model in parent_by_model and current_model not in completed_models:
            if current_model in path_positions:
                cycle=path_models[path_positions[current_model]:]+[current_model]
                raise ValueError("model parent cycle: "+" -> ".join(cycle))
            path_positions[current_model]=len(path_models)
            path_models.append(current_model)
            current_model=parent_by_model[current_model]
        completed_models.update(path_models)
    for entry in content["items"]+content["blocks"]:
        model_kind=entry["model"]["kind"]
        if model_kind not in {"generated","cube_all"}:
            # Custom models own their texture references; validate those from the imported model itself.
            continue
        texture=entry["model"]["texture"]
        if texture.startswith("metalcore:"):
            namespace,resource_path=texture.split(":",1)
            texture_file=OUT/f"assets/{namespace}/textures/{resource_path}.png"
            if not texture_file.is_file():
                raise ValueError("generic content references missing texture "+texture+" for "+entry["id"])
    def append_tag(path, values):
        tag_path=OUT/path
        tag_path.parent.mkdir(parents=True,exist_ok=True)
        tag=json.loads(tag_path.read_text(encoding="utf-8")) if tag_path.is_file() else {"replace":False,"values":[]}
        current=tag.setdefault("values",[])
        for value in values:
            if value not in current: current.append(value)
        write_json(tag_path,tag)
    pickaxe_values=["metalcore:"+block["registry_id"].split(":",1)[1] for block in content["blocks"]]
    append_tag(Path("data/minecraft/tags/blocks/mineable/pickaxe.json"),pickaxe_values)
    for tier in ("stone","iron","diamond"):
        tier_values=["metalcore:"+block["registry_id"].split(":",1)[1]
                     for block in content["blocks"]
                     if block["tool_tier"]==tier or (tier=="diamond" and block["tool_tier"]=="netherite")]
        if tier_values:
            append_tag(Path(f"data/minecraft/tags/blocks/needs_{tier}_tool.json"),tier_values)
    # Vanilla has no needs_wood_tool or needs_netherite_tool block tags:
    # wood-tier blocks need no minimum-tier tag; netherite maps to diamond.
    for ore in content.get("worldgen",[]):
        biome,host,y_min,y_max=WORLD[ore["world"]]
        ore_data={
            "id":ore["id"],"world":ore["world"],"biome_tag":biome,"host_tag":host,
            "y_min":y_min,"y_max":y_max,"vein_size_min":1,"vein_size_max":8,
            "attempts":ore["attempts"],"rarity":ore["rarity"],"tool_tier":ore["tool_tier"],
            "hardness":ore["hardness"],"resistance":ore["resistance"],
        }
        block_path=ore["block_id"].split(":",1)[1]
        drop_path=ore["drop_id"].split(":",1)[1]
        worldgen(ore_data,block_path)
        loot_ore(block_path,drop_path,ORE_DROP_WEIGHTS)
    write_json(en_path,en)
    write_json(ru_path,ru)

def make_textures(data):
    item_dir=OUT/"assets/metalcore/textures/item"; block_dir=OUT/"assets/metalcore/textures/block"
    item_dir.mkdir(parents=True,exist_ok=True); block_dir.mkdir(parents=True,exist_ok=True)
    def load(name):
        p=REF/name
        if not p.is_file(): raise FileNotFoundError("Missing approved texture reference: "+str(p))
        im=Image.open(p).convert("RGBA")
        if im.size!=(16,16): raise ValueError("Reference texture must be 16x16: "+str(p))
        return im
    ingot=load("ingot_16x16.png"); nugget=load("nugget_16x16.png"); raw=load("raw_chunk_16x16.png"); ore=load("ore_16x16.png"); crystal=load("crystal_16x16.png")
    # A dedicated 16x16 inventory sprite: short shaft, metal head and rear fletching.
    bolt=Image.new("RGBA",(16,16),(0,0,0,0)); bd=ImageDraw.Draw(bolt)
    bd.line((4,12,11,5),fill=(83,61,42,255),width=2)
    bd.line((5,11,11,5),fill=(157,119,76,255),width=1)
    bd.polygon([(9,7),(12,2),(14,3),(12,8)],fill=(190,199,207,255),outline=(67,76,84,255))
    bd.line((12,3,14,2),fill=(224,230,234,255),width=1)
    bd.polygon([(3,11),(2,14),(6,13)],fill=(126,137,145,255),outline=(65,73,80,255))
    bd.polygon([(5,13),(7,15),(8,11)],fill=(163,171,177,255),outline=(65,73,80,255))
    bolt.save(item_dir/"bolt.png")
    # Generic paper-plan icon only; it intentionally contains no weapon or module silhouette.
    weapon_blueprint=Image.new("RGBA",(16,16),(0,0,0,0)); wbd=ImageDraw.Draw(weapon_blueprint)
    wbd.polygon([(3,1),(11,1),(14,4),(14,14),(3,14)],fill=(220,229,237,255),outline=(67,91,116,255))
    wbd.line((11,1,11,4,14,4),fill=(67,91,116,255),width=1)
    wbd.line((5,6,12,6),fill=(54,111,161,255),width=1)
    wbd.line((5,8,12,8),fill=(54,111,161,255),width=1)
    wbd.line((5,10,10,10),fill=(54,111,161,255),width=1)
    weapon_blueprint.save(item_dir/"weapon_blueprint.png")
    def tint(src,hexcol):
        c=tuple(int(hexcol[i:i+2],16) for i in (1,3,5)); out=Image.new("RGBA",(16,16))
        for y in range(16):
            for x in range(16):
                r,g,b,a=src.getpixel((x,y))
                if not a: continue
                lum=(.2126*r+.7152*g+.0722*b)/255
                out.putpixel((x,y),tuple(max(0,min(255,round(v*lum))) for v in c)+(a,))
        return out
    def ore_tint(hexcol):
        c=tuple(int(hexcol[i:i+2],16) for i in (1,3,5)); out=ore.copy()
        for y in range(16):
            for x in range(16):
                r,g,b,a=ore.getpixel((x,y))
                if b>r+12 and b>g+2:
                    lum=(.2126*r+.7152*g+.0722*b)/255
                    out.putpixel((x,y),tuple(max(0,min(255,round(v*lum))) for v in c)+(a,))
        return out
    def dust(hexcol):
        c=tuple(int(hexcol[i:i+2],16) for i in (1,3,5)); out=Image.new("RGBA",(16,16))
        points=[(7,11),(8,10),(9,10),(6,12),(7,12),(8,11),(9,11),(10,11),(5,13),(6,13),(7,13),(8,13),(9,12),(10,12),(11,12),(4,14),(5,14),(6,14),(7,14),(8,14),(9,14),(10,14),(11,13),(12,13),(3,14),(12,14),(5,10),(10,9)]
        for x,y in points:
            s=1.1 if y<12 else (.62 if y==14 else .86)
            out.putpixel((x,y),tuple(int(v*s) for v in c)+(255,))
        return out
    def plate(hexcol):
        c=tuple(int(hexcol[i:i+2],16) for i in (1,3,5)); out=Image.new("RGBA",(16,16))
        for y in range(5,12):
            for x in range(2,14):
                s=1.12 if y==5 or x==2 else (.48 if y==11 or x==13 else .84)
                out.putpixel((x,y),tuple(min(255,int(v*s)) for v in c)+(255,))
        return out
    def block(hexcol):
        c=tuple(int(hexcol[i:i+2],16) for i in (1,3,5)); out=Image.new("RGBA",(16,16))
        for y in range(16):
            for x in range(16):
                s=.62 if x==0 or y==0 else (.48 if x==15 or y==15 else (1.08 if y<3 else .88))
                vals=[max(0,min(255,int(v*s))) for v in c]
                if x in (0,15) or y in (0,15): vals=[int(v*.55) for v in vals]
                out.putpixel((x,y),tuple(vals)+(255,))
        return out
    for m in data["metals"]:
        i=m["id"]; c=m["color"]
        if not m["vanilla_base"]:
            tint(raw,c).save(item_dir/f"raw_{i}_chunk.png")
            tint(ingot,c).save(item_dir/f"{i}_ingot.png")
            tint(nugget,c).save(item_dir/f"{i}_nugget.png")
            block(c).save(block_dir/f"{i}_block.png")
        if m["ore_enabled"]:
            ore_tint(c).save(block_dir/f"{i}_ore.png")
        plate(c).save(item_dir/f"{i}_plate.png")
        if m["dust"]: dust(c).save(item_dir/f"{i}_dust.png")
        # Small clean 16x16 inventory icons; working surfaces are metal, handles stay wood.
        base=tuple(int(c[j:j+2],16) for j in (1,3,5))
        def icon(kind):
            im=Image.new("RGBA",(16,16),(0,0,0,0)); d=ImageDraw.Draw(im)
            hi=tuple(min(255,int(v*1.22)) for v in base); lo=tuple(int(v*.55) for v in base)
            if kind=="helmet":
                d.rectangle((4,3,11,5),fill=hi+(255,)); d.rectangle((3,5,12,10),fill=base+(255,)); d.rectangle((5,10,10,11),fill=lo+(255,))
            elif kind=="chestplate":
                d.polygon([(5,2),(7,3),(9,3),(11,2),(14,5),(12,8),(12,13),(4,13),(4,8),(2,5)],fill=base+(255,),outline=hi+(255,))
                d.rectangle((7,4,8,11),fill=hi+(255,))
            elif kind=="leggings":
                d.rectangle((3,2,12,6),fill=hi+(255,)); d.polygon([(3,6),(7,6),(7,14),(4,14)],fill=base+(255,)); d.polygon([(8,6),(12,6),(11,14),(8,14)],fill=base+(255,))
            elif kind=="boots":
                d.rectangle((3,4,7,10),fill=base+(255,)); d.rectangle((9,4,13,10),fill=base+(255,)); d.rectangle((2,10,7,13),fill=hi+(255,)); d.rectangle((8,10,14,13),fill=hi+(255,))
            elif kind=="sword":
                d.line((4,13,12,3),fill=hi+(255,),width=3); d.line((3,12,7,15),fill=(115,78,43,255),width=2); d.line((6,10,10,13),fill=lo+(255,),width=2)
            elif kind=="pickaxe":
                d.line((7,5,10,14),fill=(125,85,48,255),width=2); d.line((2,5,13,3),fill=hi+(255,),width=3); d.line((2,5,4,8),fill=base+(255,),width=2)
            elif kind=="axe":
                d.line((7,5,10,14),fill=(125,85,48,255),width=2); d.polygon([(4,2),(12,2),(14,5),(11,8),(7,6)],fill=base+(255,),outline=hi+(255,))
            elif kind=="shovel":
                d.line((7,4,10,14),fill=(125,85,48,255),width=2); d.polygon([(4,2),(11,2),(12,6),(8,8),(4,6)],fill=base+(255,),outline=hi+(255,))
            else:
                d.line((7,6,10,14),fill=(125,85,48,255),width=2); d.line((3,3,12,3),fill=hi+(255,),width=3); d.line((5,3,5,7),fill=base+(255,),width=2)
            return im
        for kind in ("helmet","chestplate","leggings","boots","sword","pickaxe","axe","shovel","hoe"):
            icon(kind).save(item_dir/f"{i}_{kind}.png")
        # Standard 64x32 armor layer textures for the vanilla humanoid armor renderer.
        for layer in (1,2):
            armor=Image.new("RGBA",(64,32),(0,0,0,0)); ad=ImageDraw.Draw(armor)
            hi=tuple(min(255,int(v*1.18)) for v in base); shade=tuple(int(v*.58) for v in base)
            ad.rectangle((20,0,27,7),fill=hi+(255,))
            ad.rectangle((16,8,31,19),fill=base+(255,))
            ad.rectangle((32,8,47,19),fill=shade+(255,))
            ad.rectangle((0,8,15,19),fill=base+(255,))
            ad.rectangle((48,8,63,19),fill=shade+(255,))
            if layer==1:
                ad.rectangle((20,20,27,31),fill=base+(255,)); ad.rectangle((28,20,35,31),fill=shade+(255,))
            else:
                ad.rectangle((4,20,11,31),fill=base+(255,)); ad.rectangle((12,20,19,31),fill=shade+(255,))
            armor_path=OUT/f"assets/metalcore/textures/models/armor/{i}_layer_{layer}.png"
            armor_path.parent.mkdir(parents=True,exist_ok=True)
            armor.save(armor_path)
    for m in data["mineral_dusts"]:
        dust(m["color"]).save(item_dir/f"{m['id']}_dust.png"); ore_tint(m["color"]).save(block_dir/f"{m['id']}_ore.png")
    for m in data["crystals"]:
        tint(crystal,m["color"]).save(item_dir/f"{m['id']}_crystal.png"); ore_tint(m["color"]).save(block_dir/f"{m['id']}_ore.png")
    for a in data["alloys"]:
        plate(a["color"]).save(item_dir/f"{a['id']}_alloy.png")
        plate(a["color"]).save(item_dir/f"{a['id']}_alloy_plate.png")
    for material in data["content"]["materials"]:
        ident=material["id"]; c=material["color"]; forms=set(material["forms"])
        if "raw_chunk" in forms: tint(raw,c).save(item_dir/f"raw_{ident}_chunk.png")
        if "ingot" in forms: tint(ingot,c).save(item_dir/f"{ident}_ingot.png")
        if "nugget" in forms: tint(nugget,c).save(item_dir/f"{ident}_nugget.png")
        if "dust" in forms: dust(c).save(item_dir/f"{ident}_dust.png")
        if "plate" in forms: plate(c).save(item_dir/f"{ident}_plate.png")
        if "alloy" in forms: plate(c).save(item_dir/f"{ident}_alloy.png")
        if "alloy_plate" in forms: plate(c).save(item_dir/f"{ident}_alloy_plate.png")
        if "ore" in forms: ore_tint(c).save(block_dir/f"{ident}_ore.png")
        if "storage_block" in forms: block(c).save(block_dir/f"{ident}_block.png")


# Arcon 0.4.0 catalogue correction: larger planetary catalogue and two-tier alloys.
from itertools import combinations

def make_catalog():
    equipment_catalogue = load_metal_equipment_catalogue()
    alloy_rules = load_alloy_compatibility_catalogue()
    equipment_profiles = equipment_catalogue["profiles"]
    harvest_tiers = {1: "stone", 2: "iron", 3: "diamond"}
    metals = []
    for entry in load_metal_catalogue():
        profile_id = entry["equipment_profile"]
        if profile_id not in equipment_profiles:
            raise ValueError("metal " + entry["id"] + " references unknown equipment profile " + repr(profile_id))
        equipment = equipment_profiles[profile_id]
        biome, host, y0, y1 = WORLD[entry["world"]]
        metal = dict(entry)
        metal.update({
            "biome_tag": biome, "host_tag": host, "y_min": y0, "y_max": y1,
            "vein_size_min": 1, "vein_size_max": 8,
            "tool_tier": harvest_tiers[equipment["harvest_level"]],
            "equipment": equipment,
        })
        metals.append(metal)
    used_profiles = {metal["equipment_profile"] for metal in metals}
    unused_profiles = sorted(set(equipment_profiles) - used_profiles)
    if unused_profiles:
        raise ValueError("unused metal equipment profiles: " + ", ".join(unused_profiles))
    mineral_src=load_mineral_catalogue()
    minerals=[]
    for entry in mineral_src:
        biome,host,y0,y1=WORLD["overworld"]
        minerals.append(dict(id=entry["id"],ru=entry["ru"],en=entry["en"],color=entry["color"],
            world="overworld",biome_tag=biome,host_tag=host,y_min=y0,y_max=y1,
            vein_size_min=1,vein_size_max=8,attempts=entry["attempts"],rarity=entry["rarity"],
            tool_tier=entry["tool_tier"],hardness=entry["hardness"],resistance=entry["resistance"]))
    crystal_src=load_crystal_catalogue()
    crystals=[]
    for entry in crystal_src:
        ident,ru,en,world=entry["id"],entry["ru"],entry["en"],entry["world"]
        biome,host,y0,y1=WORLD[world]
        crystals.append(dict(id=ident,ru=ru,en=en,color=entry["color"],
            world=world,biome_tag=biome,host_tag=host,y_min=y0,y_max=y1,
            vein_size_min=1,vein_size_max=8,attempts=entry["attempts"],rarity=entry["rarity"],
            tool_tier=entry["tool_tier"],hardness=entry["hardness"],resistance=entry["resistance"]))
    # Each crystal has one registry ID and one texture pair; no planet-prefixed duplicates.
    families=[
        ("structural","Конструкционный","Structural"),
        ("corrosion_resistant","Коррозионностойкий","Corrosion-resistant"),
        ("heat_resistant","Жаростойкий","Heat-resistant"),
        ("lightweight","Лёгкий","Lightweight"),
        ("conductive","Проводящий","Conductive"),
        ("magnetic","Магнитный","Magnetic"),
        ("refractory","Тугоплавкий","Refractory"),
        ("wear_resistant","Износостойкий","Wear-resistant"),
        ("aerospace","Аэрокосмический","Aerospace"),
        ("precision","Прецизионный","Precision"),
        ("spring","Пружинный","Spring"),
        ("chemical_resistant","Химически стойкий","Chemical-resistant")]
    alloys=[]
    metal_pairs=set(); cursor=0; metal_count=min(len(metals),90)
    while len(metal_pairs)<100:
        ai=(cursor*37+7)%metal_count
        bi=(ai+1+(cursor*53+13)%(metal_count-1))%metal_count
        metal_pairs.add(tuple(sorted((ai,bi))))
        cursor+=1
    # Preserve the existing deterministic alloy naming/composition scheme, but use
    # the approved catalogue size: 100 tier-1 pairs and 150 tier-2 pairs.
    pairs=[(metals[a],metals[b]) for a,b in sorted(metal_pairs)]
    for i,(a,b) in enumerate(pairs):
        fid,fru,fen=families[i%len(families)]
        ratio=((1,1),(2,1),(1,2),(3,1),(1,3))[i%5]
        alloys.append(dict(id=f"{fid}_{a['id']}_{b['id']}",
            ru=f"{a['ru']}–{b['ru']} {fru.lower()} сплав",
            en=f"{a['en']}-{b['en']} {fen} alloy",color=colour(i+350,0.34,0.88),
            tier=1,family=fid,composition=[
                dict(metal=a["id"],parts=ratio[0]),dict(metal=b["id"],parts=ratio[1])]))
    candidates=[]
    for ai,bi in combinations(range(100),2):
        a_metals={x["metal"] for x in alloys[ai]["composition"]}
        b_metals={x["metal"] for x in alloys[bi]["composition"]}
        if a_metals.intersection(b_metals): candidates.append((ai,bi))
    if len(candidates)<150: raise ValueError("not enough shared-metal pairs for second-stage alloys")
    step=max(1,len(candidates)//150)
    used=candidates[::step][:150]
    if len(used)<150:
        selected=set(used)
        used += [pair for pair in candidates if pair not in selected][:150-len(used)]
    for i,(ai,bi) in enumerate(used):
        a,b=alloys[ai],alloys[bi]
        fid,fru,fen=families[(i+5)%len(families)]
        ratio=((1,1),(2,1),(1,2))[i%3]
        alloys.append(dict(id=f"synergy_{a['id']}_{b['id']}",
            ru=f"{fru} композит «{a['ru']} + {b['ru']}»",
            en=f"{fen} composite ({a['en']} + {b['en']})",
            color=colour(i+900,0.3,0.9),tier=2,family=fid,
            composition=[dict(alloy=a["id"],parts=ratio[0]),dict(alloy=b["id"],parts=ratio[1])]))
    alloy_candidates = find_compatible_alloy_candidates(metals, alloy_rules)
    known_metal_ids={metal["id"] for metal in metals}
    known_alloy_ids={alloy["id"] for alloy in alloys}
    known_alloy_compositions=[]
    for alloy in alloys:
        composition=[]
        for component in alloy["composition"]:
            if "metal" in component:
                composition.append(("metal",component["metal"],component["parts"]))
            else:
                composition.append(("alloy",component["alloy"],component["parts"]))
        known_alloy_compositions.append(tuple(sorted(composition)))
    known_item_ids={"metalcore:bolt","metalcore:ak47","metalcore:coal_generator","metalcore:press","metalcore:crusher","metalcore:stone_pebble","metalcore:metal_crafting_table",
                    "metalcore:energy_cable","metalcore:fluid_pipe","metalcore:gas_pipe","metalcore:item_pipe"}
    known_block_ids={"metalcore:coal_generator","metalcore:press","metalcore:crusher","metalcore:metal_crafting_table","metalcore:energy_cable",
                     "metalcore:fluid_pipe","metalcore:gas_pipe","metalcore:item_pipe"}
    equipment_parts=("helmet","chestplate","leggings","boots","sword","pickaxe","axe","shovel","hoe")
    for metal in metals:
        ident=metal["id"]
        known_item_ids.add("metalcore:"+ident+"_plate")
        if metal["dust"]: known_item_ids.add("metalcore:"+ident+"_dust")
        if not metal["vanilla_base"]:
            known_item_ids.update({
                "metalcore:raw_"+ident+"_chunk","metalcore:"+ident+"_ingot",
                "metalcore:"+ident+"_nugget","metalcore:"+ident+"_block",
            })
            known_block_ids.add("metalcore:"+ident+"_block")
        if metal["ore_enabled"]:
            known_item_ids.add("metalcore:"+ident+"_ore")
            known_block_ids.add("metalcore:"+ident+"_ore")
        known_item_ids.update("metalcore:"+ident+"_"+part for part in equipment_parts)
    for mineral in minerals:
        known_item_ids.add("metalcore:"+mineral["id"]+"_dust")
        known_item_ids.add("metalcore:"+mineral["id"]+"_ore")
        known_block_ids.add("metalcore:"+mineral["id"]+"_ore")
    for crystal in crystals:
        known_item_ids.add("metalcore:"+crystal["id"]+"_crystal")
        known_item_ids.add("metalcore:"+crystal["id"]+"_ore")
        known_block_ids.add("metalcore:"+crystal["id"]+"_ore")
    for alloy in alloys:
        known_item_ids.add("metalcore:"+alloy["id"]+"_alloy")
        known_item_ids.add("metalcore:"+alloy["id"]+"_alloy_plate")
    known_material_names={
        **{("metal",metal["id"]):(metal["ru"],metal["en"]) for metal in metals},
        **{("alloy",alloy["id"]):(alloy["ru"],alloy["en"]) for alloy in alloys},
    }
    known_material_colors={
        **{("metal",metal["id"]):metal["color"] for metal in metals},
        **{("alloy",alloy["id"]):alloy["color"] for alloy in alloys},
    }
    content=content_pipeline.load_content_catalogue(
        known_metal_ids=known_metal_ids,
        known_alloy_ids=known_alloy_ids,
        known_item_ids=known_item_ids,
        known_block_ids=known_block_ids,
        known_material_names=known_material_names,
        known_material_colors=known_material_colors,
        known_alloy_compositions=known_alloy_compositions,
        world_definitions=WORLD,
    )
    return dict(schema_version=2,metals=metals,mineral_dusts=minerals,crystals=crystals,alloys=alloys,
                alloy_compatibility=alloy_rules,alloy_candidates=alloy_candidates,content=content)

def validate(data):
    ids=[x["id"] for group in ("metals","mineral_dusts","crystals","alloys") for x in data[group]]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate resource catalogue ID")
    if len(data["mineral_dusts"]) != 24:
        raise ValueError(f"Arcon 0.5.3 requires exactly 24 natural mineral dusts, found {len(data['mineral_dusts'])}")
    expected_crystal_ids = ['amethyst','ruby','sapphire','topaz','emeraldine','garnet','opal','tourmaline','zircon','quartz_crystal','void_crystal','energy_crystal','xenocrystal','luminite','heliodor','selenite','mars_opal','red_beryl','sulfur_crystal','obsidian_crystal','ice_crystal','iridescent_crystal','plasma_crystal','deep_core_crystal']
    actual_crystal_ids = {x["id"] for x in data["crystals"]}
    if actual_crystal_ids != set(expected_crystal_ids):
        missing = sorted(set(expected_crystal_ids) - actual_crystal_ids)
        unexpected = sorted(actual_crystal_ids - set(expected_crystal_ids))
        raise ValueError(f"crystal roster mismatch: missing={missing}, unexpected={unexpected}")
    if any(not metal.get("dust") for metal in data["metals"]):
        raise ValueError("every Arcon 0.5.3 metal must have a dust item")
    if any(ore["world"] != "overworld" for ore in data["metals"] + data["mineral_dusts"]):
        raise ValueError("current metal and natural mineral rosters must be Overworld-only")
    if any("_planetary_" in ore["id"] for ore in data["mineral_dusts"]):
        raise ValueError("planetary mineral-dust duplicate IDs are not allowed in Arcon 0.5.3")
    if len(data["alloys"]) != 250:
        raise ValueError(f"Arcon alloy catalogue requires exactly 250 entries, found {len(data['alloys'])}")
    metal_ids={x["id"] for x in data["metals"]}
    if any(m.get("plate_ingot_cost") not in (3, 6, 9) for m in data["metals"]):
        raise ValueError("every metal must have a 3/6/9 ingot plate cost")
    tier1={x["id"] for x in data["alloys"] if x.get("tier")==1}
    tier2=[x for x in data["alloys"] if x.get("tier")==2]
    if len(tier1)!=100 or len(tier2)!=150:
        raise ValueError("two-stage alloy catalogue must contain exactly 100 tier-1 and 150 tier-2 entries")
    for group in ("metals","mineral_dusts","crystals"):
        for ore in data[group]:
            if ore["world"] not in WORLD or ore["y_min"]>=ore["y_max"] or ore["vein_size_min"]!=1 or ore["vein_size_max"]!=8 or min(ore["attempts"],ore["rarity"])<1:
                raise ValueError("invalid ore worldgen: "+ore["id"])
            if ore["biome_tag"]!=WORLD[ore["world"]][0] or ore["host_tag"]!=WORLD[ore["world"]][1]:
                raise ValueError("ore world/host tag mismatch: "+ore["id"])
    compositions=set()
    for alloy in data["alloys"]:
        tier=alloy.get("tier")
        comp=alloy.get("composition")
        if not isinstance(comp,list) or len(comp)!=2:
            raise ValueError("invalid composition: "+alloy["id"])
        component_key="metal" if tier==1 else "alloy" if tier==2 else None
        if component_key is None:
            raise ValueError("unknown alloy tier: "+alloy["id"])
        expected_fields={component_key,"parts"}
        for component in comp:
            if not isinstance(component,dict) or set(component)!=expected_fields:
                raise ValueError("invalid composition component: "+alloy["id"])
            parts=component["parts"]
            if not isinstance(parts,int) or isinstance(parts,bool) or parts<=0:
                raise ValueError("composition parts must be a positive integer: "+alloy["id"])
        component_ids=[component[component_key] for component in comp]
        if tier==1:
            if any(not isinstance(component_id,str) or component_id not in metal_ids for component_id in component_ids):
                raise ValueError("invalid first-stage composition: "+alloy["id"])
            if component_ids[0]==component_ids[1]:
                raise ValueError("tier-1 alloy requires two different metals: "+alloy["id"])
        elif tier==2:
            if any(not isinstance(component_id,str) or component_id not in tier1 for component_id in component_ids):
                raise ValueError("invalid second-stage composition: "+alloy["id"])
            if component_ids[0]==component_ids[1]:
                raise ValueError("second stage requires two different alloys")
        key=(tier,tuple(sorted((component[component_key],component["parts"]) for component in comp)))
        if key in compositions: raise ValueError("duplicate alloy composition: "+alloy["id"])
        compositions.add(key)


def main():
    data=make_catalog(); validate(data)
    if OUT.exists(): shutil.rmtree(OUT)
    gen_resources(data); make_textures(data)
    texture_report=apply_claude_texture_packs(
        RESOURCE_ARCHIVE_PATH, TOOL_ARCHIVE_PATH, OUT,
        {m["id"] for m in data["metals"]},
        expected_archive_hashes=EXPECTED_ARCHIVE_HASHES,
        dust_archive=DUST_ARCHIVE_PATH,
        expected_dust_archive_sha256=EXPECTED_DUST_ARCHIVE_SHA256,
        mineral_catalogue_ids={m["id"] for m in data["mineral_dusts"]},
    )
    armor_report=apply_claude_armor(ROOT/ARCHIVE_PATH, OUT, {m["id"] for m in data["metals"]})
    if armor_report["incomplete_ids"]:
        raise ValueError("incomplete Claude armor sets: "+", ".join(armor_report["incomplete_ids"]))
    full_texture_report=apply_full_texture_pack(
        FULL_TEXTURE_ARCHIVE_PATH, OUT,
        {m["id"] for m in data["metals"]},
        {m["id"] for m in data["mineral_dusts"]},
        {m["id"] for m in data["crystals"]},
        expected_sha256=FULL_TEXTURE_ARCHIVE_SHA256,
    )
    texture_overlay_report=apply_texture_overlays(
        ROOT/"assets/texture_packs/arcon_pressed.zip",
        ROOT/"assets/texture_packs/ARCON_SPLAVY_250.zip",
        OUT, data["metals"], data["alloys"],
    )
    gen_generic_content_resources(data)
    print(json.dumps({"metals":len(data["metals"]),"metal_dusts":sum(m["dust"] for m in data["metals"]),"mineral_dusts":len(data["mineral_dusts"]),"crystals":len(data["crystals"]),"alloys":len(data["alloys"]),"ores":sum(m["ore_enabled"] for m in data["metals"])+len(data["mineral_dusts"])+len(data["crystals"]),"claude_textures":texture_report,"claude_armor":armor_report,"claude_full_texture_pack":full_texture_report,"texture_overlays":texture_overlay_report},ensure_ascii=False))
if __name__=="__main__": main()
