package com.metalcore;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;
public final class ModItems {
 public static final DeferredRegister<Item> ITEMS=DeferredRegister.create(ForgeRegistries.ITEMS,MetalCore.MOD_ID);
 private static final Map<String,RegistryObject<Item>> BY_ID=new LinkedHashMap<>();
 static {
  for(String m:GeneratedCatalog.METALS){register("raw_"+m+"_chunk");register(m+"_ingot");register(m+"_nugget");register(m+"_plate");}
  for(String m:GeneratedCatalog.METAL_DUSTS) register(m+"_dust");
  for(String m:GeneratedCatalog.MINERAL_DUSTS) register(m+"_dust");
  for(String m:GeneratedCatalog.CRYSTALS) register(m+"_crystal");
  for(String m:GeneratedCatalog.ALLOYS) register(m+"_alloy");
 }
 private static RegistryObject<Item> register(String id){
  RegistryObject<Item> item=ITEMS.register(id,()->new Item(new Item.Properties())); BY_ID.put(id,item); return item;
 }
 static RegistryObject<Item> registerBlockItem(String id,RegistryObject<? extends Block> block){
  RegistryObject<Item> item=ITEMS.register(id,()->new BlockItem(block.get(),new Item.Properties())); BY_ID.put(id,item); return item;
 }
 public static RegistryObject<Item> get(String id){
  RegistryObject<Item> item=BY_ID.get(id); if(item==null) throw new IllegalArgumentException("Unknown Arcon item: "+id); return item;
 }
 private ModItems(){}
}
