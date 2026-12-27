package com.metalcore.energy;

import com.metalcore.ModBlocks;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;

/** Discovers loaded cable networks and allocates their existing producer output. */
public final class EnergyNetworkManager {
    private static final Map<Level, Map<BlockPos, FairAllocationState>> FAIR_ALLOCATIONS = new WeakHashMap<>();

    private static final class FairAllocationState {
        private long gameTime = Long.MIN_VALUE;
        private final Map<BlockPos, Integer> quotas = new HashMap<>();
        private final Set<BlockPos> served = new HashSet<>();
    }

    private record NetworkSnapshot(BlockPos root, List<IEnergyNetworkProducer> producers,
                                    List<IEnergyNetworkConsumer> consumers) {}

    private EnergyNetworkManager() {}

    private static NetworkSnapshot scanNetwork(Level level, BlockPos startPos) {
        List<IEnergyNetworkProducer> producers = new ArrayList<>();
        List<IEnergyNetworkConsumer> consumers = new ArrayList<>();
        List<BlockPos> cables = new ArrayList<>();
        if (level == null || level.isClientSide) return new NetworkSnapshot(startPos, producers, consumers);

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
                if (adjacent instanceof IEnergyNetworkProducer producer
                        && producer.isConnectedAtRear(cablePos) && !producers.contains(producer)) {
                    producers.add(producer);
                } else if (adjacent instanceof IEnergyNetworkConsumer consumer
                        && consumer.isConnectedAtRear(cablePos) && !consumers.contains(consumer)) {
                    consumers.add(consumer);
                }
            }
        }

        cables.sort(BlockPos::compareTo);
        consumers.sort(Comparator.comparing(IEnergyNetworkConsumer::getBlockPos));
        producers.sort(Comparator.comparing(IEnergyNetworkProducer::getBlockPos));
        BlockPos root = cables.isEmpty() ? startPos : cables.get(0);
        return new NetworkSnapshot(root.immutable(), producers, consumers);
    }

    /** Divides the current network output fairly across all connected consumers that have room. */
    public static int extractEnergyForConsumer(Level level, BlockPos cablePos,
                                               IEnergyNetworkConsumer consumer, int maxExtract) {
        if (level == null || level.isClientSide || consumer == null || maxExtract <= 0) return 0;
        NetworkSnapshot network = scanNetwork(level, cablePos);
        if (network.consumers().isEmpty() || network.producers().isEmpty()) return 0;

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

                List<IEnergyNetworkConsumer> activeConsumers = network.consumers().stream()
                        .filter(candidate -> candidate.getEnergyStored() < candidate.getEnergyCapacity())
                        .toList();

                if (!activeConsumers.isEmpty()) {
                    int availableEnergy = network.producers().stream()
                            .mapToInt(IEnergyNetworkProducer::getAvailableEnergy).sum();
                    int totalInputLimit = activeConsumers.stream()
                            .mapToInt(IEnergyNetworkConsumer::getEnergyInputPerTick).sum();
                    int totalBudget = Math.min(availableEnergy, totalInputLimit);
                    int rotation = (int) Math.floorMod(gameTime, activeConsumers.size());

                    for (IEnergyNetworkConsumer candidate : activeConsumers) {
                        allocation.quotas.put(candidate.getBlockPos().immutable(), 0);
                    }

                    int remaining = totalBudget;
                    while (remaining > 0) {
                        boolean allocatedThisPass = false;
                        for (int offset = 0; offset < activeConsumers.size(); offset++) {
                            IEnergyNetworkConsumer candidate =
                                    activeConsumers.get((rotation + offset) % activeConsumers.size());
                            BlockPos candidatePos = candidate.getBlockPos().immutable();
                            int currentQuota = allocation.quotas.get(candidatePos);
                            if (currentQuota >= candidate.getEnergyInputPerTick()) continue;

                            allocation.quotas.put(candidatePos, currentQuota + 1);
                            remaining--;
                            allocatedThisPass = true;
                            if (remaining == 0) break;
                        }
                        if (!allocatedThisPass) break;
                    }
                }
            }

            BlockPos consumerPos = consumer.getBlockPos().immutable();
            if (!allocation.quotas.containsKey(consumerPos) || !allocation.served.add(consumerPos)) return 0;
            int budget = Math.min(maxExtract, allocation.quotas.get(consumerPos));
            return extractFromProducers(network.producers(), budget, false);
        }
    }

    public static int extractEnergy(Level level, BlockPos cablePos, int maxExtract, boolean simulate) {
        if (level == null || level.isClientSide || maxExtract <= 0) return 0;
        return extractFromProducers(scanNetwork(level, cablePos).producers(), maxExtract, simulate);
    }

    public static int getEnergyStored(Level level, BlockPos cablePos) {
        if (level == null || level.isClientSide) return 0;
        return scanNetwork(level, cablePos).producers().stream()
                .mapToInt(IEnergyNetworkProducer::getAvailableEnergy).sum();
    }

    public static int getMaxEnergyStored(Level level, BlockPos cablePos) {
        if (level == null || level.isClientSide) return 0;
        return scanNetwork(level, cablePos).producers().stream()
                .mapToInt(IEnergyNetworkProducer::getMaxEnergyOutputPerTick).sum();
    }

    public static boolean hasProducers(Level level, BlockPos cablePos) {
        return level != null && !level.isClientSide && !scanNetwork(level, cablePos).producers().isEmpty();
    }

    private static int extractFromProducers(List<IEnergyNetworkProducer> producers,
                                            int maxExtract, boolean simulate) {
        int remaining = Math.max(0, maxExtract);
        int extracted = 0;
        for (IEnergyNetworkProducer producer : producers) {
            if (remaining <= 0) break;
            int amount = producer.extractEnergy(remaining, simulate);
            extracted += amount;
            remaining -= amount;
        }
        return extracted;
    }
}
