package com.metalcore.mixin;

import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.Enchantments;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Applies the approved vanilla bow/crossbow levels and pair compatibility.
 * Unbreaking is deliberately omitted from the max-level override until its
 * global level is reconciled with the fishing-rod category.
 */
@Mixin(Enchantment.class)
public abstract class VanillaRangedEnchantmentMixin {
    private static boolean arcon$isApprovedRanged(Enchantment enchantment) {
        return enchantment == Enchantments.POWER_ARROWS
                || enchantment == Enchantments.PUNCH_ARROWS
                || enchantment == Enchantments.FLAMING_ARROWS
                || enchantment == Enchantments.INFINITY_ARROWS
                || enchantment == Enchantments.UNBREAKING
                || enchantment == Enchantments.MENDING
                || enchantment == Enchantments.VANISHING_CURSE
                || enchantment == Enchantments.MULTISHOT
                || enchantment == Enchantments.PIERCING
                || enchantment == Enchantments.QUICK_CHARGE;
    }

    @Inject(method = "checkCompatibility", at = @At("HEAD"), cancellable = true)
    private void arcon$allowApprovedRangedPair(Enchantment other,
            CallbackInfoReturnable<Boolean> cir) {
        Enchantment self = (Enchantment) (Object) this;
        if (arcon$isApprovedRanged(self) && arcon$isApprovedRanged(other)) {
            cir.setReturnValue(true);
        }
    }

    @Inject(method = "getMaxLevel", at = @At("HEAD"), cancellable = true)
    private void arcon$overrideApprovedRangedLevel(CallbackInfoReturnable<Integer> cir) {
        Enchantment self = (Enchantment) (Object) this;
        if (self == Enchantments.POWER_ARROWS
                || self == Enchantments.PUNCH_ARROWS
                || self == Enchantments.FLAMING_ARROWS
                || self == Enchantments.MULTISHOT
                || self == Enchantments.PIERCING
                || self == Enchantments.QUICK_CHARGE) {
            cir.setReturnValue(10);
        }
        // Infinity, Mending and Vanishing Curse are already level I.
        // Unbreaking remains vanilla III until its global category conflict is resolved.
    }
}
