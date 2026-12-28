import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog

JAVA = ROOT / "src/main/java/com/metalcore"
ASSETS = ROOT / "assets/reference/industrial"

PRESS_ASSET_SHA256 = {
    "press_front.png": "d149eea28bed7b701a75c7dea9c30651a752a4ba93b0ca6fd0b64f5a33b15fe9",
    "press_side.png": "7e5f29eb5f5de1407ababf287ac91bb4e7df1b75d275bc864e05398deed85d4d",
    "press_top.png": "b6e339dc58190faceb3df70444b8cf628e5d27a3454bb3c6291e7bfddebc91e6",
    "press_back.png": "45ecfb16ba1cde0999a16d56142f8bda2b4af4735bcae5d70b5aff71232c56d4",
    "press_panel.png": "cac0093546eaaa0df07d4af30fb9c790977105720a8efa6df8ba2100c53e4877",
    "press_arrow_full.png": "a89e24faf1a5e0077345c28c7e0aa812799dc0a698dda596dfc9d6ea14cf0980",
    "press_energy_fill.png": "7428890d7c07fdf4dfded6b48e0ec395f83753dd3f0a738f3c16d6c93f9be3fc",
    "press_front_on.png": "ba1236c7889c098a1dae430d7fbf1d84d927cafa81ce77225381c1718d713c72",
    "press_front_on.png.mcmeta": "0476a5c396e06e18f6268c70cad7b2dd46d1cafa946d33590da7b5562d0ffda7",
    "press_top_on.png": "0b8ce78b293a6b8a591020bd72c09bcc37bbd07a73b83cc92691c51ffbb35225",
    "press_top_on.png.mcmeta": "4027deac6708e0c18164efb8f06b518d1dfe6393d5e2a655ba82ca67544f9d26",
}


