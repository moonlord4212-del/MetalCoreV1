package com.metalcore;

import java.util.List;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShearsItem;
import net.minecraft.world.item.FishingRodItem;
import net.minecraft.world.item.ShieldItem;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.TridentItem;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentCategory;
import net.minecraftforge.registries.ForgeRegistries;

/** Data-driven Arcon enchantment. The catalogue is the single source for names, categories and level curves. */
public final class ArconEnchantment extends Enchantment {
    public record Spec(String id, String ru, String en, String category, String effect,
                       List<Double> values, int maxLevel, boolean negative) {
        public double value(int level) {
            if (values.isEmpty()) return 0.0D;
            return values.get(Math.max(0, Math.min(values.size() - 1, level - 1)));
        }
    }

    private final Spec spec;

    public ArconEnchantment(Spec spec) {
        super(Rarity.COMMON, EnchantmentCategory.BREAKABLE, EquipmentSlot.values());
        this.spec = spec;
    }

    public Spec spec() { return spec; }

    @Override public int getMaxLevel() { return spec.maxLevel(); }

    // Low, overlapping cost bands allow level X to be rolled by a fully powered table.
    @Override public int getMinCost(int level) { return 1 + Math.max(0, level - 1) * 2; }
    @Override public int getMaxCost(int level) { return getMinCost(level) + 15; }

    @Override public boolean isTreasureOnly() { return false; }
    @Override public boolean isCurse() { return spec.negative(); }

    @Override
    public boolean canEnchant(ItemStack stack) {
        if (stack.isEmpty()) return false;
        return switch (spec.category()) {
            case "armor" -> stack.getItem() instanceof ArmorItem;
            case "shield" -> stack.getItem() instanceof ShieldItem;
            case "bow" -> stack.getItem() instanceof BowItem;
            case "ranged" -> stack.getItem() instanceof BowItem || stack.getItem() instanceof CrossbowItem;
            case "crossbow" -> stack.getItem() instanceof CrossbowItem;
            case "melee" -> stack.getItem() instanceof SwordItem || stack.getItem() instanceof AxeItem || stack.getItem() instanceof TridentItem;
            case "pickaxe" -> stack.getItem() instanceof PickaxeItem;
            case "axe" -> stack.getItem() instanceof AxeItem;
            case "shovel" -> stack.getItem() instanceof ShovelItem;
            case "hoe" -> stack.getItem() instanceof HoeItem;
            case "shears" -> stack.getItem() instanceof ShearsItem;
            case "fishing_rod" -> stack.getItem() instanceof FishingRodItem;
            default -> false;
        };
    }

    /**
     * Forge calls this method while collecting enchanting-table offers.
     * Keep table eligibility identical to the explicit Arcon item-category allowlist;
     * BREAKABLE alone is intentionally not treated as permission for every durable item.
     */
    @Override
    public boolean canApplyAtEnchantingTable(ItemStack stack) {
        return canEnchant(stack);
    }

    @Override
    protected boolean checkCompatibility(Enchantment other) {
        String otherId = ForgeRegistries.ENCHANTMENTS.getKey(other) == null
                ? "" : ForgeRegistries.ENCHANTMENTS.getKey(other).getPath();
        boolean silkSmelterPair = (spec.id().equals("smelter") && otherId.equals("silk_touch"))
                || (spec.id().equals("silk_touch") && otherId.equals("smelter"));
        return !silkSmelterPair;
    }

    @Override
    public float getDamageBonus(int level, MobType type) {
        String effect = spec.effect();
        if (effect.equals("damage_bonus") || effect.equals("damage_penalty")) {
            double value = spec.value(level);
            return (float) (effect.equals("damage_penalty") ? -value : value);
        }
        return 0.0F;
    }

    @Override
    public int getDamageProtection(int level, DamageSource source) {
        // Percentage-based armor stacking is handled once in LivingHurtEvent.
        return 0;
    }

    @Override
    public void doPostAttack(LivingEntity user, net.minecraft.world.entity.Entity target, int level) {
        ArconEnchantmentEvents.applyPostAttack(this, user, target, level);
    }

    @Override
    public void doPostHurt(LivingEntity user, net.minecraft.world.entity.Entity attacker, int level) {
        ArconEnchantmentEvents.applyPostHurt(this, user, attacker, level);
    }
}
