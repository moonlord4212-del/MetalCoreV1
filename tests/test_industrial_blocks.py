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

    def test_generator_gui_has_black_visual_hierarchy_and_compact_status_readouts(self):
        screen = (ROOT / "src/main/java/com/metalcore/CoalGeneratorScreen.java").read_text(encoding="utf-8")
        for expected in (
            "PANEL_BASE = 0xFF07080B",
            "PANEL_SURFACE = 0xFF10131A",
            "PANEL_ACCENT = 0xFF80619A",
            "drawFire(graphics",
            "drawLightning(graphics",
            'Component.literal("ТОПЛИВО")',
            'Component.literal("ТЕПЛО")',
            'Component.literal("ВЫХОД")',
            "menu.getHeatPercent()",
            "menu.getOutputPerTick()",
            "0xFFFFFFFF",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, screen)
        self.assertNotIn("drawProgressBar", screen)
        self.assertNotIn("progress bar", screen.lower())

    def test_generator_gui_is_custom_compact_panel_with_fuel_time_and_live_output(self):
        screen = (ROOT / "src/main/java/com/metalcore/CoalGeneratorScreen.java").read_text(encoding="utf-8")
        menu = (ROOT / "src/main/java/com/metalcore/CoalGeneratorMenu.java").read_text(encoding="utf-8")
        generator = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        self.assertNotIn("minecraft:textures/gui/container/furnace.png", screen)
        self.assertIn("PANEL_WIDTH = 176", screen)
        self.assertIn("PANEL_HEIGHT = 78", screen)
        self.assertIn("drawFire(graphics", screen)
        self.assertIn("drawLightning(graphics", screen)
        self.assertIn('menu.getHeatPercent() + "%"', screen)
        self.assertIn("menu.getOutputPerTick() + \" FE/s\"", screen)
        self.assertIn("getOutputPerTick() { return data.get(4) * 20; }", menu)
        self.assertIn("case 4 -> outputPower / POWER_SCALE;", generator)
        self.assertIn("return 5;", generator)
        self.assertIn("new SlotItemHandler(generator.getFuelHandler(), 0, 31, 30)", menu)
        self.assertIn("102 + row * 18", menu)
        self.assertIn("8 + column * 18, 160", menu)

    def test_generator_runtime_contract_has_fuel_heat_rear_output_and_networked_cable(self):
        generator = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        network = (ROOT / "src/main/java/com/metalcore/energy/EnergyNetworkManager.java").read_text(encoding="utf-8")
        block = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlock.java").read_text(encoding="utf-8")
        for expected in (
            "Items.COAL", "Items.COAL_BLOCK",
            "HEAT_UP_TICKS = 20 * 10",
            "REFUEL_GRACE_TICKS = 20 * 20",
            "HEAT_COOLDOWN_TICKS = 20 * 10",
            "OUTPUT_RAMP_UP_TICKS = 20 * 6",
            "OUTPUT_RAMP_DOWN_TICKS = 20 * 4",
            "COAL_BURN_TICKS = 20 * 20",
            "COAL_BLOCK_BURN_TICKS = 20 * 50",
            "OUTPUT_PER_TICK = 28",
            "getOpposite()", "ForgeCapabilities.ENERGY",
            "refuelGraceTicksRemaining = REFUEL_GRACE_TICKS",
            "generator.advanceShutdown()",
            "outputPower = shutdownStartPower",
            "generator.hasRearEnergyCable() ? generatedThisTick : 0",
            'tag.putInt("GeneratorLogicVersion", GENERATOR_LOGIC_VERSION)',
            'tag.putBoolean("RefuelGraceActive", refuelGraceActive)',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, generator)

        self.assertNotIn(
            "&& cableConnected",
            generator,
            "a missing cable must not pause generator heat or output progression",
        )
        self.assertIn("new ArrayDeque", network)
        self.assertIn("isConnectedAtRear", network)
        self.assertIn("NetworkHooks.openScreen", block)

    def test_generator_burns_coal_for_20_seconds_and_coal_blocks_for_50_seconds(self):
        generator = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("COAL_BURN_TICKS = 20 * 20", generator)
        self.assertIn("COAL_BLOCK_BURN_TICKS = 20 * 50", generator)
        self.assertIn("burnTicksRemaining--;", generator)
        self.assertIn("if (burnTicksRemaining == 0 && !hasFuelInSlot())", generator)

    def test_generator_holds_for_20_second_refuel_grace_then_shuts_down(self):
        generator = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("REFUEL_GRACE_TICKS = 20 * 20", generator)
        self.assertIn("refuelGraceActive = true;", generator)
        self.assertIn("refuelGraceTicksRemaining = REFUEL_GRACE_TICKS;", generator)
        self.assertIn("if (generator.refuelGraceTicksRemaining > 0)", generator)
        self.assertIn("if (generator.startFuel())", generator)
        self.assertIn("generator.advanceShutdown();", generator)

    def test_generator_heat_and_output_rundown_are_parallel_and_finish_at_10_and_4_seconds(self):
        generator = (ROOT / "src/main/java/com/metalcore/CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("HEAT_COOLDOWN_TICKS = 20 * 10", generator)
        self.assertIn("OUTPUT_RAMP_DOWN_TICKS = 20 * 4", generator)
        self.assertIn("shutdownTicksElapsed = Math.min(HEAT_COOLDOWN_TICKS, shutdownTicksElapsed + 1);", generator)
        self.assertIn("heatTicks = shutdownStartHeat", generator)
        self.assertIn("int outputElapsed = Math.min(OUTPUT_RAMP_DOWN_TICKS, shutdownTicksElapsed);", generator)
        self.assertIn("outputPower = shutdownStartPower", generator)
        self.assertIn("(OUTPUT_RAMP_DOWN_TICKS - outputElapsed)", generator)
        self.assertIn("if (shutdownTicksElapsed >= HEAT_COOLDOWN_TICKS)", generator)
        self.assertIn("heatTicks = 0;", generator)
        self.assertIn("outputPower = 0;", generator)

        shutdown = generator[generator.index("private void advanceShutdown()"):generator.index("private void resetShutdown()")]
        self.assertLess(
            shutdown.index("heatTicks = shutdownStartHeat"),
            shutdown.index("outputPower = shutdownStartPower"),
            "heat and power must be advanced in the same shutdown tick",
        )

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



    def test_machine_blocks_use_typed_registry_handles(self):
        blocks = (ROOT / "src/main/java/com/metalcore/ModBlocks.java").read_text(encoding="utf-8")
        entities = (ROOT / "src/main/java/com/metalcore/ModBlockEntities.java").read_text(encoding="utf-8")
        for expected in (
            "COAL_GENERATOR = registerCustom(\"coal_generator\"",
            "PRESS = registerCustom(\"press\"",
            "ENERGY_CABLE = registerCustom(\"energy_cable\"",
            "ModBlocks.COAL_GENERATOR.get()",
            "ModBlocks.PRESS.get()",
            "ModBlocks.ENERGY_CABLE.get()",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, blocks + entities)

    def test_energy_cable_has_archive_geometry_and_directional_connection_state(self):
        cable = (ROOT / "src/main/java/com/metalcore/EnergyCableBlock.java").read_text(encoding="utf-8")
        for expected in (
            "BlockStateProperties.NORTH", "BlockStateProperties.EAST",
            "BlockStateProperties.SOUTH", "BlockStateProperties.WEST",
            "BlockStateProperties.UP", "BlockStateProperties.DOWN",
            "getCollisionShape", "updateShape", "getStateForPlacement",
            "Block.box(6, 6, 6, 10, 10, 10)",
            "Block.box(6, 6, 0, 10, 10, 6)",
            "ModBlocks.ENERGY_CABLE.get()",
            "ModBlocks.COAL_GENERATOR.get()",
            "CoalGeneratorBlock.FACING", "noOcclusion()",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, cable)

    def test_transport_pipes_use_directional_states_thin_shapes_and_matching_machine_capabilities(self):
        pipe = (ROOT / "src/main/java/com/metalcore/TransportPipeBlock.java").read_text(encoding="utf-8")
        blocks = (ROOT / "src/main/java/com/metalcore/ModBlocks.java").read_text(encoding="utf-8")
        for expected in (
            "BlockStateProperties.NORTH", "BlockStateProperties.SOUTH",
            "BlockStateProperties.EAST", "BlockStateProperties.WEST",
            "BlockStateProperties.UP", "BlockStateProperties.DOWN",
            "getStateForPlacement", "updateShape", "getShape", "getCollisionShape",
            "Block.box(5.2, 5.2, 5.2, 10.8, 10.8, 10.8)",
            "ForgeCapabilities.FLUID_HANDLER", "ForgeCapabilities.ITEM_HANDLER",
            "GasPipeConnectable", "noOcclusion()",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, pipe)
        for ident in ("fluid_pipe", "gas_pipe", "item_pipe"):
            self.assertIn('registerCustom("' + ident + '", () -> new TransportPipeBlock("' + ident + '"))', blocks)

    def test_transport_pipe_shapes_are_reduced_but_energy_cable_geometry_is_unchanged(self):
        pipe = (ROOT / "src/main/java/com/metalcore/TransportPipeBlock.java").read_text(encoding="utf-8")
        cable = (ROOT / "src/main/java/com/metalcore/EnergyCableBlock.java").read_text(encoding="utf-8")
        expected_pipe_shapes = (
            "Block.box(5.2, 5.2, 5.2, 10.8, 10.8, 10.8)",
            "Block.box(5.2, 5.2, 0, 10.8, 10.8, 5.2)",
            "Block.box(10.8, 5.2, 5.2, 16, 10.8, 10.8)",
            "Block.box(5.2, 5.2, 10.8, 10.8, 10.8, 16)",
            "Block.box(0, 5.2, 5.2, 5.2, 10.8, 10.8)",
            "Block.box(5.2, 10.8, 5.2, 10.8, 16, 10.8)",
            "Block.box(5.2, 0, 5.2, 10.8, 5.2, 10.8)",
        )
        for shape in expected_pipe_shapes:
            with self.subTest(shape=shape):
                self.assertIn(shape, pipe)
        self.assertIn("Block.box(6, 6, 6, 10, 10, 10)", cable)
        self.assertIn("Block.box(6, 6, 0, 10, 10, 6)", cable)

    def test_non_energy_pipes_never_connect_to_generator_press_or_crusher(self):
        pipe = (ROOT / "src/main/java/com/metalcore/TransportPipeBlock.java").read_text(encoding="utf-8")
        guard = 'neighbor.is(ModBlocks.COAL_GENERATOR.get())'
        press_guard = 'neighbor.is(ModBlocks.PRESS.get())'
        crusher_guard = 'neighbor.is(ModBlocks.CRUSHER.get())'
        self.assertIn(guard, pipe)
        self.assertIn(press_guard, pipe)
        self.assertIn(crusher_guard, pipe)
        self.assertIn("return false;", pipe[pipe.index(guard):pipe.index("BlockEntity machine", pipe.index(guard))])

    def test_energy_cable_connects_to_the_crusher_only_on_its_rear_face(self):
        cable = (ROOT / "src/main/java/com/metalcore/EnergyCableBlock.java").read_text(encoding="utf-8")
        crusher = (ROOT / "src/main/java/com/metalcore/CrusherBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("neighbor.is(ModBlocks.CRUSHER.get())", cable)
        self.assertIn("neighbor.getValue(CrusherBlock.FACING) == direction", cable)
        self.assertIn("worldPosition.relative(rear).equals(cablePos)", crusher)

    def test_all_four_industrial_networks_generate_archive_style_models_and_blockstates(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                for ident, width in (
                    ("energy_cable", 4), ("fluid_pipe", 5.6),
                    ("gas_pipe", 5.6), ("item_pipe", 5.6),
                ):
                    with self.subTest(network=ident):
                        assets = generate_catalog.OUT / "assets/metalcore"
                        state = json.loads((assets / f"blockstates/{ident}.json").read_text(encoding="utf-8"))
                        self.assertEqual(len(state["multipart"]), 7)
                        self.assertEqual(state["multipart"][0]["apply"]["model"], f"metalcore:block/{ident}_core")
                        conditions = {next(iter(part["when"])) for part in state["multipart"][1:]}
                        self.assertEqual(conditions, {"north", "south", "east", "west", "up", "down"})
                        core = json.loads((assets / f"models/block/{ident}_core.json").read_text(encoding="utf-8"))
                        self.assertEqual(core["elements"][0]["from"], [8-width/2, 8-width/2, 8-width/2])
                        self.assertEqual(core["elements"][0]["to"], [8+width/2, 8+width/2, 8+width/2])
                        if ident == "energy_cable":
                            self.assertEqual(core["elements"][0]["from"], [6, 6, 6])
                            self.assertEqual(core["elements"][0]["to"], [10, 10, 10])
                            self.assertTrue(all(type(value) is int for value in core["elements"][0]["from"] + core["elements"][0]["to"]))
                        arm = json.loads((assets / f"models/block/{ident}_arm.json").read_text(encoding="utf-8"))
                        self.assertEqual(len(arm["elements"]), 2)
                        self.assertEqual(arm["elements"][1]["from"][2], 0)
                        item = json.loads((assets / f"models/item/{ident}.json").read_text(encoding="utf-8"))
                        self.assertEqual(item["elements"][0]["from"], [8-width/2, 8-width/2, 0])
                        self.assertEqual(item["elements"][0]["to"], [8+width/2, 8+width/2, 16])
                        for model_path in (f"blockstates/{ident}.json", f"models/block/{ident}_core.json",
                                           f"models/block/{ident}_arm.json", f"models/item/{ident}.json"):
                            raw = (assets / model_path).read_text(encoding="utf-8")
                            self.assertNotIn("arcon:", raw)
                        source_joint = ROOT / "assets/reference/industrial" / f"{ident}_joint.png"
                        generated_joint = assets / f"textures/block/{ident}_joint.png"
                        self.assertEqual(generated_joint.read_bytes(), source_joint.read_bytes())
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

if __name__ == "__main__":
    unittest.main()
