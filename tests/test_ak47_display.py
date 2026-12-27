import base64
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "src/main/resources/assets/metalcore/models/item/ak47.json"
SOURCE_PATH = ROOT / "assets/reference/ak47/ak47.bbmodel"
TEXTURE_PATH = ROOT / "src/main/resources/assets/metalcore/textures/item/ak47.png"


def rotate_xyz(vector, degrees):
    x, y, z = (math.radians(value) for value in degrees)
    vx, vy, vz = vector
    # Match the XYZ Euler transform used by Minecraft item display transforms.
    vy, vz = vy * math.cos(x) - vz * math.sin(x), vy * math.sin(x) + vz * math.cos(x)
    vx, vz = vx * math.cos(y) + vz * math.sin(y), -vx * math.sin(y) + vz * math.cos(y)
    vx, vy = vx * math.cos(z) - vy * math.sin(z), vx * math.sin(z) + vy * math.cos(z)
    return [vx, vy, vz]


class AK47DisplayTransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
        cls.source = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))

    def test_first_person_aims_forward_at_a_three_quarter_angle_and_shows_more_rifle(self):
        display = self.model["display"]["firstperson_righthand"]
        self.assertEqual(display["rotation"], [0, -55, 0])
        self.assertEqual(display["scale"], [0.6, 0.6, 0.6])
        muzzle_direction = rotate_xyz([-1, 0, 0], display["rotation"])
        self.assertLess(muzzle_direction[0], -0.5)
        self.assertLess(muzzle_direction[2], -0.8)
        self.assertAlmostEqual(muzzle_direction[1], 0, delta=1e-6)

    def test_third_person_model_is_turned_off_its_flat_side_and_muzzle_points_down(self):
        display = self.model["display"]["thirdperson_righthand"]
        self.assertEqual(display["rotation"], [90, 0, 90])
        muzzle_direction = rotate_xyz([-1, 0, 0], display["rotation"])
        model_depth_direction = rotate_xyz([0, 0, 1], display["rotation"])
        self.assertAlmostEqual(muzzle_direction[0], 0, delta=1e-6)
        self.assertLess(muzzle_direction[1], -0.999)
        self.assertGreater(abs(model_depth_direction[0]), 0.999)

    def test_both_hand_transforms_place_the_pistol_grip_at_the_hand_origin(self):
        grip = next(element for element in self.source["elements"] if element["name"] == "grip")
        center = [(grip["from"][i] + grip["to"][i]) / 2 for i in range(3)]
        origin = grip["origin"]
        angle = math.radians(grip["rotation"][2])
        dx, dy = center[0] - origin[0], center[1] - origin[1]
        rotated_center = [
            origin[0] + dx * math.cos(angle) - dy * math.sin(angle),
            origin[1] + dx * math.sin(angle) + dy * math.cos(angle),
            center[2],
        ]
        relative = [rotated_center[i] - 8 for i in range(3)]

        for name in ("thirdperson_righthand", "firstperson_righthand"):
            with self.subTest(transform=name):
                display = self.model["display"][name]
                rotated = rotate_xyz(relative, display["rotation"])
                transformed = [
                    rotated[i] * display["scale"][i] + display["translation"][i]
                    for i in range(3)
                ]
                for coordinate in transformed:
                    self.assertAlmostEqual(coordinate, 0.0, delta=0.03)

    def test_geometry_and_texture_bytes_are_unchanged(self):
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
            "angle": 22.5, "axis": "z", "origin": source_grip["origin"]
        })
        embedded_texture = self.source["textures"][0]["source"].split(",", 1)[1]
        packaged_texture = base64.b64encode(TEXTURE_PATH.read_bytes()).decode("ascii")
        self.assertEqual(packaged_texture, embedded_texture)

    def test_reference_readme_documents_the_current_held_display_transforms(self):
        readme = (ROOT / "assets/reference/ak47/README.md").read_text(encoding="utf-8")
        self.assertIn("First-person right hand: rotation `[0, -55, 0]`", readme)
        self.assertIn("translation `[-3.2281473405437806, 1.874953754865575, -4.610272189867457]`", readme)
        self.assertIn("Third-person right hand: rotation `[90, 0, 90]`", readme)
        self.assertIn("translation `[0, -5.628103136663823, 1.874953754865575]`", readme)

    def test_blockbench_and_minecraft_display_transforms_are_identical(self):
        self.assertEqual(self.model["display"], self.source["display"])


if __name__ == "__main__":
    unittest.main()
