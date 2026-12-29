package com.metalcore.mixin;

import com.metalcore.ArconFishingRodEnchantments;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.FishingHook;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(FishingHook.class)
public abstract class FishingHookMixin {
    @Inject(method = "tick", at = @At("TAIL"))
    private void arcon$synchronizeMultiBobberBite(CallbackInfo ci) {
        ArconFishingRodEnchantments.synchronizeBite((FishingHook) (Object) this);
    }

    @Inject(method = "remove", at = @At("TAIL"))
    private void arcon$restoreServerOwnerHook(Entity.RemovalReason reason, CallbackInfo ci) {
        ArconFishingRodEnchantments.onHookRemoved((FishingHook) (Object) this);
    }

    @Inject(method = "onClientRemoval", at = @At("TAIL"))
    private void arcon$restoreClientOwnerHook(CallbackInfo ci) {
        ArconFishingRodEnchantments.onHookRemoved((FishingHook) (Object) this);
    }
}
