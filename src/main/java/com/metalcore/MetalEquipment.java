package com.metalcore;

import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.crafting.Ingredient;

/**
 * Adapts authored, generated metal progression data to Minecraft's equipment APIs.
 * The catalogue owns every stat; this class contains no per-metal balance rules.
 */
public final class MetalEquipment {
    private MetalEquipment() {}

    public static ArmorMaterial armor(String metal) {
        final GeneratedCatalog.EquipmentStats stats = stats(metal);
        return new ArmorMaterial() {
            @Override public int getDurabilityForType(ArmorItem.Type type) {
                int base = switch (type) {
                    case HELMET -> 11;
                    case CHESTPLATE -> 16;
                    case LEGGINGS -> 15;
                    case BOOTS -> 13;
                };
                return base * stats.armorMultiplier();
            }
            @Override public int getDefenseForType(ArmorItem.Type type) {
                return switch (type) {
                    case HELMET -> stats.helmetDefense();
                    case CHESTPLATE -> stats.chestplateDefense();
                    case LEGGINGS -> stats.leggingsDefense();
                    case BOOTS -> stats.bootsDefense();
                };
            }
            @Override public int getEnchantmentValue() { return stats.enchantability(); }
            @Override public SoundEvent getEquipSound() { return SoundEvents.ARMOR_EQUIP_IRON; }
            @Override public Ingredient getRepairIngredient() {
                return Ingredient.of(ModItems.get(metal + "_ingot").get());
            }
            @Override public String getName() { return "metalcore:" + metal; }
            @Override public float getToughness() { return stats.toughness(); }
            @Override public float getKnockbackResistance() { return stats.knockback(); }
        };
    }

    public static Tier tool(String metal) {
        final GeneratedCatalog.EquipmentStats stats = stats(metal);
        return new Tier() {
            @Override public int getUses() { return stats.durability() * 2; }
            @Override public float getSpeed() { return stats.miningSpeed(); }
            @Override public float getAttackDamageBonus() { return stats.attackBonus(); }
            @Override public int getLevel() { return stats.harvestLevel(); }
            @Override public int getEnchantmentValue() { return stats.enchantability(); }
            @Override public Ingredient getRepairIngredient() {
                return Ingredient.of(ModItems.get(metal + "_ingot").get());
            }
        };
    }

    private static GeneratedCatalog.EquipmentStats stats(String metal) {
        GeneratedCatalog.EquipmentStats stats = GeneratedCatalog.METAL_EQUIPMENT.get(metal);
        if (stats == null) {
            throw new IllegalArgumentException("Missing Arcon equipment profile for metal: " + metal);
        }
        return stats;
    }
}
