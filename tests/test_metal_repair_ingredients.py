import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


def read_java(name):
    return (JAVA / name).read_text(encoding="utf-8")


class MetalRepairIngredientContractTests(unittest.TestCase):
    """Source-contract checks for repair materials and vanilla duplicate exclusions."""

    def test_vanilla_base_flags_drive_item_and_block_registration(self):
        metals = generate_catalog.load_metal_catalogue()
        vanilla = {metal["id"] for metal in metals if metal["vanilla_base"]}
        self.assertEqual(vanilla, {"iron", "copper", "gold"})
        for metal in metals:
            if metal["vanilla_base"]:
                self.assertTrue(metal["dust"])
                self.assertFalse(metal["ore_enabled"])

        items = read_java("ModItems.java")
        blocks = read_java("ModBlocks.java")
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn("GeneratedCatalog.VANILLA_BASE_METALS.contains(m)", items)
        self.assertIn("GeneratedCatalog.VANILLA_BASE_METALS.contains(metal)", blocks)
        self.assertIn('vanilla_base_metals=[x["id"] for x in data["metals"] if x["vanilla_base"]]', generator)
        self.assertNotIn('Set.of("iron", "copper", "gold")', items + blocks)

    def test_vanilla_base_metals_resolve_to_vanilla_ingots(self):
        source = read_java("ModItems.java")
        helper = source[source.index("static Ingredient repairIngredient("):]
        expected = {
            '"iron" -> Ingredient.of(Items.IRON_INGOT)',
            '"copper" -> Ingredient.of(Items.COPPER_INGOT)',
            '"gold" -> Ingredient.of(Items.GOLD_INGOT)',
        }
        for mapping in expected:
            with self.subTest(mapping=mapping):
                self.assertIn(mapping, helper)

    def test_other_metals_resolve_to_their_registered_arcon_ingots(self):
        source = read_java("ModItems.java")
        helper = source[source.index("static Ingredient repairIngredient("):]
        self.assertIn('default -> Ingredient.of(get(metal + "_ingot").get())', helper)
        metals = generate_catalog.load_metal_catalogue()
        vanilla = {metal["id"] for metal in metals if metal["vanilla_base"]}
        self.assertTrue({metal["id"] for metal in metals} - vanilla)

    def test_armor_and_tools_share_the_single_repair_material_resolver(self):
        source = read_java("MetalEquipment.java")
        self.assertEqual(source.count("ModItems.repairIngredient(metal)"), 2)
        self.assertNotIn('ModItems.get(metal + "_ingot")', source)


if __name__ == "__main__":
    unittest.main()
