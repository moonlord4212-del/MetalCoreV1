package com.metalcore.mixin;

import com.metalcore.ArconEnchantmentCompatibility;
import com.metalcore.ArconEnchantmentTargets;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Applies the shared Arcon enchantment compatibility policy. */
@Mixin(Enchantment.class)
public abstract class UniversalArmorEnchantmentMixin {
    @Inject(method = "canEnchant", at = @At("HEAD"), cancellable = true)
    private void arcon$allowAnyArmorPiece(ItemStack stack, CallbackInfoReturnable<Boolean> cir) {
        Enchantment self = (Enchantment) (Object) this;
        if (ArconEnchantmentCompatibility.isArmorEnchantment(self)
                && ArconEnchantmentTargets.matches(stack, "armor")) {
            cir.setReturnValue(true);
        }
    }

    @Inject(method = "isCompatibleWith", at = @At("HEAD"), cancellable = true)
    private void arcon$applyCompatibilityPolicy(Enchantment other,
            CallbackInfoReturnable<Boolean> cir) {
        Enchantment self = (Enchantment) (Object) this;
        Boolean override = ArconEnchantmentCompatibility.compatibilityOverride(self, other);
        if (override != null) cir.setReturnValue(override);
    }
}
