package com.metalcore.energy;

import net.minecraft.core.BlockPos;

/** Contract for a machine that can receive energy from a connected cable network. */
public interface IEnergyNetworkConsumer {
    BlockPos getBlockPos();
    boolean isConnectedAtRear(BlockPos cablePos);
    int getEnergyStored();
    int getEnergyCapacity();
    int getEnergyInputPerTick();
}
