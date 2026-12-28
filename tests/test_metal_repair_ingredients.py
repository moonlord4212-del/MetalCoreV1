import re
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
    """Source-contract checks for all metal repair materials; Forge runtime QA is separate."""

    def test_vanilla_base_metal_set_is_exact_and_shared_with_registration(self):
        source = read_java("ModItems.java")
        self.assertRegex(
            source,
            r'VANILLA_BASE_METALS\s*=\s*Set\.of\("iron",\s*"copper",\s*"gold"\)',
        )
        self.assertIn("boolean vanillaBase = VANILLA_BASE_METALS.contains(m);", source)
        self.assertIn("if (!vanillaBase)", source)
        self.assertIn('register(m+"_ingot")', source)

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

        metal_ids = {row[0] for row in generate_catalog.rows(generate_catalog.METAL_ROWS)}
        self.assertEqual(len(metal_ids), 99)
        self.assertEqual(metal_ids & {"iron", "copper", "gold"}, {"iron", "copper", "gold"})
        self.assertEqual(len(metal_ids - {"iron", "copper", "gold"}), 96)

    def test_armor_and_tools_share_the_single_repair_material_resolver(self):
        source = read_java("MetalEquipment.java")
        self.assertEqual(source.count("ModItems.repairIngredient(metal)"), 2)
        self.assertNotIn('ModItems.get(metal + "_ingot")', source)


if __name__ == "__main__":
    unittest.main()
