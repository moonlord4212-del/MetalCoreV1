package com.metalcore;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Shared opt-in contract for Arcon enchantment targets.
 *
 * Add-on items join a category by adding their item ID to the matching
 * data/metalcore/tags/items/enchantable/*.json tag. Runtime handlers and
 * enchanting-table eligibility must use this same contract.
 */
public final class ArconEnchantmentTargets {
    public static final TagKey<Item> ARMOR = tag("armor");
    public static final TagKey<Item> SHIELD = tag("shield");
    public static final TagKey<Item> MELEE = tag("melee");
    public static final TagKey<Item> PICKAXE = tag("pickaxe");
    public static final TagKey<Item> AXE = tag("axe");
    public static final TagKey<Item> SHOVEL = tag("shovel");
    public static final TagKey<Item> HOE = tag("hoe");
    public static final TagKey<Item> SHEARS = tag("shears");
    public static final TagKey<Item> FISHING_ROD = tag("fishing_rod");

    private ArconEnchantmentTargets() {}

    private static TagKey<Item> tag(String category) {
        return TagKey.create(Registries.ITEM,
                new ResourceLocation(MetalCore.MOD_ID, "enchantable/" + category));
    }

    public static boolean matches(ItemStack stack, String category) {
        if (stack.isEmpty()) return false;
        return switch (category) {
            case "armor" -> stack.is(ARMOR);
            case "shield" -> stack.is(SHIELD);
            case "melee" -> stack.is(MELEE);
            case "pickaxe" -> stack.is(PICKAXE);
            case "axe" -> stack.is(AXE);
            case "shovel" -> stack.is(SHOVEL);
            case "hoe" -> stack.is(HOE);
            case "shears" -> stack.is(SHEARS);
            case "fishing_rod" -> stack.is(FISHING_ROD);
            default -> false;
        };
    }
}
