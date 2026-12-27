package com.metalcore;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import net.minecraft.core.NonNullList;
import net.minecraft.core.RegistryAccess;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.inventory.CraftingContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingBookCategory;
import net.minecraft.world.item.crafting.CraftingRecipe;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;

public final class PressRecipe implements CraftingRecipe {
    private final ResourceLocation id;
    private final NonNullList<Ingredient> ingredients;
    private final ItemStack result;

    public PressRecipe(ResourceLocation id, NonNullList<Ingredient> ingredients, ItemStack result) {
        this.id = id;
        this.ingredients = NonNullList.create();
        this.ingredients.addAll(ingredients);
        this.result = result.copy();
    }

    @Override
    public boolean matches(CraftingContainer container, Level level) {
        List<ItemStack> stacks = new ArrayList<>();
        for (int slot = 0; slot < container.getContainerSize(); slot++) {
            ItemStack stack = container.getItem(slot);
            if (!stack.isEmpty()) stacks.add(stack);
        }
        if (stacks.size() != ingredients.size()) return false;

        int[] ingredientForStack = new int[stacks.size()];
        Arrays.fill(ingredientForStack, -1);
        for (int ingredientIndex = 0; ingredientIndex < ingredients.size(); ingredientIndex++) {
            boolean[] visitedStacks = new boolean[stacks.size()];
            if (!matchIngredient(ingredientIndex, stacks, ingredientForStack, visitedStacks)) return false;
        }
        return true;
    }

    private boolean matchIngredient(int ingredientIndex, List<ItemStack> stacks,
                                    int[] ingredientForStack, boolean[] visitedStacks) {
        Ingredient ingredient = ingredients.get(ingredientIndex);
        for (int stackIndex = 0; stackIndex < stacks.size(); stackIndex++) {
            if (visitedStacks[stackIndex] || !ingredient.test(stacks.get(stackIndex))) continue;
            visitedStacks[stackIndex] = true;
            if (ingredientForStack[stackIndex] == -1
                    || matchIngredient(ingredientForStack[stackIndex], stacks, ingredientForStack, visitedStacks)) {
                ingredientForStack[stackIndex] = ingredientIndex;
                return true;
            }
        }
        return false;
    }

    @Override
    public ItemStack assemble(CraftingContainer container, RegistryAccess registryAccess) {
        return result.copy();
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return width * height <= 9 && width * height >= ingredients.size();
    }

    @Override
    public ItemStack getResultItem(RegistryAccess registryAccess) {
        return result.copy();
    }

    public ItemStack getResult() {
        return result.copy();
    }

    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> copy = NonNullList.create();
        copy.addAll(ingredients);
        return copy;
    }

    @Override
    public ResourceLocation getId() {
        return id;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.PRESS_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.PRESS.get();
    }

    @Override
    public CraftingBookCategory category() {
        return CraftingBookCategory.MISC;
    }

    @Override
    public ItemStack getToastSymbol() {
        return new ItemStack(ModBlocks.get("press").get());
    }

    @Override
    public boolean isSpecial() {
        return false;
    }

    @Override
    public String getGroup() {
        return "press";
    }
}
