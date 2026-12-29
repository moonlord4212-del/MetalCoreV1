package com.metalcore;

import java.util.Map;
import java.util.UUID;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;

/** Runtime attribute and regeneration effects for the approved armor enchantments. */
public final class ArconArmorEnchantments {
    private static final UUID VITALITY = UUID.fromString("c7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b3001");
    private static final UUID KNOCKBACK = UUID.fromString("c7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b3002");
    private static final UUID SWIFTNESS = UUID.fromString("c7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b3003");

    private ArconArmorEnchantments() {}

    public static void tick(LivingEntity entity) {
        if (entity.level().isClientSide) return;
        update(entity, Attributes.MAX_HEALTH, VITALITY, value(entity, "health"),
                AttributeModifier.Operation.ADDITION, "Arcon armor vitality");
        update(entity, Attributes.KNOCKBACK_RESISTANCE, KNOCKBACK,
                Math.min(100.0D, value(entity, "knockback_resist")) / 100.0D,
                AttributeModifier.Operation.ADDITION, "Arcon armor knockback resistance");
        update(entity, Attributes.MOVEMENT_SPEED, SWIFTNESS,
                value(entity, "movement_speed") / 100.0D,
                AttributeModifier.Operation.MULTIPLY_TOTAL, "Arcon armor movement speed");

        if (entity.tickCount % 20 == 0) {
            double regeneration = value(entity, "regeneration");
            if (regeneration > 0.0D && entity.getHealth() < entity.getMaxHealth()) {
                entity.heal((float) regeneration);
            }
        }
    }

    public static void onEffectAdded(net.minecraftforge.event.entity.living.MobEffectEvent.Added event) {
        LivingEntity entity = event.getEntity();
        if (entity.level().isClientSide) return;
        var effect = event.getEffectInstance();
        if (effect == null || effect.getEffect().getCategory() != net.minecraft.world.effect.MobEffectCategory.HARMFUL)
            return;
        double reduction = Math.max(0.0D, Math.min(100.0D, value(entity, "status_resistance")));
        if (reduction <= 0.0D || effect.isInfiniteDuration()) return;
        effect.mapDuration(duration -> Math.max(0, (int) Math.floor(duration * (1.0D - reduction / 100.0D))));
    }

    public static float reduceHungerExhaustion(LivingEntity entity, float exhaustion) {
        double reduction = Math.max(0.0D, Math.min(100.0D, value(entity, "exhaustion_save")));
        return (float) (exhaustion * (1.0D - reduction / 100.0D));
    }

    public static void onJump(net.minecraftforge.event.entity.living.LivingEvent.LivingJumpEvent event) {
        LivingEntity entity = event.getEntity();
        if (entity.level().isClientSide) return;
        double bonus = Math.max(0.0D, value(entity, "jump")) / 100.0D;
        if (bonus <= 0.0D) return;
        var motion = entity.getDeltaMovement();
        entity.setDeltaMovement(motion.x, motion.y * Math.sqrt(1.0D + bonus), motion.z);
        entity.hurtMarked = true;
    }

    private static void update(LivingEntity entity, Attribute attribute, UUID id, double amount,
                               AttributeModifier.Operation operation, String name) {
        AttributeInstance instance = entity.getAttribute(attribute);
        if (instance == null) return;
        AttributeModifier current = instance.getModifier(id);
        if (amount <= 0.0D) {
            if (current != null) instance.removeModifier(id);
            return;
        }
        if (current != null && Math.abs(current.getAmount() - amount) <= 1.0E-9D
                && current.getOperation() == operation) return;
        instance.removeModifier(id);
        instance.addTransientModifier(new AttributeModifier(id, name, amount, operation));
    }

    private static double value(LivingEntity entity, String effect) {
        double total = 0.0D;
        for (ItemStack armor : entity.getArmorSlots()) {
            if (!ArconEnchantmentTargets.matches(armor, "armor")) continue;
            for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(armor).entrySet()) {
                if (entry.getKey() instanceof ArconEnchantment arcon
                        && arcon.spec().category().equals("armor")
                        && arcon.spec().effect().equals(effect)) {
                    total += arcon.spec().value(entry.getValue());
                }
            }
        }
        return total;
    }
}
