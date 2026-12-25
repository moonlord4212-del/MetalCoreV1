package com.metalcore;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SmeltingRecipe;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.ForgeRegistries;

/** Runtime effects for Arcon's explicit pickaxe enchantment category. */
public final class ArconPickaxeEnchantments {
    private ArconPickaxeEnchantments() {}

    public static float modifyBreakSpeed(ItemStack tool, BlockState state, Level level,
                                         BlockPos pos, float speed) {
        if (tool.isEmpty() || !(tool.getItem() instanceof PickaxeItem)) return speed;

        double bonus = 0.0D;
        if (pos != null && pos.getY() <= 0 && isOreBlock(state)) {
            bonus += value(tool, "deep_mining") * 5.0D;
        }
        if (pos != null && !level.canSeeSky(pos)) {
            bonus += value(tool, "stone_speed");
        }
        if (isBaseStone(state)) {
            bonus += value(tool, "stone_damage");
        }
        return (float) (speed * (1.0D + bonus / 100.0D));
    }

    public static boolean hasVeinMining(ItemStack tool) {
        return !tool.isEmpty() && tool.getItem() instanceof PickaxeItem
                && value(tool, "vein_mine") > 0.0D;
    }

    /** Returns true when vanilla mining durability should be consumed. */
    public static boolean shouldDamagePickaxe(ItemStack tool, LivingEntity user) {
        if (tool.isEmpty() || !(tool.getItem() instanceof PickaxeItem)) return true;
        double save = Math.min(100.0D, value(tool, "durability_save"));
        return save <= 0.0D || user.getRandom().nextFloat() >= save / 100.0D;
    }

    /**
     * Mutates the harvest event's drop list. Bonus drops are skipped for Silk Touch;
     * Smelter also checks the actual enchantment to cover manually-created stacks.
     */
    public static List<ItemStack> modifyDrops(List<ItemStack> original, Player player,
                                               BlockState state, BlockPos pos,
                                               boolean silkTouching) {
        ItemStack tool = player.getMainHandItem();
        if (player.level().isClientSide || tool.isEmpty()
                || !(tool.getItem() instanceof PickaxeItem) || original.isEmpty()) return original;

        if (silkTouching || hasSilkTouch(tool)) return original;

        String blockPath = blockPath(state);
        boolean metalOre = isMetalCoreOre(state) && hasRawMetalChunk(original);
        boolean mineralOre = isMetalCoreOre(state) && hasMineralDust(original);

        if (metalOre && chance(tool, "crushed_ore", player)) {
            for (ItemStack drop : new ArrayList<>(original)) {
                if (isRawMetalChunk(drop)) original.add(drop.copyWithCount(1));
            }
        }

        if (mineralOre && chance(tool, "mineral_yield", player)) {
            for (ItemStack drop : new ArrayList<>(original)) {
                if (isMetalCoreDust(drop)) original.add(drop.copyWithCount(1));
            }
        }

        if (metalOre && chance(tool, "ore_enrichment", player)) {
            String metalId = blockPath.substring(0, blockPath.length() - "_ore".length());
            Item nugget = ForgeRegistries.ITEMS.getValue(new ResourceLocation(MetalCore.MOD_ID, metalId + "_nugget"));
            if (nugget != null && nugget != net.minecraft.world.item.Items.AIR) {
                original.add(new ItemStack(nugget));
            }
        }

        if (isBaseStone(state) && chance(tool, "stone_mineral_byproduct", player)) {
            Item dust = randomMetalCoreDust(player.level());
            if (dust != null) original.add(new ItemStack(dust));
        }

        if (value(tool, "auto_smelt") > 0.0D) {
            smeltDrops(original, player.level());
        }
        return original;
    }

    private static void smeltDrops(List<ItemStack> drops, Level level) {
        List<ItemStack> smelted = new ArrayList<>();
        for (ItemStack drop : drops) {
            if (drop.isEmpty()) continue;
            var recipe = level.getRecipeManager().getRecipeFor(
                    RecipeType.SMELTING, new SimpleContainer(drop.copyWithCount(1)), level);
            if (recipe.isEmpty()) {
                smelted.add(drop.copy());
                continue;
            }
            ItemStack result = recipe.get().value().getResultItem(level.registryAccess()).copy();
            if (result.isEmpty()) {
                smelted.add(drop.copy());
                continue;
            }
            int remaining = result.getCount() * drop.getCount();
            while (remaining > 0) {
                ItemStack output = result.copy();
                int count = Math.min(output.getMaxStackSize(), remaining);
                output.setCount(count);
                smelted.add(output);
                remaining -= count;
            }
        }
        drops.clear();
        drops.addAll(smelted);
    }

    private static boolean hasSilkTouch(ItemStack tool) {
        return EnchantmentHelper.getItemEnchantmentLevel(Enchantments.SILK_TOUCH, tool) > 0;
    }

    private static boolean chance(ItemStack tool, String effect, Player player) {
        double percent = Math.max(0.0D, Math.min(100.0D, value(tool, effect)));
        return percent > 0.0D && player.getRandom().nextFloat() < percent / 100.0D;
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("pickaxe")
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }

    private static boolean isOreBlock(BlockState state) {
        return blockPath(state).endsWith("_ore");
    }

    private static boolean isBaseStone(BlockState state) {
        return state.is(BlockTags.BASE_STONE_OVERWORLD) || state.is(BlockTags.BASE_STONE_NETHER);
    }

    private static boolean isMetalCoreOre(BlockState state) {
        ResourceLocation key = ForgeRegistries.BLOCKS.getKey(state.getBlock());
        return key != null && key.getNamespace().equals(MetalCore.MOD_ID) && key.getPath().endsWith("_ore");
    }

    private static boolean hasRawMetalChunk(List<ItemStack> drops) {
        return drops.stream().anyMatch(ArconPickaxeEnchantments::isRawMetalChunk);
    }

    private static boolean hasMineralDust(List<ItemStack> drops) {
        return drops.stream().anyMatch(ArconPickaxeEnchantments::isMetalCoreDust);
    }

    private static boolean isRawMetalChunk(ItemStack stack) {
        ResourceLocation key = ForgeRegistries.ITEMS.getKey(stack.getItem());
        return key != null && key.getNamespace().equals(MetalCore.MOD_ID)
                && key.getPath().startsWith("raw_") && key.getPath().endsWith("_chunk");
    }

    private static boolean isMetalCoreDust(ItemStack stack) {
        ResourceLocation key = ForgeRegistries.ITEMS.getKey(stack.getItem());
        return key != null && key.getNamespace().equals(MetalCore.MOD_ID)
                && key.getPath().endsWith("_dust");
    }

    private static String blockPath(BlockState state) {
        ResourceLocation key = ForgeRegistries.BLOCKS.getKey(state.getBlock());
        return key == null ? "" : key.getPath();
    }

    private static Item randomMetalCoreDust(Level level) {
        List<Item> dusts = ForgeRegistries.ITEMS.getValues().stream()
                .filter(item -> {
                    ResourceLocation key = ForgeRegistries.ITEMS.getKey(item);
                    return key != null && key.getNamespace().equals(MetalCore.MOD_ID)
                            && key.getPath().endsWith("_dust");
                })
                .sorted(Comparator.comparing(item -> ForgeRegistries.ITEMS.getKey(item).toString()))
                .toList();
        return dusts.isEmpty() ? null : dusts.get(level.random.nextInt(dusts.size()));
    }
}
