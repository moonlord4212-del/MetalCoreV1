import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import catalogue_sources
import generate_catalog


class ArconCatalogueSourceModuleTests(unittest.TestCase):
    def test_source_module_default_paths_resolve_from_the_repository(self):
        self.assertEqual(
            catalogue_sources.load_mineral_catalogue(),
            generate_catalog.load_mineral_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_metal_equipment_catalogue(),
            generate_catalog.load_metal_equipment_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_enchantment_catalogue(),
            generate_catalog.load_enchantment_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_crystal_catalogue(
                world_definitions=generate_catalog.WORLD
            ),
            generate_catalog.load_crystal_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_metal_catalogue(
                world_definitions=generate_catalog.WORLD,
                alloy_property_tags=generate_catalog.ALLOY_PROPERTY_TAGS,
            ),
            generate_catalog.load_metal_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_alloy_compatibility_catalogue(
                alloy_property_tags=generate_catalog.ALLOY_PROPERTY_TAGS
            ),
            generate_catalog.load_alloy_compatibility_catalogue(),
        )

    def test_extracted_source_loaders_match_legacy_generator_entry_points(self):
        self.assertEqual(
            catalogue_sources.load_mineral_catalogue(generate_catalog.MINERAL_CATALOGUE_FILE),
            generate_catalog.load_mineral_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_crystal_catalogue(
                generate_catalog.CRYSTAL_CATALOGUE_FILE,
                world_definitions=generate_catalog.WORLD,
            ),
            generate_catalog.load_crystal_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_metal_equipment_catalogue(
                generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE
            ),
            generate_catalog.load_metal_equipment_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_metal_catalogue(
                generate_catalog.METAL_CATALOGUE_FILE,
                world_definitions=generate_catalog.WORLD,
                alloy_property_tags=generate_catalog.ALLOY_PROPERTY_TAGS,
            ),
            generate_catalog.load_metal_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_alloy_compatibility_catalogue(
                generate_catalog.ALLOY_COMPATIBILITY_FILE,
                alloy_property_tags=generate_catalog.ALLOY_PROPERTY_TAGS,
            ),
            generate_catalog.load_alloy_compatibility_catalogue(),
        )
        self.assertEqual(
            catalogue_sources.load_enchantment_catalogue(
                generate_catalog.ENCHANTMENT_CATALOGUE_FILE
            ),
            generate_catalog.load_enchantment_catalogue(),
        )

    def test_alloy_candidate_selection_matches_legacy_entry_point(self):
        materials = generate_catalog.load_metal_catalogue()
        rules = generate_catalog.load_alloy_compatibility_catalogue()
        self.assertEqual(
            catalogue_sources.find_compatible_alloy_candidates(materials, rules),
            generate_catalog.find_compatible_alloy_candidates(materials, rules),
        )

    def test_legacy_enchantment_categories_are_preserved(self):
        self.assertEqual(
            catalogue_sources.ENCHANTMENT_CATEGORIES,
            generate_catalog.ENCHANTMENT_CATEGORIES,
        )


if __name__ == "__main__":
    unittest.main()
