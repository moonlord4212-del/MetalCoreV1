package com.metalcore.mixin;

import com.metalcore.ArconFishingRodEnchantments;
import net.minecraft.world.entity.projectile.FishingHook;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(FishingHook.class)
public abstract class FishingHookMixin {
    @Inject(method = "tick", at = @At("HEAD"))
    private void arcon$synchronizeBeforeTick(CallbackInfo ci) {
        ArconFishingRodEnchantments.synchronizeBeforeTick((FishingHook) (Object) this);
    }

    @Inject(method = "tick", at = @At("TAIL"))
    private void arcon$synchronizeAfterTick(CallbackInfo ci) {
        ArconFishingRodEnchantments.synchronizeAfterTick((FishingHook) (Object) this);
    }
}
