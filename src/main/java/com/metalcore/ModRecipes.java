package com.metalcore;

import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModRecipes {
    public static final DeferredRegister<RecipeType<?>> RECIPE_TYPES =
            DeferredRegister.create(ForgeRegistries.RECIPE_TYPES, MetalCore.MOD_ID);
    public static final DeferredRegister<RecipeSerializer<?>> RECIPE_SERIALIZERS =
            DeferredRegister.create(ForgeRegistries.RECIPE_SERIALIZERS, MetalCore.MOD_ID);

    public static final RegistryObject<RecipeType<PressRecipe>> PRESS =
            RECIPE_TYPES.register("press", () -> new RecipeType<PressRecipe>() {});
    public static final RegistryObject<RecipeSerializer<PressRecipe>> PRESS_SERIALIZER =
            RECIPE_SERIALIZERS.register("press", PressRecipeSerializer::new);

    private ModRecipes() {}
}
