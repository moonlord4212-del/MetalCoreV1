import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"


def read_java(name):
    return (JAVA / name).read_text(encoding="utf-8")


def method_body(source, start, end):
    return source[source.index(start):source.index(end, source.index(start))]


class MachineSaveCompatibilityContractTests(unittest.TestCase):
    """Source-contract guards; these do not replace loading a real old Minecraft world."""

    def test_registered_machine_block_entity_ids_remain_stable(self):
        registrations = read_java("ModBlockEntities.java")
        expected = {
            "coal_generator": "COAL_GENERATOR",
            "press": "PRESS",
            "energy_cable": "ENERGY_CABLE",
        }
        for registry_id, field in expected.items():
            with self.subTest(registry_id=registry_id):
                self.assertIn(f'BLOCK_ENTITIES.register("{registry_id}"', registrations)
                self.assertIn(f"ModBlocks.{field}.get()", registrations)

    def test_generator_persisted_fields_are_written_and_read(self):
        source = read_java("CoalGeneratorBlockEntity.java")
        save = method_body(source, "public void saveAdditional(CompoundTag tag)", "public void load(CompoundTag tag)")
        load = method_body(source, "public void load(CompoundTag tag)", "@Override\n    public <T> LazyOptional")
        fields = {
            "Fuel": ("tag.put(\"Fuel\"", "tag.getCompound(\"Fuel\")"),
            "BurnTicksRemaining": ("tag.putInt(\"BurnTicksRemaining\"", "tag.getInt(\"BurnTicksRemaining\")"),
            "TotalBurnTicks": ("tag.putInt(\"TotalBurnTicks\"", "tag.getInt(\"TotalBurnTicks\")"),
            "HeatTicks": ("tag.putInt(\"HeatTicks\"", "tag.getInt(\"HeatTicks\")"),
            "OutputPower": ("tag.putInt(\"OutputPower\"", "tag.getInt(\"OutputPower\")"),
            "OutputRampUpRemainder": ("tag.putInt(\"OutputRampUpRemainder\"", "tag.getInt(\"OutputRampUpRemainder\")"),
            "RefuelGraceActive": ("tag.putBoolean(\"RefuelGraceActive\"", "tag.getBoolean(\"RefuelGraceActive\")"),
            "RefuelGraceTicksRemaining": ("tag.putInt(\"RefuelGraceTicksRemaining\"", "tag.getInt(\"RefuelGraceTicksRemaining\")"),
            "ShutdownTicksElapsed": ("tag.putInt(\"ShutdownTicksElapsed\"", "tag.getInt(\"ShutdownTicksElapsed\")"),
            "ShutdownStartHeat": ("tag.putInt(\"ShutdownStartHeat\"", "tag.getInt(\"ShutdownStartHeat\")"),
            "ShutdownStartPower": ("tag.putInt(\"ShutdownStartPower\"", "tag.getInt(\"ShutdownStartPower\")"),
        }
        for field, (write, read) in fields.items():
            with self.subTest(field=field):
                self.assertIn(write, save)
                self.assertIn(read, load)
        self.assertNotIn('"AvailableEnergy"', save, "per-tick output must not be duplicated across a world reload")
        self.assertIn("availableEnergy = 0;", load)

    def test_generator_logic_version_and_legacy_migration_remain_explicit(self):
        source = read_java("CoalGeneratorBlockEntity.java")
        self.assertIn("GENERATOR_LOGIC_VERSION = 3", source)
        load = method_body(source, "public void load(CompoundTag tag)", "@Override\n    public <T> LazyOptional")
        for marker in (
            'tag.getInt("GeneratorLogicVersion")',
            "logicVersion < GENERATOR_LOGIC_VERSION",
            "LEGACY_HEAT_UP_TICKS_V1",
            "LEGACY_HEAT_UP_TICKS_V2",
            "LEGACY_COAL_BURN_TICKS",
            "LEGACY_COAL_BLOCK_BURN_TICKS",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, load if "tag.getInt" in marker or "logicVersion" in marker else source)

    def test_press_persisted_fields_are_versioned_and_written_and_read(self):
        source = read_java("PressBlockEntity.java")
        self.assertIn("PRESS_LOGIC_VERSION = 1", source)
        save = method_body(source, "protected void saveAdditional(CompoundTag tag)", "public void load(CompoundTag tag)")
        load = source[source.index("public void load(CompoundTag tag)"):]
        self.assertIn('tag.putInt("PressLogicVersion", PRESS_LOGIC_VERSION)', save)
        self.assertIn('tag.getInt("PressLogicVersion")', load)
        self.assertIn('tag.contains("PressLogicVersion")', load)
        fields = {
            "Inventory": ('tag.put("Inventory"', 'tag.getCompound("Inventory")'),
            "EnergyStored": ('tag.putInt("EnergyStored"', 'tag.getInt("EnergyStored")'),
            "Progress": ('tag.putInt("Progress"', 'tag.getInt("Progress")'),
            "ActiveRecipe": ('tag.putString("ActiveRecipe"', 'tag.getString("ActiveRecipe")'),
        }
        for field, (write, read) in fields.items():
            with self.subTest(field=field):
                self.assertIn(write, save)
                self.assertIn(read, load)

    def test_press_unversioned_saves_are_treated_as_legacy_version_zero(self):
        source = read_java("PressBlockEntity.java")
        load = source[source.index("public void load(CompoundTag tag)"):]
        self.assertRegex(
            load,
            r'tag\.contains\("PressLogicVersion"\)\s*\?\s*tag\.getInt\("PressLogicVersion"\)\s*:\s*0',
        )
        self.assertIn("legacy unversioned", load.lower())

    def test_press_rejects_unknown_save_versions_instead_of_silently_reinterpreting_them(self):
        source = read_java("PressBlockEntity.java")
        load = source[source.index("public void load(CompoundTag tag)"):]
        self.assertIn("logicVersion < 0 || logicVersion > PRESS_LOGIC_VERSION", load)
        self.assertIn("Unsupported press save logic version", load)

    def test_energy_cable_block_entity_has_no_machine_state_to_migrate(self):
        source = read_java("EnergyCableBlockEntity.java")
        self.assertNotIn("saveAdditional(CompoundTag", source)
        self.assertNotIn("load(CompoundTag", source)
        self.assertNotIn("CompoundTag", source)

    def test_persistence_contract_document_records_versions_and_limitations(self):
        document = (ROOT / "docs/architecture/arcon-machine-persistence-contract.md").read_text(encoding="utf-8")
        for expected in (
            "coal_generator",
            "GeneratorLogicVersion",
            "PressLogicVersion",
            "legacy unversioned",
            "energy_cable",
            "real old-world fixture",
            "not a real NBT round-trip test",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, document)


if __name__ == "__main__":
    unittest.main()
