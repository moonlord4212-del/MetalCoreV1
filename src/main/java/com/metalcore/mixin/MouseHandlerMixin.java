package com.metalcore.mixin;

import com.metalcore.ArconClientEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(MouseHandler.class)
public abstract class MouseHandlerMixin {
    @Shadow
    private double accumulatedDX;

    @Shadow
    private double accumulatedDY;

    @Inject(method = "turnPlayer", at = @At("HEAD"))
    private void arcon$applyShieldTurnPenalty(CallbackInfo callbackInfo) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.player == null) return;

        double multiplier = ArconClientEvents.getTurnMultiplier(minecraft.player);
        if (multiplier < 1.0D) {
            this.accumulatedDX *= multiplier;
            this.accumulatedDY *= multiplier;
        }
    }
}
