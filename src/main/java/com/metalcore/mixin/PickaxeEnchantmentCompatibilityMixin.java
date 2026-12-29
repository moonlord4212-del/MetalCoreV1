package com.metalcore.mixin;

import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.Enchantments;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Silk Touch and Fortune may coexist; Silk Touch owns the actual drop result. */
@Mixin(Enchantment.class)
public abstract class PickaxeEnchantmentCompatibilityMixin {
    @Inject(method = "isCompatibleWith", at = @At("HEAD"), cancellable = true)
    private void arcon$allowSilkTouchAndFortune(Enchantment other,
            CallbackInfoReturnable<Boolean> cir) {
        Enchantment self = (Enchantment) (Object) this;
        boolean silkFortunePair =
                (self == Enchantments.SILK_TOUCH && other == Enchantments.BLOCK_FORTUNE)
                || (self == Enchantments.BLOCK_FORTUNE && other == Enchantments.SILK_TOUCH);
        if (silkFortunePair) cir.setReturnValue(true);
    }
}
