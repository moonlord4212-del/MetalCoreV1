package com.metalcore;

import java.util.Set;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantment;

/**
 * Single compatibility policy for Arcon and vanilla enchantments.
 *
 * Add a pair to INCOMPATIBLE_PAIRS only after its gameplay rule is approved.
 * Explicit exceptions live beside conflicts so mixins and Arcon enchantments
 * cannot disagree about the same pair.
 */
public final class ArconEnchantmentCompatibility {
    private record Pair(String first, String second) {
        private static Pair of(String left, String right) {
            return left.compareTo(right) <= 0
                    ? new Pair(left, right)
                    : new Pair(right, left);
        }
    }

    // No incompatible pairs have been approved for the current 36 enchantments.
    private static final Set<Pair> INCOMPATIBLE_PAIRS = Set.of();

    // Explicit exceptions that must override vanilla's default restrictions.
    private static final Set<Pair> EXPLICITLY_COMPATIBLE_PAIRS = Set.of(
            pair("minecraft:silk_touch", "minecraft:fortune"),
            pair("minecraft:silk_touch", "metalcore:smelter")
    );

    private ArconEnchantmentCompatibility() {}

    private static Pair pair(String left, String right) {
        return Pair.of(left, right);
    }

    private static Pair pair(Enchantment left, Enchantment right) {
        ResourceLocation leftId = BuiltInRegistries.ENCHANTMENT.getKey(left);
        ResourceLocation rightId = BuiltInRegistries.ENCHANTMENT.getKey(right);
        if (leftId == null || rightId == null) return null;
        return Pair.of(leftId.toString(), rightId.toString());
    }

    /**
     * Returns an explicit compatibility override, or null when vanilla's
     * normal compatibility behavior should remain in control.
     */
    public static Boolean compatibilityOverride(Enchantment self, Enchantment other) {
        Pair pair = pair(self, other);
        if (pair == null) return null;
        if (INCOMPATIBLE_PAIRS.contains(pair)) return Boolean.FALSE;
        if (EXPLICITLY_COMPATIBLE_PAIRS.contains(pair)) return Boolean.TRUE;
        if (isArmorEnchantment(self) && isArmorEnchantment(other)) return Boolean.TRUE;
        return null;
    }

    /** Arcon enchantments remain mutually compatible unless a pair is explicitly forbidden. */
    public static boolean isArconCompatible(Enchantment self, Enchantment other) {
        Pair pair = pair(self, other);
        return pair == null || !INCOMPATIBLE_PAIRS.contains(pair);
    }

    public static boolean isArmorEnchantment(Enchantment enchantment) {
        if (enchantment instanceof ArconEnchantment arcon) {
            return arcon.spec().category().equals("armor");
        }
        return enchantment.category.canEnchant(Items.IRON_HELMET)
                || enchantment.category.canEnchant(Items.IRON_CHESTPLATE)
                || enchantment.category.canEnchant(Items.IRON_LEGGINGS)
                || enchantment.category.canEnchant(Items.IRON_BOOTS);
    }
}
