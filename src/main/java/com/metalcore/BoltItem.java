package com.metalcore;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ArrowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** Crossbow ammunition whose fired projectile is an Arcon bolt entity. */
public final class BoltItem extends ArrowItem {
    public BoltItem(Properties properties) {
        super(properties);
    }

    @Override
    public AbstractArrow createArrow(Level level, ItemStack stack, LivingEntity shooter) {
        return new ArconBoltEntity(level, shooter);
    }
}
