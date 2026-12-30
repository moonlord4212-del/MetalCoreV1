package com.metalcore;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Supplier;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;
public final class ModItems {
 public static final DeferredRegister<Item> ITEMS=DeferredRegister.create(ForgeRegistries.ITEMS,MetalCore.MOD_ID);
 private static final Map<String,RegistryObject<Item>> BY_ID=new LinkedHashMap<>();
 static {
  register("bolt",()->new BoltItem(new Item.Properties()));
  register("stone_pebble");
  register("ak47",()->new Item(new Item.Properties().stacksTo(1)));
  for (String category : java.util.List.of("pistol", "smg", "rifle", "sniper", "shotgun", "chemical", "machinegun")) {
   register(category + "_blueprint", () -> new Item(new Item.Properties().stacksTo(1)));
  }
  for(String m:GeneratedCatalog.METALS){
   boolean vanillaBase = GeneratedCatalog.VANILLA_BASE_METALS.contains(m);
   if (!vanillaBase) { register("raw_"+m+"_chunk"); register(m+"_ingot"); register(m+"_nugget"); }
   register(m+"_plate");
   ArmorMaterial armor=MetalEquipment.armor(m); Tier tier=MetalEquipment.tool(m);
   register(m+"_helmet",()->new ArmorItem(armor,ArmorItem.Type.HELMET,new Item.Properties()));
   register(m+"_chestplate",()->new ArmorItem(armor,ArmorItem.Type.CHESTPLATE,new Item.Properties()));
   register(m+"_leggings",()->new ArmorItem(armor,ArmorItem.Type.LEGGINGS,new Item.Properties()));
   register(m+"_boots",()->new ArmorItem(armor,ArmorItem.Type.BOOTS,new Item.Properties()));
   register(m+"_sword",()->new SwordItem(tier,3,-2.4F,new Item.Properties()));
   register(m+"_pickaxe",()->new PickaxeItem(tier,1,-2.8F,new Item.Properties()));
   register(m+"_axe",()->new AxeItem(tier,5.0F,-3.0F,new Item.Properties()));
   register(m+"_shovel",()->new ShovelItem(tier,1.5F,-3.0F,new Item.Properties()));
   register(m+"_hoe",()->new HoeItem(tier,-2,-1.0F,new Item.Properties()));
  }
  for(String m:GeneratedCatalog.METAL_DUSTS) register(m+"_dust");
  for(String m:GeneratedCatalog.MINERAL_DUSTS) register(m+"_dust");
  for(String m:GeneratedCatalog.CRYSTALS) register(m+"_crystal");
  for(String m:GeneratedCatalog.ALLOYS){ register(m+"_alloy"); register(m+"_alloy_plate"); }
  for(GeneratedContentCatalog.Item item:GeneratedContentCatalog.ITEMS) register(item.id());
 }
 static Ingredient repairIngredient(String metal){
  return switch(metal){
   case "iron" -> Ingredient.of(Items.IRON_INGOT);
   case "copper" -> Ingredient.of(Items.COPPER_INGOT);
   case "gold" -> Ingredient.of(Items.GOLD_INGOT);
   default -> Ingredient.of(get(metal + "_ingot").get());
  };
 }
 private static RegistryObject<Item> register(String id){
  return register(id,()->new Item(new Item.Properties()));
 }
 private static RegistryObject<Item> register(String id,Supplier<? extends Item> factory){
  RegistryObject<Item> item=ITEMS.register(id,factory); BY_ID.put(id,item); return item;
 }
 static RegistryObject<Item> registerBlockItem(String id,RegistryObject<? extends Block> block){
  RegistryObject<Item> item=ITEMS.register(id,()->new BlockItem(block.get(),new Item.Properties())); BY_ID.put(id,item); return item;
 }
 public static RegistryObject<Item> get(String id){
  RegistryObject<Item> item=BY_ID.get(id); if(item==null) throw new IllegalArgumentException("Unknown Arcon item: "+id); return item;
 }
 private ModItems(){}
}
