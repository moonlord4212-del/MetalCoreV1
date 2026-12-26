package com.metalcore;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;

public final class ArconDamageOverTimeEffect extends MobEffect {
    public ArconDamageOverTimeEffect(int color) { super(MobEffectCategory.HARMFUL,color); }
    @Override public boolean isDurationEffectTick(int duration,int amplifier) {
        return duration > 0 && duration % 20 == 0;
    }
    @Override public void applyEffectTick(LivingEntity entity,int amplifier) {
        if(!entity.level().isClientSide) entity.hurt(entity.damageSources().magic(),1.0F);
    }
}
