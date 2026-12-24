package com.metalcore;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.level.Level;

/** A separately registered runner variant that retains the vanilla zombie model. */
public final class ArconRunnerZombie extends Zombie {
    public ArconRunnerZombie(EntityType<? extends Zombie> type, Level level) {
        super(type, level);
    }
}
