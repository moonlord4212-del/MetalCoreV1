package com.metalcore.mixin;

import com.metalcore.ArconHoeEnchantments;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.context.UseOnContext;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(net.minecraft.world.item.HoeItem.class)
public abstract class HoeItemMixin {
    @Inject(method = "useOn", at = @At("HEAD"), cancellable = true)
    private void arcon$tillArea(UseOnContext context, CallbackInfoReturnable<InteractionResult> cir) {
        if (!ArconHoeEnchantments.hasAreaTilling(context.getItemInHand())) return;
        if (context.getLevel().isClientSide) {
            cir.setReturnValue(InteractionResult.SUCCESS);
            return;
        }
        cir.setReturnValue(ArconHoeEnchantments.tillArea(context));
    }
}
