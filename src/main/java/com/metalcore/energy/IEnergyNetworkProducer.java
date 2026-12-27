package com.metalcore.energy;

import net.minecraft.core.BlockPos;

/** Contract for a machine that can supply energy to a connected cable network. */
public interface IEnergyNetworkProducer {
    BlockPos getBlockPos();
    boolean isConnectedAtRear(BlockPos cablePos);
    int getAvailableEnergy();
    int extractEnergy(int maxExtract, boolean simulate);
    int getMaxEnergyOutputPerTick();
}
