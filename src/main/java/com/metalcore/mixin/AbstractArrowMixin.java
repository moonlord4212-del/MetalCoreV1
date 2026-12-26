package com.metalcore.mixin;

import com.metalcore.ArconBowEnchantments;
import com.metalcore.ArconCrossbowEnchantments;
import net.minecraft.world.entity.projectile.AbstractArrow;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(AbstractArrow.class)
public abstract class AbstractArrowMixin {
    @Shadow protected boolean inGround;
    @Inject(method="tick",at=@At("TAIL"))
    private void arcon$applyBowTrajectory(CallbackInfo ci) {
        ArconBowEnchantments.tickArrow((AbstractArrow)(Object)this,this.inGround);
        ArconCrossbowEnchantments.tickArrow((AbstractArrow)(Object)this,this.inGround);
    }
}
