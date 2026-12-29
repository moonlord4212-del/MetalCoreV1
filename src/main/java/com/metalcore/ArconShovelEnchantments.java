package com.metalcore;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.RegistryObject;

/** Runtime for the Prospector gravel-to-flint bonus. */
public final class ArconShovelEnchantments {
    private ArconShovelEnchantments() {}

    private static int level(ItemStack tool) {
        RegistryObject<Enchantment> holder = ModEnchantments.get("sifting");
        return tool.isEmpty() || holder == null ? 0
                : EnchantmentHelper.getItemEnchantmentLevel(holder.get(), tool);
    }

    private static double chance(ItemStack tool) {
        int enchantmentLevel = level(tool);
        RegistryObject<Enchantment> holder = ModEnchantments.get("sifting");
        if (enchantmentLevel <= 0 || holder == null
                || !(holder.get() instanceof ArconEnchantment arcon)) return 0.0D;
        return arcon.spec().value(enchantmentLevel);
    }

    /**
     * On a successful bonus roll, the ordinary gravel drop becomes flint.
     * Vanilla gravel loot (including its own flint chance and Fortune handling)
     * is generated first and remains authoritative when it already yields flint.
     */
    public static List<ItemStack> modifyDrops(
            List<ItemStack> original, ServerLevel level, BlockState state, ItemStack tool) {
        if (level.isClientSide || !(ArconEnchantmentTargets.matches(tool, "shovel"))
                || !state.is(Blocks.GRAVEL) || original.isEmpty()) return original;

        double bonusChance = chance(tool);
        if (bonusChance <= 0.0D || level.random.nextDouble() >= bonusChance / 100.0D) {
            return original;
        }

        List<ItemStack> result = new ArrayList<>(original.size());
        boolean converted = false;
        for (ItemStack drop : original) {
            if (!converted && drop.is(Items.GRAVEL)) {
                result.add(new ItemStack(Items.FLINT, drop.getCount()));
                converted = true;
            } else {
                result.add(drop.copy());
            }
        }
        return converted ? result : original;
    }
}
