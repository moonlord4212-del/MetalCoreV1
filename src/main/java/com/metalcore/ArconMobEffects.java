package com.metalcore;

import net.minecraft.world.effect.MobEffect;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ArconMobEffects {
    public static final DeferredRegister<MobEffect> EFFECTS=
            DeferredRegister.create(ForgeRegistries.MOB_EFFECTS,MetalCore.MOD_ID);
    public static final RegistryObject<MobEffect> BOW_POISON=
            EFFECTS.register("bow_poison",()->new ArconDamageOverTimeEffect(0x75A83B));
    public static final RegistryObject<MobEffect> BOW_WITHER=
            EFFECTS.register("bow_wither",()->new ArconDamageOverTimeEffect(0x55445F));
    public static final RegistryObject<MobEffect> BOW_BLEEDING=
            EFFECTS.register("bow_bleeding",()->new ArconDamageOverTimeEffect(0xA83232));
    private ArconMobEffects(){}
}
