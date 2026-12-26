package com.metalcore;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD)
public final class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, MetalCore.MOD_ID);

    public static final RegistryObject<EntityType<ArconRunnerZombie>> RUNNER_ZOMBIE =
            ENTITY_TYPES.register("runner_zombie", () -> EntityType.Builder
                    .of(ArconRunnerZombie::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.95F)
                    .clientTrackingRange(8)
                    .build("metalcore:runner_zombie"));

    public static final RegistryObject<EntityType<ArconBoltEntity>> ARCON_BOLT =
            ENTITY_TYPES.register("arcon_bolt", () -> EntityType.Builder
                    .<ArconBoltEntity>of(ArconBoltEntity::new, MobCategory.MISC)
                    .sized(0.5F, 0.5F)
                    .clientTrackingRange(8)
                    .updateInterval(10)
                    .build("metalcore:arcon_bolt"));

    private ModEntities() {}

    @SubscribeEvent
    public static void registerAttributes(EntityAttributeCreationEvent event) {
        AttributeSupplier attributes = Zombie.createAttributes().build();
        event.put(RUNNER_ZOMBIE.get(), attributes);
    }
}
