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
        // Expose recipes to the vanilla recipe book without making them craftable at a crafting table.
        return container instanceof PressBlockEntity.PressInputContainer
                && getConsumptionPlan(container) != null;
    }

    /**
     * Returns the number of items to consume from each input slot, or null when
     * the 3x3 input inventory cannot satisfy this shapeless recipe.
     *
     * Each recipe ingredient is one item, but a stack may supply several
     * ingredients. This lets players put (for example) all nine ingots into
     * one slot instead of manually splitting them across the grid.
     */
    public int[] getConsumptionPlan(CraftingContainer container) {
        List<ItemStack> unitStacks = new ArrayList<>();
        List<Integer> sourceSlots = new ArrayList<>();
        int required = ingredients.size();

        for (int slot = 0; slot < container.getContainerSize(); slot++) {
            ItemStack stack = container.getItem(slot);
            if (stack.isEmpty()) continue;
            int copies = Math.min(stack.getCount(), required);
            for (int copy = 0; copy < copies; copy++) {
                unitStacks.add(stack);
                sourceSlots.add(slot);
            }
        }
        if (unitStacks.size() < required) return null;

        int[] ingredientForUnit = new int[unitStacks.size()];
        Arrays.fill(ingredientForUnit, -1);
        for (int ingredientIndex = 0; ingredientIndex < required; ingredientIndex++) {
            boolean[] visitedUnits = new boolean[unitStacks.size()];
            if (!matchIngredient(ingredientIndex, unitStacks, ingredientForUnit, visitedUnits)) {
                return null;
            }
        }

        int[] consumption = new int[container.getContainerSize()];
        for (int unit = 0; unit < ingredientForUnit.length; unit++) {
            if (ingredientForUnit[unit] >= 0) {
                consumption[sourceSlots.get(unit)]++;
            }
        }

        // Occupied slots may contain extra items of a recipe ingredient;
        // incompatible items must never be silently ignored by the machine.
        for (int slot = 0; slot < container.getContainerSize(); slot++) {
            ItemStack stack = container.getItem(slot);
            if (stack.isEmpty()) continue;
            boolean compatible = false;
            for (Ingredient ingredient : ingredients) {
                if (ingredient.test(stack)) {
                    compatible = true;
                    break;
                }
            }
            if (!compatible) return null;
        }
        return consumption;
    }

    private boolean matchIngredient(int ingredientIndex, List<ItemStack> unitStacks,
                                    int[] ingredientForUnit, boolean[] visitedUnits) {
        Ingredient ingredient = ingredients.get(ingredientIndex);
        for (int unit = 0; unit < unitStacks.size(); unit++) {
            if (visitedUnits[unit] || !ingredient.test(unitStacks.get(unit))) continue;
            visitedUnits[unit] = true;
            if (ingredientForUnit[unit] == -1
                    || matchIngredient(ingredientForUnit[unit], unitStacks, ingredientForUnit, visitedUnits)) {
                ingredientForUnit[unit] = ingredientIndex;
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
        return RecipeType.CRAFTING;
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
