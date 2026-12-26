import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYOUT_PATH = ROOT / "src/main/resources/data/metalcore/weapon_attachments/ak47.json"

EXPECTED_MOUNT_IDS = {
    "optic_top",
    "side_left",
    "side_right",
    "magazine_well",
    "stock_socket",
    "barrel_socket",
    "muzzle",
    "underbarrel_rail",
}


class AK47AttachmentLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))

    def test_layout_targets_the_existing_ak47_weapon_identity(self):
        self.assertEqual(self.layout["weapon"], "metalcore:ak47")

    def test_layout_uses_blockbench_model_pixel_coordinates(self):
        self.assertEqual(self.layout["coordinate_space"], "blockbench_pixels")
        self.assertEqual(self.layout["origin"], [8, 8, 8])

    def test_all_eight_approved_mount_points_exist_once(self):
        points = self.layout["mount_points"]
        ids = [point["id"] for point in points]
        self.assertEqual(set(ids), EXPECTED_MOUNT_IDS)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(points), 8)

    def test_each_mount_point_has_a_valid_transform(self):
        for point in self.layout["mount_points"]:
            with self.subTest(mount=point["id"]):
                self.assertEqual(len(point["position"]), 3)
                self.assertEqual(len(point["rotation"]), 3)
                self.assertTrue(all(math.isfinite(value) for value in point["position"]))
                self.assertTrue(all(math.isfinite(value) for value in point["rotation"]))
                self.assertTrue(point["accepts"])

    def test_laser_and_flashlight_can_be_installed_together_but_not_duplicated(self):
        points = {point["id"]: point for point in self.layout["mount_points"]}
        self.assertEqual(set(points["side_left"]["accepts"]), {"laser", "flashlight"})
        self.assertEqual(set(points["side_right"]["accepts"]), {"laser", "flashlight"})
        limits = self.layout["family_limits"]
        self.assertEqual(limits["laser"], 1)
        self.assertEqual(limits["flashlight"], 1)

    def test_primary_components_have_dedicated_mount_points(self):
        points = {point["id"]: point for point in self.layout["mount_points"]}
        expected = {
            "optic_top": "optic",
            "magazine_well": "magazine",
            "stock_socket": "stock",
            "barrel_socket": "barrel",
            "muzzle": "muzzle_device",
            "underbarrel_rail": "foregrip",
        }
        for mount_id, family in expected.items():
            with self.subTest(mount=mount_id):
                self.assertIn(family, points[mount_id]["accepts"])
                self.assertEqual(self.layout["family_limits"][family], 1)

    def test_ak47_does_not_claim_a_bayonet_mount_without_model_approval(self):
        points = {point["id"]: point for point in self.layout["mount_points"]}
        self.assertNotIn("bayonet", {
            family
            for point in points.values()
            for family in point["accepts"]
        })


if __name__ == "__main__":
    unittest.main()
