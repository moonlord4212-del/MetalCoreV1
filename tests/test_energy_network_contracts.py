from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"
ENERGY = JAVA / "energy"


class EnergyNetworkContractTests(unittest.TestCase):
    def test_network_interfaces_define_producer_and_consumer_contracts(self):
        producer = (ENERGY / "IEnergyNetworkProducer.java").read_text(encoding="utf-8")
        consumer = (ENERGY / "IEnergyNetworkConsumer.java").read_text(encoding="utf-8")
        for expected in (
            "boolean isConnectedAtRear(BlockPos cablePos)",
            "int getAvailableEnergy()",
            "int extractEnergy(int maxExtract, boolean simulate)",
            "int getMaxEnergyOutputPerTick()",
        ):
            with self.subTest(contract=expected):
                self.assertIn(expected, producer)
        for expected in (
            "boolean isConnectedAtRear(BlockPos cablePos)",
            "BlockPos getBlockPos()",
            "int getEnergyStored()",
            "int getEnergyCapacity()",
            "int getEnergyInputPerTick()",
        ):
            with self.subTest(contract=expected):
                self.assertIn(expected, consumer)

    def test_network_manager_depends_on_contracts_not_machine_implementations(self):
        manager = (ENERGY / "EnergyNetworkManager.java").read_text(encoding="utf-8")
        self.assertIn("IEnergyNetworkProducer", manager)
        self.assertIn("IEnergyNetworkConsumer", manager)
        self.assertNotIn("import com.metalcore.CoalGeneratorBlockEntity;", manager)
        self.assertNotIn("import com.metalcore.PressBlockEntity;", manager)
        self.assertNotIn("instanceof CoalGeneratorBlockEntity", manager)
        self.assertNotIn("instanceof PressBlockEntity", manager)
        self.assertNotIn("PressBlockEntity.ENERGY_", manager)
        self.assertNotIn("CoalGeneratorBlockEntity.OUTPUT_", manager)
        self.assertIn("extractEnergyForConsumer", manager)

    def test_generator_and_press_implement_their_network_contracts(self):
        generator = (JAVA / "CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        press = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("implements net.minecraft.world.MenuProvider, IEnergyNetworkProducer", generator)
        self.assertIn("implements net.minecraft.world.MenuProvider, IEnergyNetworkConsumer", press)
        self.assertIn("getMaxEnergyOutputPerTick()", generator)
        self.assertIn("getEnergyCapacity()", press)
        self.assertIn("getEnergyInputPerTick()", press)

    def test_press_uses_consumer_contract_to_request_energy(self):
        press = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput)", press)
        self.assertNotIn("instanceof EnergyCableBlockEntity", press)


if __name__ == "__main__":
    unittest.main()
