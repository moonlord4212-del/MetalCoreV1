package com.metalcore.mixin;

import java.util.Set;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Removes vanilla armor-slot and armor-enchantment incompatibility restrictions. */
@Mixin(Enchantment.class)
public abstract class UniversalArmorEnchantmentMixin {
    private static boolean arcon$isArmorEnchantment(Enchantment enchantment) {
        Set<EquipmentSlot> slots = enchantment.getSlotItems();
        return !slots.isEmpty() && slots.stream().allMatch(slot ->
                slot == EquipmentSlot.HEAD || slot == EquipmentSlot.CHEST
                        || slot == EquipmentSlot.LEGS || slot == EquipmentSlot.FEET);
    }

    @Inject(method = "canEnchant", at = @At("HEAD"), cancellable = true)
    private void arcon$allowAnyArmorPiece(ItemStack stack, CallbackInfoReturnable<Boolean> cir) {
        Enchantment self = (Enchantment) (Object) this;
        if (arcon$isArmorEnchantment(self) && stack.getItem() instanceof ArmorItem) {
            cir.setReturnValue(true);
        }
    }

    @Inject(method = "checkCompatibility", at = @At("HEAD"), cancellable = true)
    private void arcon$allowArmorEnchantmentsTogether(Enchantment other,
            CallbackInfoReturnable<Boolean> cir) {
        Enchantment self = (Enchantment) (Object) this;
        if (arcon$isArmorEnchantment(self) && arcon$isArmorEnchantment(other)) {
            cir.setReturnValue(true);
        }
    }
}
