package com.metalcore;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonSyntaxException;
import net.minecraft.core.NonNullList;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.GsonHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraftforge.common.crafting.CraftingHelper;
import org.jetbrains.annotations.Nullable;

public final class PressRecipeSerializer implements RecipeSerializer<PressRecipe> {
    @Override
    public PressRecipe fromJson(ResourceLocation recipeId, JsonObject json) {
        JsonArray ingredientJson = GsonHelper.getAsJsonArray(json, "ingredients");
        if (ingredientJson.size() < 1 || ingredientJson.size() > 9) {
            throw new JsonSyntaxException("Press recipes must contain between 1 and 9 ingredients");
        }

        NonNullList<Ingredient> ingredients = NonNullList.withSize(ingredientJson.size(), Ingredient.EMPTY);
        for (int index = 0; index < ingredientJson.size(); index++) {
            JsonElement element = ingredientJson.get(index);
            ingredients.set(index, Ingredient.fromJson(element));
        }

        ItemStack result = CraftingHelper.getItemStack(GsonHelper.getAsJsonObject(json, "result"), true);
        if (result.isEmpty()) throw new JsonSyntaxException("Press recipe result cannot be empty");
        return new PressRecipe(recipeId, ingredients, result);
    }

    @Override
    @Nullable
    public PressRecipe fromNetwork(ResourceLocation recipeId, FriendlyByteBuf buffer) {
        int ingredientCount = buffer.readVarInt();
        if (ingredientCount < 1 || ingredientCount > 9) return null;
        NonNullList<Ingredient> ingredients = NonNullList.withSize(ingredientCount, Ingredient.EMPTY);
        for (int index = 0; index < ingredientCount; index++) {
            ingredients.set(index, Ingredient.fromNetwork(buffer));
        }
        ItemStack result = buffer.readItem();
        if (result.isEmpty()) return null;
        return new PressRecipe(recipeId, ingredients, result);
    }

    @Override
    public void toNetwork(FriendlyByteBuf buffer, PressRecipe recipe) {
        NonNullList<Ingredient> ingredients = recipe.getIngredients();
        buffer.writeVarInt(ingredients.size());
        for (Ingredient ingredient : ingredients) {
            CraftingHelper.write(buffer, ingredient);
        }
        buffer.writeItem(recipe.getResult());
    }
}
