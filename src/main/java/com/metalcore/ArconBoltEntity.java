package com.metalcore;

import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraftforge.network.NetworkHooks;

/** Physical, network-synchronised projectile used by Arcon crossbows. */
public final class ArconBoltEntity extends AbstractArrow {
    public ArconBoltEntity(EntityType<? extends ArconBoltEntity> type, Level level) {
        super(type, level);
    }

    public ArconBoltEntity(Level level, LivingEntity shooter) {
        super(ModEntities.ARCON_BOLT.get(), shooter, level);
    }

    @Override
    protected ItemStack getPickupItem() {
        return new ItemStack(ModItems.get("bolt").get());
    }

    @Override
    public Packet<ClientGamePacketListener> getAddEntityPacket() {
        return NetworkHooks.getEntitySpawningPacket(this);
    }
}
