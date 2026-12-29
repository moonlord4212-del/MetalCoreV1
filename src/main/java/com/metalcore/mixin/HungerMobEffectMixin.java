package com.metalcore.mixin;

import com.metalcore.ArconArmorEnchantments;
import net.minecraft.world.effect.HungerMobEffect;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(HungerMobEffect.class)
public abstract class HungerMobEffectMixin {
    @Redirect(method = "applyEffectTick", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/player/Player;causeFoodExhaustion(F)V"))
    private void arcon$reduceHungerExhaustion(Player player, float exhaustion) {
        player.causeFoodExhaustion(ArconArmorEnchantments.reduceHungerExhaustion(player, exhaustion));
    }
}
