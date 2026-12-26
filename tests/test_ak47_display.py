import base64
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "src/main/resources/assets/metalcore/models/item/ak47.json"
SOURCE_PATH = ROOT / "assets/reference/ak47/ak47.bbmodel"
TEXTURE_PATH = ROOT / "src/main/resources/assets/metalcore/textures/item/ak47.png"


class AK47DisplayTransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
        cls.source = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))

    def test_third_person_rifle_is_vertical_muzzle_down_stock_up(self):
        display = self.model["display"]["thirdperson_righthand"]
        self.assertEqual(display["rotation"], [0, 0, 90])
        self.assertEqual(display["scale"], [0.6, 0.6, 0.6])

    def test_first_person_rifle_is_presented_across_the_screen(self):
        display = self.model["display"]["firstperson_righthand"]
        self.assertEqual(display["rotation"], [0, 0, 0])
        self.assertEqual(display["scale"], [0.4, 0.4, 0.4])

    def test_both_hand_transforms_place_the_pistol_grip_at_the_hand_origin(self):
        grip = next(element for element in self.source["elements"] if element["name"] == "grip")
        center = [
            (grip["from"][axis] + grip["to"][axis]) / 2
            for axis in range(3)
        ]
        origin = grip["origin"]
        source_rotation = grip["rotation"]
        angle = math.radians(source_rotation[2])
        dx, dy = center[0] - origin[0], center[1] - origin[1]
        rotated_center = [
            origin[0] + dx * math.cos(angle) - dy * math.sin(angle),
            origin[1] + dx * math.sin(angle) + dy * math.cos(angle),
            center[2],
        ]

        for transform_name in ("thirdperson_righthand", "firstperson_righthand"):
            with self.subTest(transform=transform_name):
                display = self.model["display"][transform_name]
                rotation = display["rotation"]
                scale = display["scale"]
                translation = display["translation"]

                relative = [rotated_center[i] - 8 for i in range(3)]
                angle_z = math.radians(rotation[2])
                rotated = [
                    relative[0] * math.cos(angle_z) - relative[1] * math.sin(angle_z),
                    relative[0] * math.sin(angle_z) + relative[1] * math.cos(angle_z),
                    relative[2],
                ]
                transformed = [
                    rotated[i] * scale[i] + translation[i]
                    for i in range(3)
                ]
                for coordinate in transformed:
                    self.assertAlmostEqual(coordinate, 0.0, delta=0.03)

    def test_model_geometry_and_texture_bytes_match_the_approved_blockbench_source(self):
        source_elements = self.source["elements"]
        model_elements = self.model["elements"]
        self.assertEqual(len(source_elements), 31)
        self.assertEqual(len(model_elements), 31)

        for source_element, model_element in zip(source_elements, model_elements):
            with self.subTest(element=source_element["name"]):
                self.assertEqual(model_element["name"], source_element["name"])
                self.assertEqual(model_element["from"], source_element["from"])
                self.assertEqual(model_element["to"], source_element["to"])

        source_grip = next(e for e in source_elements if e["name"] == "grip")
        model_grip = next(e for e in model_elements if e["name"] == "grip")
        self.assertEqual(model_grip["rotation"], {
            "angle": 22.5,
            "axis": "z",
            "origin": source_grip["origin"],
        })

        embedded_texture = self.source["textures"][0]["source"].split(",", 1)[1]
        packaged_texture = base64.b64encode(TEXTURE_PATH.read_bytes()).decode("ascii")
        self.assertEqual(packaged_texture, embedded_texture)

    def test_blockbench_source_and_minecraft_export_share_the_same_display_transforms(self):
        self.assertEqual(self.model["display"], self.source["display"])


if __name__ == "__main__":
    unittest.main()
