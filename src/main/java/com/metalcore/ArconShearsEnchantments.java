package com.metalcore;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ShearsItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.IForgeShearable;
import net.minecraftforge.registries.ForgeRegistries;

/** Runtime effects for Arcon's explicit shears enchantment category. */
public final class ArconShearsEnchantments {
    private ArconShearsEnchantments() {}

    public static List<ItemStack> modifyDrops(Object target, Player player, ItemStack tool,
                                               Level level, BlockPos pos, List<ItemStack> original) {
        if (level.isClientSide || tool.isEmpty() || !(tool.getItem() instanceof ShearsItem)
                || original.isEmpty()) return original;

        double global = value(tool, "shear_yield");
        double leaves = value(tool, "leaf_yield");
        double wool = value(tool, "wool_yield");
        double vines = value(tool, "vine_yield");
        double flowers = value(tool, "flower_yield");
        double plants = value(tool, "plant_yield");
        double mushrooms = value(tool, "mushroom_yield");
        double carpets = value(tool, "carpet_yield");
        double silkChance = Math.min(100.0D, value(tool, "silk_shear") * 10.0D);

        BlockState state = target instanceof LivingEntity ? null : level.getBlockState(pos);
        List<ItemStack> result = new ArrayList<>();
        for (ItemStack drop : original) {
            if (drop.isEmpty()) continue;
            result.add(drop.copy());
            double bonus = global;
            if (isLeaves(drop, state)) bonus += leaves;
            if (drop.is(ItemTags.WOOL)) bonus += wool;
            if (isVines(drop, state)) bonus += vines;
            if (isFlowers(drop, state)) bonus += flowers;
            if (isPlants(drop, state)) bonus += plants;
            if (isMushrooms(drop, state)) bonus += mushrooms;
            if (isCarpets(drop, state)) bonus += carpets;
            int extra = bonusCount(drop.getCount(), bonus, level);
            if (extra > 0) result.add(drop.copyWithCount(extra));
        }

        if (state != null && silkChance > 0.0D && level.random.nextDouble() < silkChance / 100.0D) {
            var item = state.getBlock().asItem();
            if (item != Items.AIR && result.stream().noneMatch(stack -> stack.is(item))) {
                result.add(new ItemStack(item));
            }
        }
        if (state != null) clearNearbyLeaves(level, pos, effectLevel(tool, "leaf_clear"));
        return result;
    }

    public static float modifyBreakSpeed(ItemStack tool, BlockState state, float speed) {
        if (tool.isEmpty() || !(tool.getItem() instanceof ShearsItem)
                || !(state.getBlock() instanceof IForgeShearable)) return speed;
        return (float) (speed * (1.0D + Math.min(100.0D, value(tool, "shear_speed")) / 100.0D));
    }

    public static boolean shouldDamageShears(ItemStack tool, LivingEntity user) {
        double save = Math.min(95.0D, value(tool, "durability_save"));
        return save <= 0.0D || user.getRandom().nextDouble() >= save / 100.0D;
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("shears")
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }

    private static int effectLevel(ItemStack tool, String effect) {
        int level = 0;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("shears")
                    && arcon.spec().effect().equals(effect)) level = Math.max(level, entry.getValue());
        }
        return level;
    }

    private static int bonusCount(int count, double percent, Level level) {
        double expected = count * Math.max(0.0D, Math.min(200.0D, percent)) / 100.0D;
        int whole = (int) expected;
        if (level.random.nextDouble() < expected - whole) whole++;
        return whole;
    }

    private static String blockPath(BlockState state) {
        if (state == null) return "";
        var key = ForgeRegistries.BLOCKS.getKey(state.getBlock());
        return key == null ? "" : key.getPath();
    }

    private static String itemPath(ItemStack stack) {
        var key = ForgeRegistries.ITEMS.getKey(stack.getItem());
        return key == null ? "" : key.getPath();
    }

    private static boolean isLeaves(ItemStack stack, BlockState state) {
        return (state != null && state.is(BlockTags.LEAVES)) || itemPath(stack).endsWith("_leaves");
    }

    private static boolean isVines(ItemStack stack, BlockState state) {
        return blockPath(state).contains("vine") || itemPath(stack).contains("vine");
    }

    private static boolean isFlowers(ItemStack stack, BlockState state) {
        return (state != null && state.is(BlockTags.FLOWERS)) || blockPath(state).contains("flower") || itemPath(stack).contains("flower")
                || blockPath(state).equals("wither_rose") || itemPath(stack).equals("wither_rose");
    }

    private static boolean isMushrooms(ItemStack stack, BlockState state) {
        return blockPath(state).contains("mushroom") || itemPath(stack).contains("mushroom");
    }

    private static boolean isCarpets(ItemStack stack, BlockState state) {
        return blockPath(state).endsWith("_carpet") || itemPath(stack).endsWith("_carpet");
    }

    private static boolean isPlants(ItemStack stack, BlockState state) {
        if (isLeaves(stack, state) || isVines(stack, state) || isFlowers(stack, state)
                || isMushrooms(stack, state) || isCarpets(stack, state)) return false;
        String block = blockPath(state), item = itemPath(stack);
        return block.endsWith("_grass") || block.endsWith("_fern") || block.endsWith("_roots")
                || block.endsWith("_sapling") || block.equals("dead_bush") || block.equals("sugar_cane")
                || block.equals("cactus") || block.equals("bamboo") || block.equals("kelp")
                || block.equals("seagrass") || item.endsWith("_seeds") || item.equals("wheat")
                || item.equals("sugar_cane") || item.equals("bamboo") || item.equals("kelp");
    }

    private static void clearNearbyLeaves(Level level, BlockPos center, int enchantmentLevel) {
        if (enchantmentLevel <= 0) return;
        int radius = Math.min(3, 1 + enchantmentLevel / 4);
        int limit = enchantmentLevel * 3;
        int removed = 0;
        for (BlockPos candidate : BlockPos.betweenClosed(
                center.offset(-radius, -radius, -radius), center.offset(radius, radius, radius))) {
            if (removed >= limit) return;
            if (candidate.equals(center) || !level.hasChunkAt(candidate)
                    || !level.getBlockState(candidate).is(BlockTags.LEAVES)) continue;
            if (level.destroyBlock(candidate, false)) removed++;
        }
    }
}
