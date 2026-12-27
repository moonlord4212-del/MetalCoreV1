package com.metalcore;

import com.metalcore.energy.EnergyNetworkManager;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.capabilities.Capability;
import net.minecraftforge.common.capabilities.ForgeCapabilities;
import net.minecraftforge.common.util.LazyOptional;
import net.minecraftforge.energy.IEnergyStorage;

public final class EnergyCableBlockEntity extends BlockEntity {
    private final LazyOptional<IEnergyStorage> energyCapability = LazyOptional.of(() -> new NetworkEnergyStorage());

    public EnergyCableBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.ENERGY_CABLE.get(), pos, state);
    }

    private final class NetworkEnergyStorage implements IEnergyStorage {
        @Override public int receiveEnergy(int maxReceive, boolean simulate) { return 0; }
        @Override public int extractEnergy(int maxExtract, boolean simulate) {
            return EnergyNetworkManager.extractEnergy(level, worldPosition, maxExtract, simulate);
        }
        @Override public int getEnergyStored() {
            return EnergyNetworkManager.getEnergyStored(level, worldPosition);
        }
        @Override public int getMaxEnergyStored() {
            return EnergyNetworkManager.getMaxEnergyStored(level, worldPosition);
        }
        @Override public boolean canExtract() {
            return EnergyNetworkManager.hasGenerators(level, worldPosition);
        }
        @Override public boolean canReceive() { return false; }
    }

    @Override public <T> LazyOptional<T> getCapability(Capability<T> capability, Direction side) {
        if (capability == ForgeCapabilities.ENERGY) return energyCapability.cast();
        return super.getCapability(capability, side);
    }
    @Override public void invalidateCaps() {
        super.invalidateCaps();
        energyCapability.invalidate();
    }
}
