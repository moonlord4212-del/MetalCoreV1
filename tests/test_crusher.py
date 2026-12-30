import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


class CrusherSourceContractTests(unittest.TestCase):
    def test_crusher_block_and_block_entity_are_registered(self):
        blocks = (ROOT / "src/main/java/com/metalcore/ModBlocks.java").read_text(encoding="utf-8")
        entities = (ROOT / "src/main/java/com/metalcore/ModBlockEntities.java").read_text(encoding="utf-8")
        self.assertIn('registerCustom("crusher", CrusherBlock::new)', blocks)
        self.assertIn('BLOCK_ENTITIES.register("crusher"', entities)
        self.assertIn("ModBlocks.CRUSHER.get()", entities)

    def test_crusher_uses_the_approved_energy_and_processing_budget(self):
        source = (ROOT / "src/main/java/com/metalcore/CrusherBlockEntity.java").read_text(encoding="utf-8")
        for expected in (
            "ENERGY_CAPACITY = 2240",
            "ENERGY_PER_TICK = 7",
            "ENERGY_INPUT_PER_TICK = 7",
            "PROCESSING_TICKS = 320",
            "EnergyNetworkManager.extractEnergyForConsumer",
            "getOpposite()",
            "isConnectedAtRear",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, source)

    def test_crusher_pauses_when_power_or_either_output_is_unavailable(self):
        source = (ROOT / "src/main/java/com/metalcore/CrusherBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("!crusher.canAcceptOutput(DUST_SLOT, dustResult)", source)
        self.assertIn("!crusher.canAcceptOutput(PEBBLE_SLOT, pebbleResult)", source)
        self.assertIn("if (crusher.energyStored < ENERGY_PER_TICK)", source)
        self.assertIn("inventory.setStackInSlot(slot, result.copy())", source)
        self.assertNotIn("inventory.insertItem(slot, result.copy(), false)", source)
        energy_pause = source.split("if (crusher.energyStored < ENERGY_PER_TICK)", 1)[1].split("}", 1)[0]
        self.assertNotIn("progress = 0", energy_pause)
        output_pause = source.split("if (!crusher.canAcceptOutput(DUST_SLOT", 1)[1].split("}", 1)[0]
        self.assertNotIn("progress = 0", output_pause)

    def test_crusher_energy_cable_is_rear_only_and_transport_pipes_are_rejected(self):
        cable = (ROOT / "src/main/java/com/metalcore/EnergyCableBlock.java").read_text(encoding="utf-8")
        pipes = (ROOT / "src/main/java/com/metalcore/TransportPipeBlock.java").read_text(encoding="utf-8")
        entity = (ROOT / "src/main/java/com/metalcore/CrusherBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("neighbor.getValue(CrusherBlock.FACING) == direction", cable)
        self.assertIn("worldPosition.relative(rear).equals(cablePos)", entity)
        self.assertIn("neighbor.is(ModBlocks.CRUSHER.get())", pipes)

    def test_crusher_maps_vanilla_deepslate_nether_and_arcon_metal_ores_to_dust(self):
        source = (ROOT / "src/main/java/com/metalcore/CrusherBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn('path.startsWith("deepslate_")', source)
        self.assertIn('path.startsWith("nether_")', source)
        self.assertIn('GeneratedCatalog.METAL_DUSTS.contains(metalId)', source)
        self.assertIn('ModItems.get(metalId + "_dust")', source)

    def test_crusher_persists_inventory_energy_and_partial_progress(self):
        source = (ROOT / "src/main/java/com/metalcore/CrusherBlockEntity.java").read_text(encoding="utf-8")
        for expected in (
            'tag.put("Inventory", inventory.serializeNBT())',
            'tag.putInt("EnergyStored", energyStored)',
            'tag.putInt("Progress", progress)',
            'inventory.deserializeNBT(tag.getCompound("Inventory"))',
            'tag.getInt("EnergyStored")',
            'tag.getInt("Progress")',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, source)

    def test_crusher_gui_uses_the_approved_panel_slots_arrow_and_energy_fill(self):
        menu = (ROOT / "src/main/java/com/metalcore/CrusherMenu.java").read_text(encoding="utf-8")
        screen = (ROOT / "src/main/java/com/metalcore/CrusherScreen.java").read_text(encoding="utf-8")
        for expected in (
            "0, 30, 35",
            "1, 90, 35",
            "2, 109, 35",
        ):
            self.assertIn(expected, menu)
        for expected in (
            "PANEL_WIDTH = 176",
            "PANEL_HEIGHT = 86",
            'textures/gui/crusher_panel.png',
            'textures/gui/crusher_arrow_full.png',
            'textures/gui/crusher_energy_fill.png',
            "leftPos + 57, topPos + 36",
            "leftPos + 147, topPos + 16",
            "13, energyHeight, 13, 55",
            "0.75F",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, screen)

    def test_crusher_and_pebble_are_in_the_industrial_creative_tab_without_rubber(self):
        tabs = (ROOT / "src/main/java/com/metalcore/ModCreativeTabs.java").read_text(encoding="utf-8")
        items = (ROOT / "src/main/java/com/metalcore/ModItems.java").read_text(encoding="utf-8")
        self.assertIn('ModItems.get("crusher")', tabs)
        self.assertIn('ModItems.get("stone_pebble")', tabs)
        self.assertIn('register("stone_pebble")', items)
        self.assertNotIn('register("rubber")', items)
        self.assertNotIn('register("rubber_block")', items)

    def test_generator_copies_all_original_crusher_textures_without_modification(self):
        old_out, old_java, old_content_java = (
            generate_catalog.OUT, generate_catalog.JAVA, generate_catalog.CONTENT_JAVA
        )
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.CONTENT_JAVA = root / "java" / "GeneratedContentCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())

                source = ROOT / "assets/reference/crusher"
                block_output = generate_catalog.OUT / "assets/metalcore/textures/block"
                gui_output = generate_catalog.OUT / "assets/metalcore/textures/gui"
                item_output = generate_catalog.OUT / "assets/metalcore/textures/item"
                for name in (
                    "crusher_front.png", "crusher_front_on.png", "crusher_back.png",
                    "crusher_side.png", "crusher_top.png", "crusher_top_on.png",
                    "crusher_top_on.png.mcmeta",
                ):
                    self.assertEqual((block_output / name).read_bytes(), (source / name).read_bytes())
                for name in ("crusher_panel.png", "crusher_arrow_full.png", "crusher_energy_fill.png"):
                    self.assertEqual((gui_output / name).read_bytes(), (source / name).read_bytes())
                self.assertEqual((item_output / "stone_pebble.png").read_bytes(),
                                 (source / "stone_pebble.png").read_bytes())

                blockstate = json.loads((generate_catalog.OUT / "assets/metalcore/blockstates/crusher.json").read_text(encoding="utf-8"))
                self.assertEqual(len(blockstate["variants"]), 8)
                self.assertIn("facing=north,lit=false", blockstate["variants"])
                self.assertEqual(
                    blockstate["variants"]["facing=north,lit=true"]["model"],
                    "metalcore:block/crusher_on",
                )
        finally:
            generate_catalog.OUT, generate_catalog.JAVA, generate_catalog.CONTENT_JAVA = (
                old_out, old_java, old_content_java
            )


if __name__ == "__main__":
    unittest.main()
