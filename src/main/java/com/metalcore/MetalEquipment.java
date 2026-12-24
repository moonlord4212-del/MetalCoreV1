package com.metalcore;

import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.crafting.Ingredient;

/** Shared, per-metal equipment progression for Arcon 0.4.1. */
public final class MetalEquipment {
    private MetalEquipment() {}

    public static ArmorMaterial armor(String metal) {
        final Stats s = stats(metal);
        return new ArmorMaterial() {
            @Override public int getDurabilityForType(ArmorItem.Type type) {
                int base = switch (type) {
                    case HELMET -> 11;
                    case CHESTPLATE -> 16;
                    case LEGGINGS -> 15;
                    case BOOTS -> 13;
                };
                return base * s.durability;
            }
            @Override public int getDefenseForType(ArmorItem.Type type) {
                return switch (type) {
                    case HELMET -> s.defense[0];
                    case CHESTPLATE -> s.defense[1];
                    case LEGGINGS -> s.defense[2];
                    case BOOTS -> s.defense[3];
                };
            }
            @Override public int getEnchantmentValue() { return s.enchantability; }
            @Override public SoundEvent getEquipSound() { return SoundEvents.ARMOR_EQUIP_IRON; }
            @Override public Ingredient getRepairIngredient() {
                return Ingredient.of(ModItems.get(metal + "_ingot").get());
            }
            @Override public String getName() { return "metalcore:" + metal; }
            @Override public float getToughness() { return s.toughness; }
            @Override public float getKnockbackResistance() { return s.knockback; }
        };
    }

    public static Tier tool(String metal) {
        final Stats s = stats(metal);
        return new Tier() {
            @Override public int getUses() { return s.durability * 2; }
            @Override public float getSpeed() { return s.miningSpeed; }
            @Override public float getAttackDamageBonus() { return s.attackBonus; }
            @Override public int getLevel() { return s.harvestLevel; }
            @Override public int getEnchantmentValue() { return s.enchantability; }
            @Override public Ingredient getRepairIngredient() {
                return Ingredient.of(ModItems.get(metal + "_ingot").get());
            }
        };
    }

    private static Stats stats(String metal) {
        // Common materials cluster around iron. Named advanced metals move into
        // diamond/netherite territory without making every catalogue entry equal.
        if (metal.equals("titanium") || metal.equals("cobalt") || metal.equals("chromium")
                || metal.equals("vanadium") || metal.equals("zirconium") || metal.equals("niobium")) {
            return new Stats(3, 19, 900, 8.0F, 2.5F, 3, 14, 1.5F, 0.05F,
                    new int[]{3, 7, 5, 4});
        }
        if (metal.equals("tungsten") || metal.equals("iridium") || metal.equals("osmium")
                || metal.equals("platinum") || metal.equals("rhenium") || metal.equals("tantalum")) {
            return new Stats(4, 22, 1500, 9.0F, 3.5F, 4, 18, 2.5F, 0.10F,
                    new int[]{3, 8, 6, 4});
        }
        int h = Math.abs(metal.hashCode());
        int variation = h % 3 - 1;
        return new Stats(2, 10 + (h % 4), 250 + (h % 3) * 80,
                5.5F + (h % 4) * 0.35F, 1.0F + (h % 3) * 0.2F,
                2, 8 + (h % 5), 0.0F, 0.0F,
                new int[]{Math.max(1, 2 + variation), 6 + variation, 5 + variation, Math.max(1, 2 + variation)});
    }

    private record Stats(int harvestLevel, int enchantability, int durability,
                         float miningSpeed, float attackBonus, int ignored,
                         int durabilityUnused, float toughness, float knockback,
                         int[] defense) {
        private Stats(int harvestLevel, int enchantability, int durability,
                      float miningSpeed, float attackBonus, int ignored,
                      int durabilityUnused, float toughness, float knockback, int[] defense) {
            this.harvestLevel = harvestLevel;
            this.enchantability = enchantability;
            this.durability = durability;
            this.miningSpeed = miningSpeed;
            this.attackBonus = attackBonus;
            this.toughness = toughness;
            this.knockback = knockback;
            this.defense = defense;
        }
    }
}
