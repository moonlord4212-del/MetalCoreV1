package com.metalcore.energy;

import com.metalcore.CoalGeneratorBlockEntity;
import com.metalcore.ModBlocks;
import com.metalcore.PressBlockEntity;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;

/** Discovers loaded cable networks and allocates their existing generator output. */
public final class EnergyNetworkManager {
    private static final Map<Level, Map<BlockPos, FairAllocationState>> FAIR_ALLOCATIONS = new WeakHashMap<>();
    private static final class FairAllocationState {
        private long gameTime = Long.MIN_VALUE;
        private final Map<BlockPos, Integer> quotas = new HashMap<>();
        private final Set<BlockPos> served = new HashSet<>();
    }
    private record NetworkSnapshot(BlockPos root, List<CoalGeneratorBlockEntity> generators,
                                    List<PressBlockEntity> presses) {}
    private EnergyNetworkManager() {}

    private static NetworkSnapshot scanNetwork(Level level, BlockPos startPos) {
        List<CoalGeneratorBlockEntity> generators = new ArrayList<>();
        List<PressBlockEntity> presses = new ArrayList<>();
        List<BlockPos> cables = new ArrayList<>();
        if (level == null || level.isClientSide) return new NetworkSnapshot(startPos, generators, presses);
        Set<BlockPos> visited = new HashSet<>();
        Queue<BlockPos> queue = new ArrayDeque<>();
        queue.add(startPos);
        visited.add(startPos);
        while (!queue.isEmpty()) {
            BlockPos cablePos = queue.remove();
            cables.add(cablePos.immutable());
            for (Direction direction : Direction.values()) {
                BlockPos next = cablePos.relative(direction);
                if (!level.hasChunkAt(next)) continue;
                if (level.getBlockState(next).is(ModBlocks.ENERGY_CABLE.get())) {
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
        BlockPos root = cables.isEmpty() ? startPos : cables.get(0);
        return new NetworkSnapshot(root.immutable(), generators, presses);
    }

    /** Divides the current network's output budget fairly across all connected non-full presses. */
    public static int extractEnergyForPress(Level level, BlockPos cablePos, BlockPos pressPos, int maxExtract) {
        if (level == null || level.isClientSide || maxExtract <= 0) return 0;
        NetworkSnapshot network = scanNetwork(level, cablePos);
        if (network.presses().isEmpty() || network.generators().isEmpty()) return 0;
        synchronized (FAIR_ALLOCATIONS) {
            Map<BlockPos, FairAllocationState> levelAllocations =
                    FAIR_ALLOCATIONS.computeIfAbsent(level, ignored -> new HashMap<>());
            FairAllocationState allocation =
                    levelAllocations.computeIfAbsent(network.root(), ignored -> new FairAllocationState());
            long gameTime = level.getGameTime();
            if (allocation.gameTime != gameTime) {
                allocation.gameTime = gameTime;
                allocation.served.clear();
                allocation.quotas.clear();
                List<BlockPos> consumers = network.presses().stream()
                        .filter(press -> press.getEnergyStored() < PressBlockEntity.ENERGY_CAPACITY)
                        .map(press -> press.getBlockPos().immutable()).sorted().toList();
                if (!consumers.isEmpty()) {
                    int availableEnergy = network.generators().stream()
                            .mapToInt(CoalGeneratorBlockEntity::getAvailableEnergy).sum();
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
            return extractFromGenerators(network.generators(), budget, false);
        }
    }

    public static int extractEnergy(Level level, BlockPos cablePos, int maxExtract, boolean simulate) {
        if (level == null || level.isClientSide || maxExtract <= 0) return 0;
        return extractFromGenerators(scanNetwork(level, cablePos).generators(), maxExtract, simulate);
    }
    public static int getEnergyStored(Level level, BlockPos cablePos) {
        if (level == null || level.isClientSide) return 0;
        return scanNetwork(level, cablePos).generators().stream()
                .mapToInt(CoalGeneratorBlockEntity::getAvailableEnergy).sum();
    }
    public static int getMaxEnergyStored(Level level, BlockPos cablePos) {
        if (level == null || level.isClientSide) return 0;
        return scanNetwork(level, cablePos).generators().size() * CoalGeneratorBlockEntity.OUTPUT_PER_TICK;
    }
    public static boolean hasGenerators(Level level, BlockPos cablePos) {
        return level != null && !level.isClientSide && !scanNetwork(level, cablePos).generators().isEmpty();
    }
    private static int extractFromGenerators(List<CoalGeneratorBlockEntity> generators, int maxExtract, boolean simulate) {
        int remaining = Math.max(0, maxExtract), extracted = 0;
        for (CoalGeneratorBlockEntity generator : generators) {
            if (remaining <= 0) break;
            int amount = generator.extractEnergy(remaining, simulate);
            extracted += amount;
            remaining -= amount;
        }
        return extracted;
    }
}