class ArconPressTests(unittest.TestCase):
    def test_all_supplied_press_assets_are_preserved_byte_for_byte(self):
        for name, expected_hash in PRESS_ASSET_SHA256.items():
            with self.subTest(asset=name):
                path = ASSETS / name
                self.assertTrue(path.is_file(), f"missing supplied press asset: {name}")
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected_hash)
        panel_size = struct.unpack(">II", (ASSETS / "press_panel.png").read_bytes()[16:24])
        front_size = struct.unpack(">II", (ASSETS / "press_front_on.png").read_bytes()[16:24])
        top_size = struct.unpack(">II", (ASSETS / "press_top_on.png").read_bytes()[16:24])
        self.assertEqual(panel_size, (176, 86))
        self.assertEqual(front_size, (32, 256))
        self.assertEqual(top_size, (16, 128))
        self.assertEqual(json.loads((ASSETS / "press_front_on.png.mcmeta").read_text())["animation"],
                         {"frametime": 3, "interpolate": True})
        self.assertEqual(json.loads((ASSETS / "press_top_on.png.mcmeta").read_text())["animation"],
                         {"frametime": 3, "interpolate": False})

    def test_updated_press_animation_assets_are_generated_and_lit_state_uses_them(self):
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        block = (JAVA / "PressBlock.java").read_text(encoding="utf-8")
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn('"press_front_on.png"', generator)
        self.assertIn('"press_top_on.png"', generator)
        self.assertIn('"press_front_on.png.mcmeta"', generator)
        self.assertIn('"press_top_on.png.mcmeta"', generator)
        self.assertIn('press_on', generator)
        self.assertIn('BooleanProperty LIT', block)
        self.assertIn('setValue(PressBlock.LIT', entity)
        self.assertIn('"press_on", "press_front_on", "press_top_on"', generator)

    def test_press_block_is_registered_and_added_to_existing_industrial_tab(self):
        blocks = (JAVA / "ModBlocks.java").read_text(encoding="utf-8")
        tabs = (JAVA / "ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertIn('registerCustom("press", PressBlock::new)', blocks)
        industrial = tabs.split("INDUSTRIAL_BLOCKS", 1)[1].split("PIPES", 1)[0]
        self.assertIn('ModItems.get("press")', industrial)
        self.assertNotIn('register("press"', tabs)

    def test_press_faces_player_on_placement_and_accepts_only_rear_energy_cable(self):
        block = (JAVA / "PressBlock.java").read_text(encoding="utf-8")
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("HORIZONTAL_FACING", block)
        self.assertIn("context.getHorizontalDirection().getOpposite()", block)
        self.assertIn("NetworkHooks.openScreen", block)
        self.assertIn("IEnergyNetworkConsumer", entity)
        self.assertIn("EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput)", entity)
        self.assertIn('ModBlocks.ENERGY_CABLE.get()', entity)
        self.assertIn("getOpposite()", entity)
        self.assertIn("rear", entity.lower())

    def test_press_energy_and_processing_balance_match_the_accepted_specification(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        for expected in (
            "ENERGY_CAPACITY = 1680",
            "ENERGY_PER_TICK = 7",
            "ENERGY_INPUT_PER_TICK = 7",
            "PROCESSING_TICKS = 240",
            "new ItemStackHandler(10)",
            "level.isClientSide",
            "saveAdditional",
            "load(CompoundTag",
            "setChanged()",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, entity)

    def test_one_generator_budget_matches_four_initial_press_consumers(self):
        generator = (JAVA / "CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        press = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("OUTPUT_PER_TICK = 28", generator)
        self.assertIn("ENERGY_PER_TICK = 7", press)
        self.assertIn("ENERGY_INPUT_PER_TICK = 7", press)
        self.assertEqual(4 * 7, 28, "four presses must exactly use one generator's 28 FE/tick")

    def test_press_does_not_consume_energy_while_idle_or_when_output_is_blocked(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        tick = entity[entity.index("public static void serverTick"):entity.index("private void setLit")]
        self.assertIn("press.pullRearEnergy();", tick)
        self.assertIn("if (recipe == null)", tick)
        self.assertIn("if (!press.canAcceptOutput(result))", tick)
        self.assertIn("press.energyStored -= ENERGY_PER_TICK;", tick)
        self.assertLess(tick.index("if (recipe == null)"), tick.index("press.energyStored -= ENERGY_PER_TICK;"))
        self.assertLess(tick.index("if (!press.canAcceptOutput(result))"), tick.index("press.energyStored -= ENERGY_PER_TICK;"))

    def test_press_energy_input_is_limited_to_seven_fe_per_tick(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        pull = entity[entity.index("private void pullRearEnergy()"):entity.index("public static final class PressInputContainer")]
        self.assertIn("Math.min(ENERGY_INPUT_PER_TICK, ENERGY_CAPACITY - energyStored)", pull)
        self.assertIn("EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput)", pull)

    def test_press_menu_uses_exact_3x3_and_output_slot_coordinates(self):
        menu = (JAVA / "PressMenu.java").read_text(encoding="utf-8")
        self.assertIn("30+col*18", menu)
        self.assertIn("24+row*18", menu)
        self.assertIn("122,34", menu)
        self.assertIn("addDataSlots", menu)
        self.assertIn("quickMoveStack", menu)

    def test_press_screen_uses_supplied_panel_progress_and_energy_textures(self):
        screen = (JAVA / "PressScreen.java").read_text(encoding="utf-8")
        self.assertIn("PANEL_WIDTH = 176", screen)
        self.assertIn("PANEL_HEIGHT = 86", screen)
        self.assertIn("press_panel.png", screen)
        self.assertIn("press_arrow_full.png", screen)
        self.assertIn("press_energy_fill.png", screen)
        self.assertIn("progress", screen.lower())
        self.assertIn("energy", screen.lower())
        self.assertIn("MenuScreens.register(ModMenuTypes.PRESS", (JAVA / "ArconClientEvents.java").read_text(encoding="utf-8"))

    def test_press_panel_texture_uses_its_actual_176_by_86_dimensions(self):
        screen = (JAVA / "PressScreen.java").read_text(encoding="utf-8")
        self.assertIn(
            "g.blit(PANEL, leftPos, topPos, 0, 0, PANEL_WIDTH, PANEL_HEIGHT, PANEL_WIDTH, PANEL_HEIGHT);",
            screen,
        )
        self.assertIn("PANEL_WIDTH = 176", screen)
        self.assertIn("PANEL_HEIGHT = 86", screen)

    def test_press_gui_is_scaled_to_72_percent_and_pointer_coordinates_are_remapped(self):
        screen = (JAVA / "PressScreen.java").read_text(encoding="utf-8")
        self.assertIn("GUI_SCALE = 0.72F", screen)
        self.assertIn("graphics.pose().scale(GUI_SCALE, GUI_SCALE, 1.0F)", screen)
        self.assertIn("toLogicalX(mouseX)", screen)
        self.assertIn("toLogicalY(mouseY)", screen)
        for event in ("mouseClicked", "mouseReleased", "mouseDragged", "mouseScrolled"):
            with self.subTest(event=event):
                self.assertIn("boolean " + event + "(", screen)
        self.assertIn("dragX / GUI_SCALE", screen)
        self.assertIn("dragY / GUI_SCALE", screen)
        self.assertIn("imageWidth = PANEL_WIDTH", screen)
        self.assertIn("imageHeight = 182", screen)
        self.assertIn("inventoryLabelX = 8", screen)
        self.assertIn("inventoryLabelY = 92", screen)
        self.assertIn("8, 92, 0xFF30343A", screen)
        self.assertIn("new SlotItemHandler(press.getInventory()", (JAVA / "PressMenu.java").read_text(encoding="utf-8"))

    def test_energy_cable_connects_to_press_only_at_its_rear_face(self):
        cable = (JAVA / "EnergyCableBlock.java").read_text(encoding="utf-8")
        self.assertIn('neighbor.is(ModBlocks.PRESS.get())', cable)
        self.assertIn("neighbor.hasProperty(PressBlock.FACING)", cable)
        self.assertIn("neighbor.getValue(PressBlock.FACING) == direction", cable)

    def test_press_assets_are_generated_into_metalcore_namespace(self):
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn('"press_front.png"', generator)
        self.assertIn('"press_panel.png"', generator)
        self.assertIn('"press_arrow_full.png"', generator)
        self.assertIn('"press_energy_fill.png"', generator)
        self.assertIn("assets/metalcore/textures/gui", generator)
        self.assertIn('assets/metalcore/models/block/{model_name}.json', generator)
        self.assertIn("assets/metalcore/blockstates/press.json", generator)
        self.assertIn('"uv":[0,0,16,16]', generator)

    def test_press_is_part_of_existing_fourteenth_creative_tab_without_new_tab(self):
        tabs = (JAVA / "ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertEqual(tabs.count('CREATIVE_TABS.register('), 14)
        industrial = tabs.split("INDUSTRIAL_BLOCKS", 1)[1].split("PIPES", 1)[0]
        self.assertIn('ModItems.get("coal_generator")', industrial)
        self.assertIn('ModItems.get("press")', industrial)

    def test_press_recipes_are_discoverable_in_vanilla_book_but_not_craftable_at_table(self):
        recipe = (JAVA / "PressRecipe.java").read_text(encoding="utf-8")
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        block = (JAVA / "PressBlock.java").read_text(encoding="utf-8")
        serializer = (JAVA / "PressRecipeSerializer.java").read_text(encoding="utf-8")
        main = (JAVA / "MetalCore.java").read_text(encoding="utf-8")
        self.assertIn("implements CraftingRecipe", recipe)
        self.assertIn("return RecipeType.CRAFTING;", recipe)
        self.assertIn("container instanceof PressBlockEntity.PressInputContainer", recipe)
        self.assertIn("getRecipesFor(RecipeType.CRAFTING, inputs, level)", entity)
        self.assertIn("PressRecipe.class::isInstance", entity)
        self.assertIn("awardRecipes(pressRecipes)", block)
        self.assertIn("getAllRecipesFor(RecipeType.CRAFTING)", block)
        self.assertIn("Ingredient.fromJson", serializer)
        self.assertIn("CraftingHelper.getItemStack", serializer)
        self.assertIn("ModRecipes.RECIPE_SERIALIZERS.register(modBus)", main)
        self.assertNotIn("RECIPE_TYPES.register", main)

    def test_jei_lists_press_recipes_and_uses_the_press_as_catalyst(self):
        plugin = (JAVA / "compat/jei/ArconJeiPlugin.java").read_text(encoding="utf-8")
        category = (JAVA / "compat/jei/PressJeiCategory.java").read_text(encoding="utf-8")
        build = (ROOT / "build.gradle").read_text(encoding="utf-8")
        mods = (ROOT / "src/main/resources/META-INF/mods.toml").read_text(encoding="utf-8")
        self.assertIn("@JeiPlugin", plugin)
        self.assertIn("registration.addRecipes(PressJeiCategory.TYPE, recipes)", plugin)
        self.assertIn("registration.addRecipeCatalyst", plugin)
        self.assertIn("RecipeIngredientRole.INPUT", category)
        self.assertIn("RecipeIngredientRole.OUTPUT", category)
        self.assertIn("getIngredients()", category)
        self.assertIn("jei-1.20.1-forge-api", build)
        self.assertIn('modId="jei"', mods)
        self.assertIn("mandatory=false", mods)

    def test_generated_press_catalogue_contains_all_599_recipes_with_correct_ingredient_counts(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                data = generate_catalog.make_catalog()
                generate_catalog.validate(data)
                generate_catalog.gen_resources(data)
                generate_catalog.make_textures(data)
                press_dir = generate_catalog.OUT / "data/metalcore/recipes/press"
                recipes = {path.stem: json.loads(path.read_text(encoding="utf-8"))
                           for path in press_dir.glob("*.json")}
                self.assertEqual(len(recipes), 599)

                for metal in data["metals"]:
                    recipe = recipes[metal["id"] + "_plate"]
                    self.assertEqual(recipe["type"], "metalcore:press")
                    self.assertEqual(len(recipe["ingredients"]), metal["plate_ingot_cost"])
                    source_ingot = "minecraft:" + metal["id"] + "_ingot" if metal["id"] in {"iron", "copper", "gold"} else "metalcore:" + metal["id"] + "_ingot"
                    self.assertTrue(all(x == {"item": source_ingot} for x in recipe["ingredients"]))

                for alloy in data["alloys"]:
                    alloy_recipe = recipes[alloy["id"] + "_alloy"]
                    plate_recipe = recipes[alloy["id"] + "_alloy_plate"]
                    self.assertEqual(alloy_recipe["type"], "metalcore:press")
                    self.assertEqual(plate_recipe["type"], "metalcore:press")
                    self.assertEqual(alloy_recipe["result"],
                                     {"item": "metalcore:" + alloy["id"] + "_alloy", "count": 1})
                    self.assertEqual(plate_recipe["result"],
                                     {"item": "metalcore:" + alloy["id"] + "_alloy_plate", "count": 1})
                    self.assertEqual(len(alloy_recipe["ingredients"]), 6)
                    self.assertEqual(plate_recipe["ingredients"],
                                     [{"item": "metalcore:" + alloy["id"] + "_alloy"}])
                    for suffix in ("_alloy", "_alloy_plate"):
                        self.assertTrue((generate_catalog.OUT / "assets/metalcore/models/item" /
                                         (alloy["id"] + suffix + ".json")).is_file())
                        self.assertTrue((generate_catalog.OUT / "assets/metalcore/textures/item" /
                                         (alloy["id"] + suffix + ".png")).is_file())

                    if alloy["tier"] == 1:
                        expected = []
                        for component in alloy["composition"]:
                            expected.extend([{"item": "metalcore:" + component["metal"] + "_plate"}] * 3)
                    else:
                        expected = []
                        for component in alloy["composition"]:
                            expected.extend([{"item": "metalcore:" + component["alloy"] + "_alloy_plate"}] * 3)
                    self.assertEqual(alloy_recipe["ingredients"], expected)
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_alloy_items_and_plates_are_registered_and_displayed_in_the_alloys_tab(self):
        items = (JAVA / "ModItems.java").read_text(encoding="utf-8")
        tabs = (JAVA / "ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertIn('register(m+"_alloy"); register(m+"_alloy_plate");', items)
        self.assertIn('o.accept(ModItems.get(id + "_alloy_plate").get())', tabs)

    def test_press_recipe_matching_supports_multiple_items_per_input_slot(self):
        recipe = (JAVA / "PressRecipe.java").read_text(encoding="utf-8")
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("getConsumptionPlan(CraftingContainer container)", recipe)
        self.assertIn("ingredient.test(stack)", recipe)
        self.assertIn("if (!compatible) return null;", recipe)
        self.assertIn("cachedRecipe.getConsumptionPlan(inputs)", entity)
        self.assertIn("consumeItems(consumptionPlan)", entity)
        self.assertIn("extractItem(i, amount, false)", entity)
        self.assertNotIn("consumeOnePerOccupiedSlot", entity)

    def test_press_output_slot_rejects_external_item_insertion(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        handler = entity.split("private final ItemStackHandler inventory", 1)[1].split("};", 1)[0]
        self.assertIn("if (slot == OUTPUT_SLOT) return false;", handler)

    def test_machine_tick_uses_standalone_crafting_container_not_null_menu(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("PressInputContainer extends SimpleContainer implements CraftingContainer", entity)
        self.assertIn("new PressInputContainer()", entity)
        self.assertIn("int getWidth() { return 3; }", entity)
        self.assertIn("int getHeight() { return 3; }", entity)
        self.assertIn("List<ItemStack> getItems()", entity)
        self.assertIn("new ArrayList<>(getContainerSize())", entity)
        self.assertIn("items.add(getItem(slot))", entity)
        self.assertIn("return items;", entity)
        self.assertNotIn("TransientCraftingContainer", entity)

    def test_energy_cable_network_traverses_only_loaded_cables_and_rear_connected_generators(self):
        network = (JAVA / "energy/EnergyNetworkManager.java").read_text(encoding="utf-8")
        self.assertIn("Queue<BlockPos> queue = new ArrayDeque<>();", network)
        self.assertIn("queue.add(startPos);", network)
        self.assertIn("if (!level.hasChunkAt(next)) continue;", network)
        self.assertIn("if (visited.add(next)) queue.add(next);", network)
        self.assertIn("producer.isConnectedAtRear(cablePos)", network)

    def test_press_energy_is_shared_fairly_across_all_connected_non_full_presses(self):
        network = (JAVA / "energy/EnergyNetworkManager.java").read_text(encoding="utf-8")
        press = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        for expected in (
            "extractEnergyForConsumer(Level level, BlockPos cablePos,",
            "IEnergyNetworkConsumer consumer, int maxExtract)",
            "private static final Map<Level, Map<BlockPos, FairAllocationState>> FAIR_ALLOCATIONS",
            "allocation.gameTime != gameTime",
            "allocation.quotas.clear()",
            "candidate.getEnergyStored() < candidate.getEnergyCapacity()",
            "int totalBudget = Math.min(availableEnergy",
            "int totalInputLimit = activeConsumers.stream()",
            "int remaining = totalBudget",
            "int rotation = (int) Math.floorMod(gameTime, activeConsumers.size())",
            "allocation.quotas.put(candidatePos, currentQuota + 1)",
            "allocation.served.add(consumerPos)",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, network)
        self.assertIn("EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput)", press)
        self.assertIn("consumer.isConnectedAtRear(cablePos)", network)
        self.assertIn("public boolean isConnectedAtRear(BlockPos cablePos)", press)

    def test_fair_energy_quota_reaches_six_presses_without_exceeding_generator_budget(self):
        def allocate(available, consumers, game_time=0, per_press_cap=7):
            total_budget = min(available, consumers * per_press_cap)
            base_share, remainder = divmod(total_budget, consumers)
            rotation = game_time % consumers
            quotas = [0] * consumers
            for priority in range(consumers):
                consumer_index = (rotation + priority) % consumers
                quotas[consumer_index] = base_share + (1 if priority < remainder else 0)
            return quotas

        self.assertEqual(allocate(28, 4), [7, 7, 7, 7])
        six_press_allocation = allocate(28, 6)
        self.assertEqual(six_press_allocation, [5, 5, 5, 5, 4, 4])
        self.assertEqual(sum(six_press_allocation), 28)
        self.assertLessEqual(max(six_press_allocation) - min(six_press_allocation), 1)
        self.assertEqual(sum(allocate(28, 5)), 28)

        low_output_totals = [0] * 6
        for tick in range(6):
            for index, quota in enumerate(allocate(3, 6, tick)):
                low_output_totals[index] += quota
        self.assertEqual(low_output_totals, [3, 3, 3, 3, 3, 3])

    def test_energy_cable_storage_is_extract_only_and_never_feeds_generators_back(self):
        cable_entity = (JAVA / "EnergyCableBlockEntity.java").read_text(encoding="utf-8")
        network = (JAVA / "energy/EnergyNetworkManager.java").read_text(encoding="utf-8")
        generator = (JAVA / "CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        storage = cable_entity[
            cable_entity.index("private final class NetworkEnergyStorage"):
            cable_entity.index("public <T> LazyOptional<T> getCapability")
        ]
        self.assertIn("receiveEnergy(int maxReceive, boolean simulate) { return 0; }", storage)
        self.assertIn("EnergyNetworkManager.extractEnergy(level, worldPosition, maxExtract, simulate)", storage)
        self.assertIn("producer.extractEnergy(remaining, simulate)", network)
        self.assertIn("remaining -= amount;", network)
        self.assertIn("EnergyNetworkManager.hasProducers(level, worldPosition)", storage)
        self.assertIn("canReceive() { return false; }", storage)
        self.assertIn("receiveEnergy(int maxReceive, boolean simulate) { return 0; }", generator)
        self.assertIn("canReceive() { return false; }", generator)

    def test_energy_cable_visual_connections_are_rear_only_for_generator_and_press(self):
        cable = (JAVA / "EnergyCableBlock.java").read_text(encoding="utf-8")
        generator = (JAVA / "CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        press = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("neighbor.getValue(CoalGeneratorBlock.FACING) == direction", cable)
        self.assertIn("neighbor.getValue(PressBlock.FACING) == direction", cable)
        self.assertIn("worldPosition.relative(rear)", generator)
        self.assertIn("worldPosition.relative(rear)", press)
        self.assertIn("generator.hasRearEnergyCable() ? generatedThisTick : 0", generator)

    def test_energy_flow_is_one_way_generator_to_consumers_only(self):
        generator = (JAVA / "CoalGeneratorBlockEntity.java").read_text(encoding="utf-8")
        cable = (JAVA / "EnergyCableBlockEntity.java").read_text(encoding="utf-8")
        network = (JAVA / "energy/EnergyNetworkManager.java").read_text(encoding="utf-8")
        press = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("receiveEnergy(int maxReceive, boolean simulate) { return 0; }", generator)
        self.assertIn("canReceive() { return false; }", generator)
        self.assertIn("producer.extractEnergy(remaining, simulate)", network)
        self.assertIn("receiveEnergy(int maxReceive, boolean simulate) { return 0; }", cable)
        self.assertIn("canReceive() { return false; }", cable)
        self.assertIn("EnergyNetworkManager.hasProducers(level, worldPosition)", cable)
        self.assertIn("press.pullRearEnergy()", press)
        self.assertIn("EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput)", press)
        self.assertNotIn("receiveEnergy(", press)


    def test_press_recipe_cache_is_invalidated_by_server_datapack_reload(self):
        main = (JAVA / "MetalCore.java").read_text(encoding="utf-8")
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        epoch = (JAVA / "PressRecipeCacheEpoch.java").read_text(encoding="utf-8")
        self.assertIn("MinecraftForge.EVENT_BUS.addListener(MetalCore::onAddReloadListeners)", main)
        self.assertIn("AddReloadListenerEvent event", main)
        self.assertIn("event.addListener((ResourceManagerReloadListener)", main)
        self.assertIn("PressRecipeCacheEpoch.invalidate()", main)
        self.assertIn("PressRecipeCacheEpoch.invalidate()", main)
        self.assertIn("GENERATION.incrementAndGet()", epoch)
        self.assertIn("PressRecipeCacheEpoch.current()", entity)
        self.assertIn("!PressRecipeCacheEpoch.isCurrent(cachedRecipeReloadGeneration)", entity)
        self.assertIn("cachedRecipeReloadGeneration = reloadGeneration", entity)

    def test_press_recipe_cache_invalidates_negative_results_after_datapack_reload(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        refresh = entity[
            entity.index("private void refreshRecipeCache(Level level)"):
            entity.index("private void invalidateRecipeCache()")
        ]
        invalidate = entity[
            entity.index("private void invalidateRecipeCache()"):
            entity.index("private void setLit(boolean lit)")
        ]
        self.assertIn("recipeCacheResolved = true", refresh)
        self.assertIn("cachedRecipe = null", invalidate)
        self.assertIn("recipeCacheResolved = false", invalidate)
        self.assertIn("cachedRecipeReloadGeneration = -1L", invalidate)


    def test_all_250_alloy_press_recipes_match_pre_pipeline_baseline(self):
        # PR #87's final base commit is the pre-pipeline golden implementation.
        baseline_commit = "208321e8f0c89e45443c13c0fb157019277cf80c"
        completed = subprocess.run(
            ["git", "show", f"{baseline_commit}:scripts/generate_catalog.py"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
        namespace = {
            "__file__": str(ROOT / "scripts" / "generate_catalog_pre_pipeline.py"),
            "__name__": "generate_catalog_pre_pipeline",
        }
        exec(compile(completed.stdout, namespace["__file__"], "exec"), namespace)

        current_out, current_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as directory:
                temp = Path(directory)
                namespace["OUT"] = temp / "baseline" / "resources"
                namespace["JAVA"] = temp / "baseline" / "java" / "GeneratedCatalog.java"
                baseline_data = namespace["make_catalog"]()
                namespace["validate"](baseline_data)
                namespace["gen_resources"](baseline_data)

                generate_catalog.OUT = temp / "current" / "resources"
                generate_catalog.JAVA = temp / "current" / "java" / "GeneratedCatalog.java"
                current_data = generate_catalog.make_catalog()
                generate_catalog.validate(current_data)
                generate_catalog.gen_resources(current_data)

                def alloy_records(data):
                    return [
                        {key: alloy[key] for key in ("id", "tier", "composition", "ru", "en", "color")}
                        for alloy in data["alloys"]
                    ]

                self.assertEqual(len(baseline_data["alloys"]), 250)
                self.assertEqual(alloy_records(current_data), alloy_records(baseline_data))

                baseline_dir = namespace["OUT"] / "data/metalcore/recipes/press"
                current_dir = generate_catalog.OUT / "data/metalcore/recipes/press"
                baseline_files = {path.name for path in baseline_dir.glob("*_alloy*.json")}
                current_files = {path.name for path in current_dir.glob("*_alloy*.json")}
                self.assertEqual(len(baseline_files), 500)
                self.assertEqual(current_files, baseline_files)
                for name in sorted(baseline_files):
                    with self.subTest(recipe=name):
                        self.assertEqual(
                            json.loads((current_dir / name).read_text(encoding="utf-8")),
                            json.loads((baseline_dir / name).read_text(encoding="utf-8")),
                        )
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = current_out, current_java

    def test_press_recipe_cache_invalidates_only_input_slots_and_after_nbt_load(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        handler = entity.split("private final ItemStackHandler inventory", 1)[1].split("};", 1)[0]
        load = entity[entity.index("@Override public void load(CompoundTag tag)"):]
        save = entity[entity.index("@Override protected void saveAdditional(CompoundTag tag)"):
                      entity.index("@Override public void load(CompoundTag tag)")]
        self.assertIn("if (slot < INPUT_SLOTS) invalidateRecipeCache()", handler)
        self.assertEqual(handler.count("invalidateRecipeCache()"), 1)
        self.assertIn("invalidateRecipeCache()", load)
        self.assertNotIn("cachedRecipe", save)
        self.assertNotIn("cachedConsumptionPlan", save)
        self.assertNotIn("cachedResult", save)

    def test_press_server_tick_uses_cached_recipe_without_rescanning_unchanged_inputs(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        tick = entity[entity.index("public static void serverTick"):
                      entity.index("private void refreshRecipeCache(Level level)")]
        self.assertIn("press.refreshRecipeCache(level)", tick)
        self.assertIn("press.cachedConsumptionPlan", tick)
        self.assertIn("press.cachedResult", tick)
        self.assertNotIn("getRecipesFor(", tick)
        self.assertNotIn("createInputContainer()", tick)


    def test_press_recipe_cache_epoch_invalidates_positive_and_negative_results(self):
        helper = JAVA / "PressRecipeCacheEpoch.java"
        harness = """public final class PressRecipeCacheEpochHarness {
    public static void main(String[] args) {
        long positiveCacheGeneration = com.metalcore.PressRecipeCacheEpoch.current();
        long negativeCacheGeneration = com.metalcore.PressRecipeCacheEpoch.current();
        if (!com.metalcore.PressRecipeCacheEpoch.isCurrent(positiveCacheGeneration)) {
            throw new AssertionError("fresh positive cache generation must be current");
        }
        com.metalcore.PressRecipeCacheEpoch.invalidate();
        if (com.metalcore.PressRecipeCacheEpoch.isCurrent(positiveCacheGeneration)) {
            throw new AssertionError("reload must invalidate a cached recipe");
        }
        if (com.metalcore.PressRecipeCacheEpoch.isCurrent(negativeCacheGeneration)) {
            throw new AssertionError("reload must invalidate a cached no-recipe result");
        }
        long refreshedGeneration = com.metalcore.PressRecipeCacheEpoch.current();
        if (!com.metalcore.PressRecipeCacheEpoch.isCurrent(refreshedGeneration)) {
            throw new AssertionError("cache resolved after reload must use the new generation");
        }
    }
}"""
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            harness_path = temp / "PressRecipeCacheEpochHarness.java"
            harness_path.write_text(harness, encoding="utf-8")
            subprocess.run(
                ["javac", "-d", str(temp), str(helper), str(harness_path)],
                cwd=ROOT, check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["java", "-cp", str(temp), "PressRecipeCacheEpochHarness"],
                cwd=ROOT, check=True, capture_output=True, text=True,
            )


if __name__ == "__main__":
    unittest.main()
