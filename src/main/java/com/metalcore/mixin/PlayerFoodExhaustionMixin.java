package com.metalcore.mixin;

import com.metalcore.ArconArmorEnchantments;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/** Reduces the small exhaustion pulses applied by the Hunger status effect. */
@Mixin(Player.class)
public abstract class PlayerFoodExhaustionMixin {
    @ModifyVariable(method = "causeFoodExhaustion(F)V", at = @At("HEAD"), argsOnly = true)
    private float arcon$reduceHungerEffectExhaustion(float exhaustion) {
        Player player = (Player) (Object) this;
        // Vanilla Hunger applies 0.005 exhaustion per amplifier level; ordinary
        // movement exhaustion is substantially larger and is left unchanged.
        if (player.hasEffect(MobEffects.HUNGER) && exhaustion <= 0.025F) {
            return ArconArmorEnchantments.reduceHungerExhaustion(player, exhaustion);
        }
        return exhaustion;
    }
}
