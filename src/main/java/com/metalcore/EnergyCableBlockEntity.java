package com.metalcore;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Queue;
import java.util.Set;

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

    private List<CoalGeneratorBlockEntity> connectedGenerators() {
        List<CoalGeneratorBlockEntity> result = new ArrayList<>();
        if (level == null || level.isClientSide) return result;
        Set<BlockPos> visited = new HashSet<>();
        Queue<BlockPos> queue = new ArrayDeque<>();
        queue.add(worldPosition);
        visited.add(worldPosition);
        while (!queue.isEmpty()) {
            BlockPos cablePos = queue.remove();
            for (Direction direction : Direction.values()) {
                BlockPos next = cablePos.relative(direction);
                if (!level.hasChunkAt(next)) continue;
                if (level.getBlockState(next).is(ModBlocks.get("energy_cable").get())) {
                    if (visited.add(next)) queue.add(next);
                } else if (level.getBlockEntity(next) instanceof CoalGeneratorBlockEntity generator
                        && generator.isConnectedAtRear(cablePos) && !result.contains(generator)) {
                    result.add(generator);
                }
            }
        }
        return result;
    }

    private final class NetworkEnergyStorage implements IEnergyStorage {
        @Override public int receiveEnergy(int maxReceive, boolean simulate) { return 0; }

        @Override
        public int extractEnergy(int maxExtract, boolean simulate) {
            int remaining = Math.max(0, maxExtract);
            int extracted = 0;
            for (CoalGeneratorBlockEntity generator : connectedGenerators()) {
                if (remaining <= 0) break;
                int amount = generator.extractEnergy(remaining, simulate);
                extracted += amount;
                remaining -= amount;
            }
            return extracted;
        }

        @Override
        public int getEnergyStored() {
            return connectedGenerators().stream().mapToInt(CoalGeneratorBlockEntity::getAvailableEnergy).sum();
        }

        @Override
        public int getMaxEnergyStored() {
            return connectedGenerators().size() * CoalGeneratorBlockEntity.OUTPUT_PER_TICK;
        }

        @Override public boolean canExtract() { return !connectedGenerators().isEmpty(); }
        @Override public boolean canReceive() { return false; }
    }

    @Override
    public <T> LazyOptional<T> getCapability(Capability<T> capability, Direction side) {
        if (capability == ForgeCapabilities.ENERGY) return energyCapability.cast();
        return super.getCapability(capability, side);
    }

    @Override
    public void invalidateCaps() {
        super.invalidateCaps();
        energyCapability.invalidate();
    }
}
