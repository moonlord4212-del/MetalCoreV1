package com.metalcore.compat.jei;

import com.metalcore.MetalCore;
import com.metalcore.ModBlocks;
import com.metalcore.PressRecipe;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;

public final class PressJeiCategory implements IRecipeCategory<PressRecipe> {
    public static final RecipeType<PressRecipe> TYPE =
            RecipeType.create(MetalCore.MOD_ID, "press", PressRecipe.class);

    private final IDrawable background;
    private final IDrawable icon;

    public PressJeiCategory(IGuiHelper guiHelper) {
        background = guiHelper.createBlankDrawable(144, 72);
        icon = guiHelper.createDrawableItemStack(new ItemStack(ModBlocks.get("press").get()));
    }

    @Override
    public RecipeType<PressRecipe> getRecipeType() {
        return TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable("block.metalcore.press");
    }

    @Override
    public IDrawable getBackground() {
        return background;
    }

    @Override
    public IDrawable getIcon() {
        return icon;
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, PressRecipe recipe, IFocusGroup focuses) {
        for (int index = 0; index < recipe.getIngredients().size(); index++) {
            Ingredient ingredient = recipe.getIngredients().get(index);
            int x = 8 + (index % 3) * 18;
            int y = 8 + (index / 3) * 18;
            builder.addSlot(RecipeIngredientRole.INPUT, x, y).addIngredients(ingredient);
        }
        builder.addSlot(RecipeIngredientRole.OUTPUT, 112, 26).addItemStack(recipe.getResult());
    }
}
