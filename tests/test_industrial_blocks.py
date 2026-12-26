import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


class CoalGeneratorAndPipesContractTests(unittest.TestCase):
    def test_industrial_blocks_and_pipes_are_registered(self):
        blocks = (ROOT / "src/main/java/com/metalcore/ModBlocks.java").read_text(encoding="utf-8")
        for block_id in ("coal_generator", "energy_cable", "fluid_pipe", "gas_pipe", "item_pipe"):
            with self.subTest(block=block_id):
                self.assertIn('"' + block_id + '"', blocks)

    def test_generator_is_icon_of_industrial_creative_tab_and_pipes_are_separate(self):
        tabs = (ROOT / "src/main/java/com/metalcore/ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertIn('register("industrial_blocks"', tabs)
        self.assertIn('register("pipes"', tabs)
        industrial = tabs.split("INDUSTRIAL_BLOCKS", 1)[1].split("PIPES", 1)[0]
        self.assertIn('ModItems.get("coal_generator")', industrial)
        pipes = tabs.split("PIPES", 1)[1]
        for pipe_id in ("energy_cable", "fluid_pipe", "gas_pipe", "item_pipe"):
            self.assertIn('"' + pipe_id + '"', pipes)

    def test_generator_recipe_uses_the_correct_copper_obsidian_copper_bottom_row(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                recipe = json.loads((generate_catalog.OUT / "data/metalcore/recipes/coal_generator.json").read_text(encoding="utf-8"))
                self.assertEqual(recipe["pattern"], ["IOI", "OBO", "COC"])
                self.assertEqual(recipe["key"]["C"]["item"], "minecraft:copper_block")
                self.assertEqual(recipe["key"]["O"]["item"], "minecraft:obsidian")
                self.assertEqual(recipe["key"]["I"]["item"], "minecraft:iron_block")
                self.assertEqual(recipe["key"]["B"]["item"], "minecraft:blast_furnace")
                self.assertEqual(recipe["result"]["item"], "metalcore:coal_generator")
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_generator_gui_uses_vanilla_font_black_text_and_localized_labels(self):
        screen = (ROOT / "src/main/java/com/metalcore/CoalGeneratorScreen.java").read_text(encoding="utf-8")
        self.assertIn("drawString(font", screen)
        self.assertIn("0x000000", screen)
        self.assertIn("screen.metalcore.coal_generator.heat", screen)
        self.assertIn("screen.metalcore.coal_generator.output", screen)

        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                en = json.loads((generate_catalog.OUT / "assets/metalcore/lang/en_us.json").read_text(encoding="utf-8"))
                ru = json.loads((generate_catalog.OUT / "assets/metalcore/lang/ru_ru.json").read_text(encoding="utf-8"))
                self.assertEqual(en["screen.metalcore.coal_generator.heat"], "Heat: %s%%")
                self.assertEqual(ru["screen.metalcore.coal_generator.heat"], "Нагрев: %s%%")
                self.assertEqual(en["screen.metalcore.coal_generator.output"], "Output: %s FE/s")
                self.assertEqual(ru["screen.metalcore.coal_generator.output"], "Выработка: %s FE/с")
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_generator_runtime_contract_has_fuel_heat_rear_output_and_networked_cable(self):
        generator = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        cable = (ROOT / "src/main/java/com/metalcore/EnergyCableBlockEntity.java").read_text(encoding="utf-8")
        block = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlock.java").read_text(encoding="utf-8")
        for expected in (
            "Items.COAL", "Items.COAL_BLOCK",
            "HEAT_UP_TICKS = 20 * 40",
            "COOLDOWN_TICKS = 20 * 6",
            "OUTPUT_RAMP_UP_TICKS = 20 * 6",
            "OUTPUT_RAMP_DOWN_TICKS = 20 * 4",
            "COAL_BURN_TICKS = 20 * 80",
            "COAL_BLOCK_BURN_TICKS = 20 * 260",
            "OUTPUT_PER_TICK = 28",
            "getOpposite()", "ForgeCapabilities.ENERGY",
            "generator.heatCooldownRemainder += HEAT_UP_TICKS",
            "generator.outputRampUpRemainder += MAX_OUTPUT_POWER",
            "generator.outputRampDownStartPower = generator.outputPower",
            "generator.outputPower = generator.outputRampDownStartPower",
            "generator.hasRearEnergyCable() ? generatedThisTick : 0",
            'tag.putInt("GeneratorLogicVersion", OUTPUT_RAMP_DOWN_NBT_VERSION)',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, generator)

        self.assertLess(
            generator.index("else if (generator.heatTicks > 0)"),
            generator.index("else if (generator.outputPower > 0)"),
            "output rundown must begin only after heat has reached zero",
        )
        self.assertNotIn(
            "&& cableConnected",
            generator,
            "a missing cable must not pause generator heat or output progression",
        )
        self.assertIn("new ArrayDeque", cable)
        self.assertIn("isConnectedAtRear", cable)
        self.assertIn("NetworkHooks.openScreen", block)

    def test_original_generator_and_pipe_textures_are_copied_into_generated_resources(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                expected = {
                    "coal_generator_front.png", "coal_generator_front_on.png",
                    "coal_generator_back.png", "coal_generator_top.png",
                    "coal_generator_side.png", "energy_cable.png",
                    "fluid_pipe.png", "gas_pipe.png", "item_pipe.png",
                }
                texture_dir = generate_catalog.OUT / "assets/metalcore/textures/block"
                self.assertEqual({p.name for p in texture_dir.glob("*.png")} & expected, expected)
                for name in expected:
                    self.assertEqual((texture_dir / name).read_bytes(),
                                     (ROOT / "assets/reference/industrial" / name).read_bytes())
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java



    def test_energy_cable_has_thin_collision_and_directional_connection_state(self):
        cable = (ROOT / "src/main/java/com/metalcore/EnergyCableBlock.java").read_text(encoding="utf-8")
        for expected in (
            "BlockStateProperties.NORTH", "BlockStateProperties.EAST",
            "BlockStateProperties.SOUTH", "BlockStateProperties.WEST",
            "BlockStateProperties.UP", "BlockStateProperties.DOWN",
            "getCollisionShape", "updateShape", "getStateForPlacement",
            "Block.box(6, 0, 6, 10, 4, 10)",
            "Block.box(6, 0, 0, 10, 4, 8)",
            "ModBlocks.get(\"energy_cable\")",
            "ModBlocks.get(\"coal_generator\")",
            "CoalGeneratorBlock.FACING",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, cable)

    def test_energy_cable_resources_use_thin_multipart_model_and_core_item_icon(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                blockstates = generate_catalog.OUT / "assets/metalcore/blockstates/energy_cable.json"
                state = json.loads(blockstates.read_text(encoding="utf-8"))
                self.assertEqual(len(state["multipart"]), 7)
                self.assertEqual(state["multipart"][0]["apply"]["model"], "metalcore:block/energy_cable_core")
                conditions = {next(iter(entry["when"])): entry["apply"]["model"] for entry in state["multipart"][1:]}
                self.assertEqual(set(conditions), {"north", "east", "south", "west", "up", "down"})
                for direction in ("north", "east", "south", "west"):
                    model = json.loads((generate_catalog.OUT / f"assets/metalcore/models/block/energy_cable_{direction}.json").read_text(encoding="utf-8"))
                    element = model["elements"][0]
                    self.assertEqual(element["to"][1] - element["from"][1], 4)
                core = json.loads((generate_catalog.OUT / "assets/metalcore/models/block/energy_cable_core.json").read_text(encoding="utf-8"))
                self.assertEqual(core["elements"][0]["to"], [10, 4, 10])
                item = json.loads((generate_catalog.OUT / "assets/metalcore/models/item/energy_cable.json").read_text(encoding="utf-8"))
                self.assertEqual(item["parent"], "metalcore:block/energy_cable_inventory")
                inventory = json.loads((generate_catalog.OUT / "assets/metalcore/models/block/energy_cable_inventory.json").read_text(encoding="utf-8"))
                self.assertEqual(len(inventory["elements"]), 5)
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

if __name__ == "__main__":
    unittest.main()
