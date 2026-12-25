package com.metalcore.mixin;

import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MobSpawnType;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Raises the vanilla per-mob natural pack cap only for hostile biome spawns. */
@Mixin(Mob.class)
public abstract class MobSpawnGroupMixin {
    @Inject(method = "getMaxSpawnClusterSize", at = @At("HEAD"), cancellable = true)
    private void metalcore$allowSevenHostileNaturalSpawns(CallbackInfoReturnable<Integer> cir) {
        Mob mob = (Mob) (Object) this;
        if (isHostileNaturalSpawn(mob)) {
            cir.setReturnValue(7);
        }
    }

    @Inject(method = "isMaxGroupSizeReached", at = @At("HEAD"), cancellable = true)
    private void metalcore$stopHostileNaturalPackAtSeven(int count, CallbackInfoReturnable<Boolean> cir) {
        Mob mob = (Mob) (Object) this;
        if (isHostileNaturalSpawn(mob)) {
            cir.setReturnValue(count >= 7);
        }
    }

    private static boolean isHostileNaturalSpawn(Mob mob) {
        return mob.getType().getCategory() == MobCategory.MONSTER
                && mob.getSpawnType() == MobSpawnType.NATURAL;
    }
}
