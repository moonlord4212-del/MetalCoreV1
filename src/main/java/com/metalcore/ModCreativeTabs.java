package com.metalcore;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.EnchantedBookItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentInstance;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

public final class ModCreativeTabs {
    public static final DeferredRegister<CreativeModeTab> CREATIVE_TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MetalCore.MOD_ID);

    // Keep the requested order explicit: each tab is positioned before its successor.
    public static final RegistryObject<CreativeModeTab> ORES = CREATIVE_TABS.register("ores", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "ingots"))
            .title(Component.translatable("itemGroup.metalcore.ores"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_ore").get()))
            .displayItems((p, o) -> {
                for (GeneratedCatalog.Ore ore : GeneratedCatalog.ORES) o.accept(ModItems.get(ore.blockId()).get());
                for (String m : GeneratedCatalog.METALS) {
                    if (!java.util.Set.of("iron", "copper", "gold").contains(m)) {
                        o.accept(ModItems.get("raw_" + m + "_chunk").get());
                    }
                }
            }).build());

    public static final RegistryObject<CreativeModeTab> INGOTS = CREATIVE_TABS.register("ingots", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "dust"))
            .title(Component.translatable("itemGroup.metalcore.ingots"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_ingot").get()))
            .displayItems((p, o) -> {
                // Keep all ingots together, followed by all nuggets; plates remain outside this tab.
                for (String m : GeneratedCatalog.METALS) { if (!java.util.Set.of("iron", "copper", "gold").contains(m)) o.accept(ModItems.get(m + "_ingot").get()); }
                for (String m : GeneratedCatalog.METALS) {
                    if (!java.util.Set.of("iron", "copper", "gold").contains(m)) {
                        o.accept(ModItems.get(m + "_nugget").get());
                    }
                }
            }).build());

    public static final RegistryObject<CreativeModeTab> DUST = CREATIVE_TABS.register("dust", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "crystals"))
            .title(Component.translatable("itemGroup.metalcore.dust"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METAL_DUSTS.get(0) + "_dust").get()))
            .displayItems((p, o) -> {
                GeneratedCatalog.METAL_DUSTS.forEach(id -> o.accept(ModItems.get(id + "_dust").get()));
                GeneratedCatalog.MINERAL_DUSTS.forEach(id -> o.accept(ModItems.get(id + "_dust").get()));
            }).build());

    public static final RegistryObject<CreativeModeTab> CRYSTALS = CREATIVE_TABS.register("crystals", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "blocks"))
            .title(Component.translatable("itemGroup.metalcore.crystals"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.CRYSTALS.get(0) + "_crystal").get()))
            .displayItems((p, o) -> GeneratedCatalog.CRYSTALS.forEach(id -> o.accept(ModItems.get(id + "_crystal").get()))).build());

    public static final RegistryObject<CreativeModeTab> BLOCKS = CREATIVE_TABS.register("blocks", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "alloys"))
            .title(Component.translatable("itemGroup.metalcore.blocks"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_block").get()))
            .displayItems((p, o) -> GeneratedCatalog.METALS.stream()
                    .filter(id -> !java.util.Set.of("iron", "copper", "gold").contains(id))
                    .forEach(id -> o.accept(ModItems.get(id + "_block").get()))).build());

    public static final RegistryObject<CreativeModeTab> ALLOYS = CREATIVE_TABS.register("alloys", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "melee_weapons"))
            .title(Component.translatable("itemGroup.metalcore.alloys"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.ALLOYS.get(0) + "_alloy").get()))
            .displayItems((p, o) -> GeneratedCatalog.ALLOYS.forEach(id -> { o.accept(ModItems.get(id + "_alloy").get()); o.accept(ModItems.get(id + "_alloy_plate").get()); })).build());

    public static final RegistryObject<CreativeModeTab> MELEE_WEAPONS = CREATIVE_TABS.register("melee_weapons", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "ranged_weapons"))
            .title(Component.translatable("itemGroup.metalcore.melee_weapons"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_sword").get()))
            .displayItems((p, o) -> GeneratedCatalog.METALS.forEach(m -> o.accept(ModItems.get(m + "_sword").get())))
            .build());

    public static final RegistryObject<CreativeModeTab> RANGED_WEAPONS = CREATIVE_TABS.register("ranged_weapons", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "tools"))
            .title(Component.translatable("itemGroup.metalcore.ranged_weapons"))
            .icon(() -> new ItemStack(ModItems.get("ak47").get()))
            .displayItems((p, o) -> {
                // Existing vanilla ranged weapons and the registered Arcon AK-47 share one category.
                o.accept(Items.BOW);
                o.accept(Items.CROSSBOW);
                o.accept(ModItems.get("ak47").get());
                for (String category : java.util.List.of("pistol", "smg", "rifle", "sniper", "shotgun", "chemical", "machinegun")) {
                    o.accept(ModItems.get(category + "_blueprint").get());
                }
            })
            .build());

    public static final RegistryObject<CreativeModeTab> TOOLS = CREATIVE_TABS.register("tools", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "armor"))
            .title(Component.translatable("itemGroup.metalcore.tools"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_pickaxe").get()))
            .displayItems((p, o) -> {
                for (String m : GeneratedCatalog.METALS) {
                    for (String part : java.util.List.of("pickaxe", "axe", "shovel", "hoe")) {
                        o.accept(ModItems.get(m + "_" + part).get());
                    }
                }
            }).build());

    public static final RegistryObject<CreativeModeTab> ARMOR = CREATIVE_TABS.register("armor", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "ammunition"))
            .title(Component.translatable("itemGroup.metalcore.armor"))
            .icon(() -> new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_helmet").get()))
            .displayItems((p, o) -> {
                for (String m : GeneratedCatalog.METALS) {
                    for (String part : java.util.List.of("helmet", "chestplate", "leggings", "boots")) {
                        o.accept(ModItems.get(m + "_" + part).get());
                    }
                }
            }).build());

    public static final RegistryObject<CreativeModeTab> AMMUNITION = CREATIVE_TABS.register("ammunition", () -> CreativeModeTab.builder()
            .withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "enchantment_books"))
            .title(Component.translatable("itemGroup.metalcore.ammunition"))
            .icon(() -> new ItemStack(ModItems.get("bolt").get()))
            .displayItems((p, o) -> {
                // One unified ammunition category: vanilla arrows plus the existing Arcon bolt.
                o.accept(Items.ARROW);
                o.accept(Items.SPECTRAL_ARROW);
                o.accept(Items.TIPPED_ARROW);
                o.accept(ModItems.get("bolt").get());
                // Future registered bullets and ammunition types belong in this same tab.
            })
            .build());

    // One tab, with positive books first and negative books last. Each enchantment
    // is represented by a level-I book and a max-level book for direct testing/use.
    private static final java.util.List<String> ENCHANTMENT_CATEGORY_ORDER = java.util.List.of(
            "armor", "shield", "melee",
            "pickaxe", "axe", "shovel", "hoe", "shears", "fishing_rod");

    public static final RegistryObject<CreativeModeTab> ENCHANTMENT_BOOKS = CREATIVE_TABS.register("enchantment_books", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.enchantment_books"))
            .icon(() -> enchantedBook((net.minecraft.world.item.enchantment.Enchantment) ModEnchantments.ALL.get(0).get(), 1))
            .displayItems((p, o) -> {
                java.util.List<ArconEnchantment> ordered = ModEnchantments.ALL.stream()
                        .map(holder -> (ArconEnchantment) holder.get())
                        .sorted(java.util.Comparator
                                .comparing(ArconEnchantment::spec, java.util.Comparator.comparing(ArconEnchantment.Spec::negative))
                                .thenComparingInt(enchantment -> ENCHANTMENT_CATEGORY_ORDER.indexOf(enchantment.spec().category()))
                                .thenComparing(enchantment -> enchantment.spec().ru()))
                        .toList();
                for (ArconEnchantment enchantment : ordered) {
                    o.accept(enchantedBook(enchantment, 1));
                    if (enchantment.getMaxLevel() > 1) {
                        o.accept(enchantedBook(enchantment, enchantment.getMaxLevel()));
                    }
                }
            })
            .build());

    private static ItemStack enchantedBook(net.minecraft.world.item.enchantment.Enchantment enchantment, int level) {
        ItemStack stack = new ItemStack(Items.ENCHANTED_BOOK);
        EnchantedBookItem.addEnchantment(stack, new EnchantmentInstance(enchantment, level));
        return stack;
    }

    // New industrial categories are deliberately appended after the existing twelve tabs.
    public static final RegistryObject<CreativeModeTab> INDUSTRIAL_BLOCKS = CREATIVE_TABS.register("industrial_blocks", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.industrial_blocks"))
            .icon(() -> new ItemStack(ModItems.get("coal_generator").get()))
            .displayItems((p, o) -> {
                o.accept(ModItems.get("coal_generator").get());
                o.accept(ModItems.get("press").get());
                o.accept(ModItems.get("crusher").get());
                o.accept(ModItems.get("weapon_station").get());
                o.accept(ModItems.get("metal_crafting_table").get());
                o.accept(ModItems.get("stone_pebble").get());
            })
            .build());

    public static final RegistryObject<CreativeModeTab> PIPES = CREATIVE_TABS.register("pipes", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.pipes"))
            .icon(() -> new ItemStack(ModItems.get("energy_cable").get()))
            .displayItems((p, o) -> {
                o.accept(ModItems.get("energy_cable").get());
                o.accept(ModItems.get("fluid_pipe").get());
                o.accept(ModItems.get("gas_pipe").get());
                o.accept(ModItems.get("item_pipe").get());
            })
            .build());

    public static void buildGenericContents(BuildCreativeModeTabContentsEvent event) {
        String tab = event.getTabKey().location().getPath();
        for (GeneratedContentCatalog.Item item : GeneratedContentCatalog.ITEMS) {
            if (item.creativeTab().equals(tab)) event.accept(ModItems.get(item.id()).get());
        }
        for (GeneratedContentCatalog.Block block : GeneratedContentCatalog.BLOCKS) {
            if (block.creativeTab().equals(tab)) event.accept(ModItems.get(block.id()).get());
        }
    }

    private ModCreativeTabs() {}
}
