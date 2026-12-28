package com.metalcore;
import java.util.ArrayList;
import java.util.List;
import com.metalcore.energy.EnergyNetworkManager;
import com.metalcore.energy.IEnergyNetworkConsumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.CraftingContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.items.ItemStackHandler;
import java.util.concurrent.atomic.AtomicLong;
public final class PressBlockEntity extends BlockEntity implements net.minecraft.world.MenuProvider, IEnergyNetworkConsumer {
    public static final int ENERGY_CAPACITY = 1680, ENERGY_PER_TICK = 7, ENERGY_INPUT_PER_TICK = 7, PROCESSING_TICKS = 240;
    private static final int PRESS_LOGIC_VERSION = 1;
    private static final AtomicLong RECIPE_RELOAD_GENERATION = new AtomicLong();

    public static void invalidateAllRecipeCaches() {
        RECIPE_RELOAD_GENERATION.incrementAndGet();
    }
    private static final int INPUT_SLOTS = 9, OUTPUT_SLOT = 9;
    private final ItemStackHandler inventory = new ItemStackHandler(10) {
        @Override public boolean isItemValid(int slot, ItemStack stack) {
            if (slot == OUTPUT_SLOT) return false;
            String path = net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
            return path.endsWith("_ingot") || path.endsWith("_plate") || path.endsWith("_alloy");
        }
        @Override protected void onContentsChanged(int slot) {
            if (slot < INPUT_SLOTS) invalidateRecipeCache();
            setChanged();
        }
    };
    private final ContainerData data = new ContainerData() {
        @Override public int get(int index) { return index == 0 ? energyStored : index == 1 ? progress : 0; }
        @Override public void set(int index, int value) {
            if (index == 0) energyStored = Math.max(0, Math.min(ENERGY_CAPACITY, value));
            if (index == 1) progress = Math.max(0, Math.min(PROCESSING_TICKS, value));
        }
        @Override public int getCount() { return 2; }
    };
    private int energyStored, progress;
    private ResourceLocation activeRecipe;
    private RecipeManager cachedRecipeManager;
    private long cachedRecipeReloadGeneration = -1L;
    private boolean recipeCacheResolved;
    private PressRecipe cachedRecipe;
    private int[] cachedConsumptionPlan;
    private ItemStack cachedResult = ItemStack.EMPTY;
    public PressBlockEntity(BlockPos pos, BlockState state) { super(ModBlockEntities.PRESS.get(), pos, state); }
    public static void serverTick(Level level, BlockPos pos, BlockState state, PressBlockEntity press) {
        if (level.isClientSide) return;
        press.pullRearEnergy();

        press.refreshRecipeCache(level);
        PressRecipe recipe = press.cachedRecipe;
        if (recipe == null) {
            press.progress = 0;
            press.activeRecipe = null;
            press.setLit(false);
            press.setChanged();
            return;
        }

        int[] consumptionPlan = press.cachedConsumptionPlan;
        if (consumptionPlan == null) {
            press.progress = 0;
            press.activeRecipe = null;
            press.setLit(false);
            press.setChanged();
            return;
        }

        if (!recipe.getId().equals(press.activeRecipe)) {
            press.activeRecipe = recipe.getId();
            press.progress = 0;
        }

        ItemStack result = press.cachedResult;
        if (!press.canAcceptOutput(result)) {
            press.setLit(false);
            press.setChanged();
            return;
        }

        if (press.energyStored < ENERGY_PER_TICK) {
            press.setLit(false);
            press.setChanged();
            return;
        }

        press.energyStored -= ENERGY_PER_TICK;
        press.progress++;
        press.setLit(true);
        if (press.progress >= PROCESSING_TICKS) {
            press.consumeItems(consumptionPlan);
            press.insertOutput(result);
            press.progress = 0;
            press.activeRecipe = null;
            press.setLit(false);
        }
        press.setChanged();
    }
    private void refreshRecipeCache(Level level) {
        RecipeManager recipeManager = level.getRecipeManager();
        long reloadGeneration = RECIPE_RELOAD_GENERATION.get();
        if (recipeCacheResolved
                && (cachedRecipeManager != recipeManager
                || cachedRecipeReloadGeneration != reloadGeneration)) {
            invalidateRecipeCache();
        }
        if (recipeCacheResolved) return;

        CraftingContainer inputs = createInputContainer();
        cachedRecipe = recipeManager.getRecipesFor(RecipeType.CRAFTING, inputs, level).stream()
                .filter(PressRecipe.class::isInstance)
                .map(PressRecipe.class::cast)
                .findFirst().orElse(null);
        cachedConsumptionPlan = cachedRecipe == null ? null : cachedRecipe.getConsumptionPlan(inputs);
        cachedResult = cachedRecipe == null
                ? ItemStack.EMPTY
                : cachedRecipe.assemble(inputs, level.registryAccess()).copy();
        cachedRecipeManager = recipeManager;
        cachedRecipeReloadGeneration = reloadGeneration;
        // A null recipe is also cached; the reload generation invalidates this negative result.
        recipeCacheResolved = true;
    }

    private void invalidateRecipeCache() {
        recipeCacheResolved = false;
        cachedRecipeManager = null;
        cachedRecipeReloadGeneration = -1L;
        cachedRecipe = null;
        cachedConsumptionPlan = null;
        cachedResult = ItemStack.EMPTY;
    }

