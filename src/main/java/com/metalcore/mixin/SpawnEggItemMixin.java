package com.metalcore.mixin;

import com.metalcore.MobFamilySpawnEggs;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SpawnEggItem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(SpawnEggItem.class)
public abstract class SpawnEggItemMixin {
    private static final String SPAWN_TARGET =
            "Lnet/minecraft/world/entity/EntityType;spawn(Lnet/minecraft/server/level/ServerLevel;"
                    + "Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/entity/player/Player;"
                    + "Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/entity/MobSpawnType;ZZ)"
                    + "Lnet/minecraft/world/entity/Entity;";

    @Redirect(method = "useOn", at = @At(value = "INVOKE", target = SPAWN_TARGET))
    private net.minecraft.world.entity.Entity arcon$chooseFamilyOnBlockUse(EntityType<?> originalType, ServerLevel level,
            ItemStack stack, Player player, BlockPos pos, MobSpawnType reason,
            boolean alignPosition, boolean invertY) {
        return MobFamilySpawnEggs.spawn(originalType, level, stack, player, pos,
                reason, alignPosition, invertY);
    }

    @Redirect(method = "use", at = @At(value = "INVOKE", target = SPAWN_TARGET))
    private net.minecraft.world.entity.Entity arcon$chooseFamilyOnAirUse(EntityType<?> originalType, ServerLevel level,
            ItemStack stack, Player player, BlockPos pos, MobSpawnType reason,
            boolean alignPosition, boolean invertY) {
        return MobFamilySpawnEggs.spawn(originalType, level, stack, player, pos,
                reason, alignPosition, invertY);
    }
}
