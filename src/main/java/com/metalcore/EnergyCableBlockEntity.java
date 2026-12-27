package com.metalcore;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Set;
import java.util.WeakHashMap;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.capabilities.Capability;
import net.minecraftforge.common.capabilities.ForgeCapabilities;
import net.minecraftforge.common.util.LazyOptional;
import net.minecraftforge.energy.IEnergyStorage;

public final class EnergyCableBlockEntity extends BlockEntity {
    private static final Map<Level, Map<BlockPos, FairAllocationState>> FAIR_ALLOCATIONS = new WeakHashMap<>();

    private static final class FairAllocationState {
        private long gameTime = Long.MIN_VALUE;
        private final Map<BlockPos, Integer> quotas = new HashMap<>();
        private final Set<BlockPos> served = new HashSet<>();
    }

    private record NetworkSnapshot(
            BlockPos root,
            List<CoalGeneratorBlockEntity> generators,
            List<PressBlockEntity> presses
    ) {}

    private final LazyOptional<IEnergyStorage> energyCapability = LazyOptional.of(() -> new NetworkEnergyStorage());

    public EnergyCableBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.ENERGY_CABLE.get(), pos, state);
    }

    private NetworkSnapshot scanNetwork() {
        List<CoalGeneratorBlockEntity> generators = new ArrayList<>();
        List<PressBlockEntity> presses = new ArrayList<>();
        List<BlockPos> cables = new ArrayList<>();
        if (level == null || level.isClientSide) {
            return new NetworkSnapshot(worldPosition, generators, presses);
        }

        Set<BlockPos> visited = new HashSet<>();
        Queue<BlockPos> queue = new ArrayDeque<>();
        queue.add(worldPosition);
        visited.add(worldPosition);
        while (!queue.isEmpty()) {
            BlockPos cablePos = queue.remove();
            cables.add(cablePos.immutable());
            for (Direction direction : Direction.values()) {
                BlockPos next = cablePos.relative(direction);
                if (!level.hasChunkAt(next)) continue;
                if (level.getBlockState(next).is(ModBlocks.get("energy_cable").get())) {
                    if (visited.add(next)) queue.add(next);
                    continue;
                }

                BlockEntity adjacent = level.getBlockEntity(next);
                if (adjacent instanceof CoalGeneratorBlockEntity generator
                        && generator.isConnectedAtRear(cablePos) && !generators.contains(generator)) {
                    generators.add(generator);
                } else if (adjacent instanceof PressBlockEntity press
                        && press.isConnectedAtRear(cablePos) && !presses.contains(press)) {
                    presses.add(press);
                }
            }
        }

        cables.sort(BlockPos::compareTo);
        presses.sort(Comparator.comparing(PressBlockEntity::getBlockPos));
        generators.sort(Comparator.comparing(CoalGeneratorBlockEntity::getBlockPos));
        BlockPos root = cables.isEmpty() ? worldPosition : cables.get(0);
        return new NetworkSnapshot(root.immutable(), generators, presses);
    }

    private List<CoalGeneratorBlockEntity> connectedGenerators() {
        return scanNetwork().generators();
    }

    /**
     * Allocates the current network's available output across all presses that have room
     * for energy. The per-tick consumer snapshot and served set are shared by every cable
     * block in the same connected network, so block-entity tick order cannot starve later
     * presses. The generator's existing per-tick output budget is never increased.
     */
    public int extractEnergyForPress(BlockPos pressPos, int maxExtract) {
        if (level == null || level.isClientSide || maxExtract <= 0) return 0;

        NetworkSnapshot network = scanNetwork();
        if (network.presses().isEmpty() || network.generators().isEmpty()) return 0;

        FairAllocationState allocation;
        synchronized (FAIR_ALLOCATIONS) {
            Map<BlockPos, FairAllocationState> levelAllocations =
                    FAIR_ALLOCATIONS.computeIfAbsent(level, ignored -> new HashMap<>());
            allocation = levelAllocations.computeIfAbsent(network.root(), ignored -> new FairAllocationState());

            long gameTime = level.getGameTime();
            if (allocation.gameTime != gameTime) {
                allocation.gameTime = gameTime;
                allocation.served.clear();
                allocation.quotas.clear();

                List<BlockPos> consumers = network.presses().stream()
                        .filter(press -> press.getEnergyStored() < PressBlockEntity.ENERGY_CAPACITY)
                        .map(press -> press.getBlockPos().immutable())
                        .sorted()
                        .toList();
                if (!consumers.isEmpty()) {
                    int availableEnergy = network.generators().stream()
                            .mapToInt(CoalGeneratorBlockEntity::getAvailableEnergy)
                            .sum();
                    int totalBudget = Math.min(availableEnergy,
                            consumers.size() * PressBlockEntity.ENERGY_INPUT_PER_TICK);
                    int baseShare = totalBudget / consumers.size();
                    int remainder = totalBudget % consumers.size();
                    int rotation = (int) Math.floorMod(gameTime, consumers.size());

                    for (int priority = 0; priority < consumers.size(); priority++) {
                        int consumerIndex = (rotation + priority) % consumers.size();
                        int quota = baseShare + (priority < remainder ? 1 : 0);
                        allocation.quotas.put(consumers.get(consumerIndex), quota);
                    }
                }
            }

            BlockPos consumerPos = pressPos.immutable();
            if (!allocation.quotas.containsKey(consumerPos) || !allocation.served.add(consumerPos)) return 0;

            int budget = Math.min(maxExtract, allocation.quotas.get(consumerPos));
            return extractFromGenerators(network.generators(), budget);
        }
    }

    private int extractFromGenerators(List<CoalGeneratorBlockEntity> generators, int maxExtract) {
        int remaining = Math.max(0, maxExtract);
        int extracted = 0;
        for (CoalGeneratorBlockEntity generator : generators) {
            if (remaining <= 0) break;
            int amount = generator.extractEnergy(remaining, false);
            extracted += amount;
            remaining -= amount;
        }
        return extracted;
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
