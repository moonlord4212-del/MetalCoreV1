import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_catalog

EXPECTED_METAL_IDS = set("actinium aluminum americium antimony arsenic barium berkelium beryllium bismuth bohrium boron cadmium calcium californium cerium cesium chromium cobalt copernicium copper curium darmstadtium dubnium dysprosium einsteinium erbium europium fermium flerovium francium gadolinium gallium germanium gold hafnium hassium holmium indium iridium iron lanthanum lawrencium lead lithium livermorium lutetium magnesium manganese meitnerium mendelevium mercury molybdenum moscovium neodymium neptunium nickel nihonium niobium nobelium osmium palladium platinum plutonium polonium potassium praseodymium promethium protactinium radium rhenium rhodium roentgenium rubidium ruthenium rutherfordium samarium scandium seaborgium selenium silicon silver sodium strontium tantalum technetium tellurium terbium thallium thorium thulium tin titanium tungsten uranium vanadium ytterbium yttrium zinc zirconium".split())


class Arcon052CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = generate_catalog.make_catalog()
        generate_catalog.validate(cls.catalogue)

    def test_exact_primary_roster_sizes_and_ids(self):
        self.assertEqual(len(self.catalogue["metals"]), 99)
        self.assertEqual(len(self.catalogue["mineral_dusts"]), 24)
        self.assertEqual({m["id"] for m in self.catalogue["metals"]}, EXPECTED_METAL_IDS)
        expected_crystals = set("amethyst ruby sapphire topaz emeraldine garnet opal tourmaline zircon quartz_crystal void_crystal energy_crystal xenocrystal luminite heliodor selenite mars_opal red_beryl sulfur_crystal obsidian_crystal ice_crystal iridescent_crystal plasma_crystal deep_core_crystal".split())
        self.assertEqual({x["id"] for x in self.catalogue["crystals"]}, expected_crystals)
        self.assertEqual(len(self.catalogue["crystals"]), 24)
        self.assertFalse(any("_planetary_" in x["id"] for x in self.catalogue["crystals"]))

    def test_russian_metal_item_names_use_explicit_genitive_forms(self):
        self.assertEqual(set(generate_catalog.METAL_GENITIVE_RU), {m["id"] for m in self.catalogue["metals"]})
        self.assertEqual(generate_catalog.METAL_GENITIVE_RU["iridium"], "иридия")
        self.assertEqual(generate_catalog.METAL_GENITIVE_RU["copper"], "меди")
        self.assertEqual(generate_catalog.METAL_GENITIVE_RU["iron"], "железа")
        self.assertEqual(set(generate_catalog.METAL_ADJECTIVE_RU), {m["id"] for m in self.catalogue["metals"]})
        self.assertEqual(generate_catalog.adjective_form_ru("iridium", "helmet"), "иридиевый")
        self.assertEqual(generate_catalog.adjective_form_ru("copper", "sword"), "медный")
        self.assertEqual(generate_catalog.adjective_form_ru("copper", "pickaxe"), "медная")
        self.assertEqual(generate_catalog.adjective_form_ru("silver", "leggings"), "серебряные")
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            locale = json.loads((output / "assets/metalcore/lang/ru_ru.json").read_text(encoding="utf-8"))
            expected = {
                "item.metalcore.iridium_ingot": "Слиток иридия",
                "item.metalcore.iridium_nugget": "Самородок иридия",
                "item.metalcore.iridium_dust": "Пыль иридия",
                "item.metalcore.iridium_plate": "Пластина иридия",
                "block.metalcore.iridium_ore": "Руда: иридия",
                "block.metalcore.iridium_block": "Блок иридия",
                "item.metalcore.iridium_helmet": "Иридиевый шлем",
                "item.metalcore.copper_sword": "Медный меч",
                "item.metalcore.copper_pickaxe": "Медная кирка",
                "item.metalcore.silver_leggings": "Серебряные поножи",
                "item.metalcore.tin_boots": "Оловянные ботинки",
            }
            for key, value in expected.items():
                with self.subTest(key=key):
                    self.assertEqual(locale[key], value)

    def test_all_metals_have_dust_and_overworld_ore(self):
        for metal in self.catalogue["metals"]:
            with self.subTest(metal=metal["id"]):
                self.assertTrue(metal["dust"])
                self.assertEqual(metal["world"], "overworld")
                self.assertEqual(metal["biome_tag"], "minecraft:is_overworld")
                self.assertEqual(metal["host_tag"], "minecraft:stone_ore_replaceables")

    def test_natural_mineral_roster_is_24_overworld_entries_without_planetary_copies(self):
        minerals = self.catalogue["mineral_dusts"]
        self.assertEqual(len(minerals), 24)
        self.assertFalse(any("_planetary_" in x["id"] for x in minerals))
        self.assertTrue(all(x["world"] == "overworld" for x in minerals))

    def test_two_stage_alloy_catalogue(self):
        alloys = self.catalogue["alloys"]
        first = [a for a in alloys if a["tier"] == 1]
        second = [a for a in alloys if a["tier"] == 2]
        self.assertEqual(len(first), 100)
        self.assertEqual(len(second), 150)
        first_ids = {a["id"] for a in first}
        base_ids = {m["id"] for m in self.catalogue["metals"]}
        used_base_ids = {x["metal"] for alloy in first for x in alloy["composition"]}
        self.assertEqual(used_base_ids, {m["id"] for m in self.catalogue["metals"][:90]})
        unordered_pairs = [tuple(sorted(x["metal"] for x in alloy["composition"])) for alloy in first]
        self.assertEqual(len(unordered_pairs), len(set(unordered_pairs)))
        first_by_id = {a["id"]: a for a in first}
        for alloy in first:
            self.assertEqual(len(alloy["composition"]), 2)
            self.assertTrue(all(x["metal"] in base_ids for x in alloy["composition"]))
        for alloy in second:
            self.assertEqual(len(alloy["composition"]), 2)
            self.assertEqual(len({x["alloy"] for x in alloy["composition"]}), 2)
            self.assertTrue(all(x["alloy"] in first_ids for x in alloy["composition"]))
            left = {x["metal"] for x in first_by_id[alloy["composition"][0]["alloy"]]["composition"]}
            right = {x["metal"] for x in first_by_id[alloy["composition"][1]["alloy"]]["composition"]}
            self.assertTrue(left.intersection(right))

    def test_plate_costs_follow_ore_frequency_and_generate_press_recipes(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            by_frequency = sorted(self.catalogue["metals"],
                                  key=lambda m: (-(m["attempts"] / m["rarity"]), m["id"]))
            expected = {m["id"]: (9 if i < 33 else 6 if i < 66 else 3)
                        for i, m in enumerate(by_frequency)}
            for metal in self.catalogue["metals"]:
                ident = metal["id"]
                self.assertEqual(metal["plate_ingot_cost"], expected[ident])
                path = output / "data/metalcore/recipes/press" / f"{ident}_plate.json"
                recipe = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "metalcore:press")
                self.assertEqual(len(recipe["ingredients"]), expected[ident])
                source_ingot = f"minecraft:{ident}_ingot" if ident in {"iron", "copper", "gold"} else f"metalcore:{ident}_ingot"
                self.assertTrue(all(x == {"item": source_ingot} for x in recipe["ingredients"]))
                self.assertEqual(recipe["result"], {"item": f"metalcore:{ident}_plate", "count": 1})

    def test_all_250_alloy_press_recipes_and_alloy_plate_recipes(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            first = {a["id"]: a for a in self.catalogue["alloys"] if a["tier"] == 1}
            for alloy in self.catalogue["alloys"]:
                ident = alloy["id"]
                recipe = json.loads((output / "data/metalcore/recipes/press" / f"{ident}_alloy.json").read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "metalcore:press")
                self.assertEqual(recipe["result"], {"item": f"metalcore:{ident}_alloy", "count": 1})
                self.assertEqual(len(recipe["ingredients"]), 6)
                if alloy["tier"] == 1:
                    expected = [f"metalcore:{x['metal']}_plate" for x in alloy["composition"] for _ in range(3)]
                else:
                    expected = [f"metalcore:{x['alloy']}_alloy_plate" for x in alloy["composition"] for _ in range(3)]
                self.assertEqual(sorted(x["item"] for x in recipe["ingredients"]), sorted(expected))
                plate = json.loads((output / "data/metalcore/recipes/press" / f"{ident}_alloy_plate.json").read_text(encoding="utf-8"))
                self.assertEqual(plate["ingredients"], [{"item": f"metalcore:{ident}_alloy"}])
                self.assertEqual(plate["result"], {"item": f"metalcore:{ident}_alloy_plate", "count": 1})

    def test_all_resource_ids_are_unique(self):
        ids = [x["id"] for group in ("metals", "mineral_dusts", "crystals", "alloys") for x in self.catalogue[group]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_ore_has_a_valid_single_world_assignment(self):
        for group in ("metals", "mineral_dusts", "crystals"):
            for ore in self.catalogue[group]:
                self.assertIn(ore["world"], generate_catalog.WORLD)
                self.assertEqual(ore["biome_tag"], generate_catalog.WORLD[ore["world"]][0])
                self.assertEqual(ore["host_tag"], generate_catalog.WORLD[ore["world"]][1])

    def test_every_ore_uses_random_vein_sizes_one_through_eight(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            for group in ("metals", "mineral_dusts", "crystals"):
                for ore in self.catalogue[group]:
                    ident = ore["id"]
                    if group == "metals" and ident in generate_catalog.VANILLA_BASE_METALS:
                        continue
                    base = output / "data/metalcore/worldgen/configured_feature"
                    selector = json.loads((base / f"ore_{ident}.json").read_text(encoding="utf-8"))
                    self.assertEqual(selector["type"], "minecraft:random_selector", ident)
                    features = selector["config"]["features"]
                    self.assertEqual(len(features), 7, ident)
                    self.assertEqual([x["chance"] for x in features], [1/8, 1/7, 1/6, 1/5, 1/4, 1/3, 1/2], ident)
                    self.assertEqual(selector["config"]["default"], f"metalcore:ore_{ident}_size_8", ident)
                    placed_base = output / "data/metalcore/worldgen/placed_feature"
                    for size in range(1, 9):
                        variant = json.loads((base / f"ore_{ident}_size_{size}.json").read_text(encoding="utf-8"))
                        self.assertEqual(variant["type"], "minecraft:ore", ident)
                        self.assertEqual(variant["config"]["size"], size, ident)
                        self.assertEqual(variant["config"]["targets"][0]["state"]["Name"], f"metalcore:{ident}_ore", ident)
                        placed_variant = json.loads((placed_base / f"ore_{ident}_size_{size}.json").read_text(encoding="utf-8"))
                        self.assertEqual(placed_variant["feature"], f"metalcore:ore_{ident}_size_{size}", ident)
                        self.assertEqual(placed_variant["placement"], [], ident)
                    placed = json.loads((placed_base / f"ore_{ident}.json").read_text(encoding="utf-8"))
                    self.assertEqual(placed["placement"][0]["count"], ore["attempts"], ident)
                    self.assertEqual(placed["placement"][2]["chance"], ore["rarity"], ident)

    def test_every_metal_has_one_ingot_to_dust_recipe(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            for metal in self.catalogue["metals"]:
                ident = metal["id"]
                path = output / "data/metalcore/recipes" / f"{ident}_dust.json"
                self.assertTrue(path.is_file(), f"missing metal dust recipe: {ident}")
                recipe = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "minecraft:crafting_shapeless")
                source_ingot = f"minecraft:{ident}_ingot" if ident in {"iron", "copper", "gold"} else f"metalcore:{ident}_ingot"
                self.assertEqual(recipe["ingredients"], [{"item": source_ingot}])
                self.assertEqual(recipe["result"], {"item": f"metalcore:{ident}_dust", "count": 1})

    def test_every_base_metal_ore_smelt_directly_to_one_ingot(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            for metal in self.catalogue["metals"]:
                ident = metal["id"]
                recipe_path = output / "data/metalcore/recipes" / f"{ident}_ore_smelting.json"
                if ident in generate_catalog.VANILLA_BASE_METALS:
                    self.assertFalse(recipe_path.exists(), f"Arcon must not duplicate vanilla ore: {ident}")
                    continue
                self.assertTrue(recipe_path.is_file(), f"missing intact ore smelting recipe: {ident}")
                recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "minecraft:smelting", ident)
                self.assertEqual(recipe["ingredient"], {"item": f"metalcore:{ident}_ore"}, ident)
                expected_ingot = f"minecraft:{ident}_ingot" if ident in {"iron", "copper", "gold"} else f"metalcore:{ident}_ingot"
                self.assertEqual(recipe["result"], expected_ingot, ident)


    def test_every_natural_mineral_ore_smelt_guarantees_one_matching_dust(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            for mineral in self.catalogue["mineral_dusts"]:
                ident = mineral["id"]
                path = output / "data/metalcore/recipes" / f"{ident}_ore_smelting.json"
                self.assertTrue(path.is_file(), f"missing mineral ore smelting recipe: {ident}")
                recipe = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "minecraft:smelting", ident)
                self.assertEqual(recipe["ingredient"], {"item": f"metalcore:{ident}_ore"}, ident)
                self.assertEqual(recipe["result"], f"metalcore:{ident}_dust", ident)
                self.assertEqual(recipe["experience"], 0.7, ident)
                self.assertEqual(recipe["cookingtime"], 200, ident)

    def test_natural_mineral_ores_use_fixed_80_15_5_dust_distribution(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            expected = [(1, 80), (2, 15), (3, 5)]
            for mineral in self.catalogue["mineral_dusts"]:
                ident = mineral["id"]
                path = output / "data/metalcore/loot_tables/blocks" / f"{ident}_ore.json"
                self.assertTrue(path.is_file(), f"missing mineral ore loot table: {ident}")
                loot = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(loot["type"], "minecraft:block", ident)
                self.assertEqual(len(loot["pools"]), 1, ident)
                pool = loot["pools"][0]
                self.assertEqual(pool["rolls"], 1, ident)
                actual = []
                for entry in pool["entries"]:
                    self.assertEqual(entry["type"], "minecraft:item", ident)
                    self.assertEqual(entry["name"], f"metalcore:{ident}_dust", ident)
                    self.assertEqual(len(entry["functions"]), 1, ident)
                    function = entry["functions"][0]
                    self.assertEqual(function["function"], "minecraft:set_count", ident)
                    actual.append((function["count"], entry["weight"]))
                self.assertEqual(actual, expected, ident)
                self.assertNotIn("conditions", pool, ident)

    def test_every_crystal_ore_uses_fixed_80_15_5_crystal_distribution(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            expected = [(1, 80), (2, 15), (3, 5)]
            for crystal in self.catalogue["crystals"]:
                ident = crystal["id"]
                path = output / "data/metalcore/loot_tables/blocks" / f"{ident}_ore.json"
                self.assertTrue(path.is_file(), f"missing crystal ore loot table: {ident}")
                loot = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(loot["type"], "minecraft:block", ident)
                self.assertEqual(len(loot["pools"]), 1, ident)
                pool = loot["pools"][0]
                self.assertEqual(pool["rolls"], 1, ident)
                actual = []
                for entry in pool["entries"]:
                    self.assertEqual(entry["type"], "minecraft:item", ident)
                    self.assertEqual(entry["name"], f"metalcore:{ident}_crystal", ident)
                    self.assertEqual(len(entry["functions"]), 1, ident)
                    function = entry["functions"][0]
                    self.assertEqual(function["function"], "minecraft:set_count", ident)
                    actual.append((function["count"], entry["weight"]))
                self.assertEqual(actual, expected, ident)
                self.assertNotIn("conditions", pool, ident)

    def test_every_crystal_ore_smelt_guarantees_one_matching_crystal(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            for crystal in self.catalogue["crystals"]:
                ident = crystal["id"]
                path = output / "data/metalcore/recipes" / f"{ident}_ore_smelting.json"
                self.assertTrue(path.is_file(), f"missing crystal ore smelting recipe: {ident}")
                recipe = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "minecraft:smelting", ident)
                self.assertEqual(recipe["ingredient"], {"item": f"metalcore:{ident}_ore"}, ident)
                self.assertEqual(recipe["result"], f"metalcore:{ident}_crystal", ident)
                self.assertEqual(recipe["experience"], 0.7, ident)
                self.assertEqual(recipe["cookingtime"], 200, ident)



if __name__ == "__main__":
    unittest.main()