    private void setLit(boolean lit) {
        if (level == null || level.isClientSide || !getBlockState().hasProperty(PressBlock.LIT)) return;
        BlockState current = getBlockState();
        if (current.getValue(PressBlock.LIT) != lit) {
            level.setBlock(worldPosition, current.setValue(PressBlock.LIT, lit), 3);
        }
    }
    private void pullRearEnergy() {
        if (level == null || !getBlockState().hasProperty(PressBlock.FACING)) return;
        Direction front = getBlockState().getValue(PressBlock.FACING), rear = front.getOpposite();
        BlockPos cablePos = worldPosition.relative(rear);
        if (!level.getBlockState(cablePos).is(ModBlocks.ENERGY_CABLE.get()) || energyStored >= ENERGY_CAPACITY) return;
        int maxInput = Math.min(ENERGY_INPUT_PER_TICK, ENERGY_CAPACITY - energyStored);
        int amount = EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput);
        if (amount > 0) {
            energyStored = Math.min(ENERGY_CAPACITY, energyStored + amount);
            setChanged();
        }
    }
    public static final class PressInputContainer extends SimpleContainer implements CraftingContainer {
        public PressInputContainer() { super(INPUT_SLOTS); }
        @Override public int getWidth() { return 3; }
        @Override public int getHeight() { return 3; }
        @Override public List<ItemStack> getItems() {
            List<ItemStack> items = new ArrayList<>(getContainerSize());
            for (int slot = 0; slot < getContainerSize(); slot++) {
                items.add(getItem(slot));
            }
            return items;
        }
    }
    private CraftingContainer createInputContainer() {
        // Machine ticks have no player-owned menu; use a standalone 3x3 container.
        CraftingContainer container = new PressInputContainer();
        for (int i = 0; i < INPUT_SLOTS; i++) {
            container.setItem(i, inventory.getStackInSlot(i).copy());
        }
        return container;
    }
    private boolean canAcceptOutput(ItemStack result) {
        ItemStack out=inventory.getStackInSlot(OUTPUT_SLOT);
        return out.isEmpty() || (ItemStack.isSameItemSameTags(out,result)
                && out.getCount()+result.getCount()<=Math.min(out.getMaxStackSize(),inventory.getSlotLimit(OUTPUT_SLOT)));
    }
    private void insertOutput(ItemStack result) {
        ItemStack out=inventory.getStackInSlot(OUTPUT_SLOT);
        if(out.isEmpty()) inventory.setStackInSlot(OUTPUT_SLOT,result.copy());
        else { ItemStack merged=out.copy(); merged.grow(result.getCount()); inventory.setStackInSlot(OUTPUT_SLOT,merged); }
    }
    private void consumeItems(int[] consumptionPlan) {
        for (int i = 0; i < INPUT_SLOTS; i++) {
            int amount = consumptionPlan[i];
            if (amount > 0) inventory.extractItem(i, amount, false);
        }
    }
    public ItemStackHandler getInventory(){return inventory;}
    public ContainerData getContainerData(){return data;}
    @Override public int getEnergyStored(){return energyStored;}
    @Override public int getEnergyCapacity(){return ENERGY_CAPACITY;}
    @Override public int getEnergyInputPerTick(){return ENERGY_INPUT_PER_TICK;}
    public boolean isConnectedAtRear(BlockPos cablePos) {
        if (level == null || !getBlockState().hasProperty(PressBlock.FACING)) return false;
        Direction rear = getBlockState().getValue(PressBlock.FACING).getOpposite();
        return worldPosition.relative(rear).equals(cablePos)
                && level.getBlockState(cablePos).is(ModBlocks.ENERGY_CABLE.get());
    }
    public int getProgress(){return progress;}
    public SimpleContainer getInventoryForDrops(){
        SimpleContainer c=new SimpleContainer(inventory.getSlots());
        for(int i=0;i<inventory.getSlots();i++) c.setItem(i,inventory.getStackInSlot(i).copy());
        return c;
    }
    @Override public Component getDisplayName(){return Component.translatable("block.metalcore.press");}
    @Override public AbstractContainerMenu createMenu(int id,Inventory inv,Player player){return new PressMenu(id,inv,this);}
    @Override protected void saveAdditional(CompoundTag tag){
        super.saveAdditional(tag);
        tag.putInt("PressLogicVersion", PRESS_LOGIC_VERSION);
        tag.put("Inventory",inventory.serializeNBT());
        tag.putInt("EnergyStored",energyStored);
        tag.putInt("Progress",progress);
        if(activeRecipe!=null) tag.putString("ActiveRecipe",activeRecipe.toString());
    }
    @Override public void load(CompoundTag tag){
        super.load(tag);
        int logicVersion = tag.contains("PressLogicVersion") ? tag.getInt("PressLogicVersion") : 0;
        if (logicVersion < 0 || logicVersion > PRESS_LOGIC_VERSION) {
            throw new IllegalStateException("Unsupported press save logic version: " + logicVersion);
        }
        // Version 0 is the legacy unversioned format; its persisted field layout matches version 1.
        if(tag.contains("Inventory")) inventory.deserializeNBT(tag.getCompound("Inventory"));
        energyStored=Math.max(0,Math.min(ENERGY_CAPACITY,tag.getInt("EnergyStored")));
        progress=Math.max(0,Math.min(PROCESSING_TICKS,tag.getInt("Progress")));
        activeRecipe=tag.contains("ActiveRecipe")?ResourceLocation.tryParse(tag.getString("ActiveRecipe")):null;
        invalidateRecipeCache();
    }
}
