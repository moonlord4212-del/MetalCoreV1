package com.metalcore.mixin;

import java.util.function.Consumer;
import com.metalcore.ArconPickaxeEnchantments;
import com.metalcore.ArconAxeEnchantments;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.DiggerItem;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** Redirects mining durability only; the runtime helper leaves non-pickaxe diggers unchanged. */
@Mixin(DiggerItem.class)
public abstract class DiggerItemMixin {
    @Redirect(method = "mineBlock", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/ItemStack;hurtAndBreak(ILnet/minecraft/world/entity/LivingEntity;Ljava/util/function/Consumer;)V"))
    private void arcon$savePickaxeDurability(ItemStack stack, int amount,
            LivingEntity user, Consumer<LivingEntity> onBroken) {
        boolean consumeDurability = stack.getItem() instanceof AxeItem
                ? ArconAxeEnchantments.shouldDamageAxe(stack, user)
                : ArconPickaxeEnchantments.shouldDamagePickaxe(stack, user);
        if (consumeDurability) stack.hurtAndBreak(amount, user, onBroken);
    }
}
