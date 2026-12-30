# Arcon — agent and contributor instructions

## Source of truth
- Repository: this Git repository is authoritative for source code, assets, Gradle configuration, build workflows and release artifacts.
- Durable project decisions and verified status: private Notion Engineering Home at https://app.notion.com/p/43fe1977555e8103be78dc853c8ace26.
- Read this file before making repository changes. Treat historical milestone notes below as records, not current instructions.
- Never treat generated output as canonical source when an authored input exists.

## Fixed technical target
- Minecraft 1.20.1; Forge 47.2.0; Java 17; Gradle 8.1.1 in CI.
- Mod ID: `metalcore`; Java package: `com.metalcore`.
- Project name: Arcon; current project version: 0.6.3.
- Current artifact name: `build/libs/Arcon-0.6.3.jar`.
- Current development branch: `feature/arcon-0.6.3-metal-crafting-table`; draft PR #95 is open and unmerged, stacked on `feature/arcon-0.6.2-weapon-station-gui` / PR #94. Never merge without explicit user approval.
- The older branch/PR notes below are historical snapshots, not the current development branch.
- There is no Gradle Wrapper. Do not assume `./gradlew` exists.

## Current work — persistent metal crafting table (2026-12-30)

- Active implementation branch: `feature/arcon-0.6.3-metal-crafting-table`; draft PR #95 is open and unmerged, based on the open weapon-station PR #94 branch. Do not merge without explicit user approval.
- The persistent metal crafting table uses a block-owned 3×3 grid. It supports normal `RecipeType.CRAFTING` recipes, including third-party recipes that use the standard crafting container/type. Press-only recipes remain excluded because they require the dedicated press input container.
- Taking a result consumes ingredients and returns recipe remainder items. The result is transient and recalculated from the grid; it is not saved. Grid contents persist through GUI close and rejoin and drop when the block is broken.
- Approved block recipe: eight `metalcore:iron_plate` around a central `minecraft:crafting_table`. GUI is 176×166 with the vanilla crafting-table layout: grid (30,17), result (124,35), player inventory (8,84), hotbar y=142.
- Full CI run [#52736347995](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52736347995) passed on code head `a1aebb30e8a3385aecf2bc7fc069a65706121ba9`: 377 tests, resource generation, Forge build, packaged-JAR validation, dedicated server startup to `Done`, checksum and artifact upload. Artifact [Arcon-0.6.3, ID 18234982734](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52736347995/artifacts/18234982734) expires 2027-01-29.
- Minecraft client/world QA has not been performed. It is the only remaining task for this block. Test GUI, vanilla and modded recipes, ingredient consumption and remainders, persistence after close/rejoin, and drops on block break.
- The original `ARCON_METAL_VERSTAK.zip` / `TZ.txt` was not present in the accessible branch tree or Library search. Current visuals use the vanilla crafting-table GUI texture and an existing Arcon industrial block texture as temporary visuals.
- Design and implementation plan: `docs/superpowers/specs/2026-12-30-arcon-metal-crafting-table-design.md` and `docs/superpowers/plans/2026-12-30-arcon-metal-crafting-table.md`.

## Current work — architecture foundation (2026-12-27)
- Current architecture specification: draft PR [#67](https://github.com/moonlord4212-del/MetalCoreV1/pull/67).
- Current repository/source map: draft PR [#68](https://github.com/moonlord4212-del/MetalCoreV1/pull/68), CI run [#52168117698](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52168117698) passed the automated workflow, including tests, resource generation, Forge build, packaged-JAR validation and dedicated-server startup.
- Both PRs are intentionally unmerged. Never merge without explicit user approval.
- Architecture target: a long-lived personal mega-collection with tens of thousands of logical items, very large numbers of machines/vehicles/models and interconnected mechanics. 100,000 items is optional stress-test headroom, not a required target.
- The user must be able to revise display names, descriptions, textures, models, recipes and mechanics without unrelated systems needing rewrites. Preserve stable registry identities; display names and visual assets must not become identity keys.
- Prefer small contracts and composition over concrete-class checks and universal base classes. Keep gameplay behavior separate from presentation and content data where Forge permits.
- Keep source 3D assets and their exported Minecraft/Unreal representations distinct. Future asset manifests should record provenance, license, version, scale, pivots, materials and target platforms.
- Build foundations for later profiling and optimization, but do not perform premature performance rewrites without measurements.
- Preserve old-world saves and add explicit migrations when persistent formats or identifiers must change.
- Work one independently verifiable block at a time. Do not start the next block until the current one has been implemented, tested, and reported.

## Current architecture workflow
1. Inspect the live branch, repository instructions, relevant source, tests and current Notion decisions before editing.
2. Keep one canonical authored source for each kind of data. Generated files under `build/generated/**` are disposable outputs; never hand-edit them.
3. Before extracting or changing a catalogue, define stable IDs, schema/version policy and migration behavior.
4. For refactors, characterize existing behavior first. Use test-first development where practical and preserve output/behavior with regression tests.
5. Keep contracts explicit between systems. A producer/consumer capability should be discovered through a shared contract, not hard-coded concrete machine classes.
6. Keep Forge registration identity stable even when display names, localization, textures or models change.
7. For save-data changes, include old-save fixtures or migration tests. Never assume a successful new-world build proves old-world compatibility.
8. Verify with actual Gradle/CI output. Inspect packaged JARs when resources, registrations or generated content change.
9. Clearly distinguish source checks, unit tests, compilation, packaging, dedicated-server startup and real Minecraft client/world QA.
10. Do not claim a mechanic works in-game solely because CI or a dedicated server starts successfully.

## Product constraints to preserve
- Direction: industrialization, automation, tactical combat, vehicles, endgame.
- No raiders; no jewelry/rings/amulets as gameplay equipment.
- No vehicle fuel or durability-wear system.
- No chunk-loaded effects while no player is present.
- Machine states: gray off, green active, white missing energy/materials, red error.
- Smart station: 2×2×1, public, no tiers, consumes blueprints, FIFO queue 10.
- Storage cell: 2,000,000 capacity.
- Chunk anchor radii: 1/3/5 chunks.
- Mob perception prioritizes hearing over vision.
- Energy direction: generator → energy cable → consumer. Cables are conduits, not storage; consumers must not feed energy back into the network. Generator output is rear-only. Preserve loaded-chunk-only network traversal.

## Build and verification
Run from the repository root with JDK 17, Gradle 8.1.1, Python 3.12 and dependencies in `requirements-build.txt`:
```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.6.3.jar
```
The CI workflow additionally validates the packaged JAR, smoke-tests dedicated Forge server startup, creates a checksum and uploads an artifact. This does not replace Minecraft client/world QA.

## Safety and delivery
- Work on feature branches; do not silently rewrite the default branch.
- Keep pull requests open for review. Never merge without explicit user approval.
- Do not change repository visibility, permissions, collaborators, secrets or billing settings without explicit approval.
- Never commit credentials, tokens, passwords, private keys or local machine data.
- Report branch/PR, changed files, verification evidence, artifact and expiry if generated, and whether actual client/world testing occurred.

## Historical milestone record
The sections below preserve earlier implementation decisions and QA notes. They are historical snapshots, not declarations of the current active branch or milestone.

## Historical milestone — Arcon 0.5.8 (press crash fix and one-way energy)

This is a historical snapshot. Its branch/PR status and artifact paths are not current instructions.

- The press server-tick crash fix used a standalone 3×3 `PressInputContainer extends SimpleContainer implements CraftingContainer`, including `getWidth()`, `getHeight()` and `getItems()`; it avoided constructing a `TransientCraftingContainer` with a null menu owner.
- One-way energy contract: generator produces only and rejects energy input; energy cable is a no-storage conduit and rejects energy input; press pulls energy from the cable into its local buffer. Required direction is generator → cable → consumer.
- CI run [#52107736133](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52107736133) passed 174 Python tests, resource generation, Forge build, packaged-JAR validation, dedicated-server startup, checksum and artifact upload. The artifact and checksums below are historical records only.
- Actual Minecraft client/world QA for press crash and energy transfer was still required at that milestone. User QA then confirmed transport blocks dropped and connected correctly; a small geometry adjustment remained pending. Generator GUI presentation and duplicate vanilla/modded copper, iron and gold materials were also recorded as follow-up issues.

## Historical milestone — Arcon 0.5.7 (industrial press + generator/cable integration)

- Active branch: `feature/arcon-0.5.7-industrial-press`, stacked on PR #48's thin-pipe branch. Draft PR #49 is open and unmerged; PR #48 is also open and unmerged. Never merge either without explicit user approval.
- The press is registered in the existing 13th Creative tab, `Промышленные блоки`, alongside the coal generator. The press survival crafting recipe is intentionally deferred; the user wants it available in Creative for initial testing.
- Press runtime: 1,200 FE local buffer; continuous 4 FE/tick draw (80 FE/s), including idle; 240 ticks (12 seconds) per operation; one output per completed operation. Energy input is only from a directly adjacent `energy_cable` on the rear face. Buffered energy survives cable disconnection and NBT save/load.
- Press recipes use the dedicated `metalcore:press` type and serializer, loaded from `data/metalcore/recipes/press/`; they must never appear in the vanilla crafting table. Current generated catalogue has 599 machine recipes: 99 base-metal plates + 250 alloy products + 250 alloy plates.
- Plate cost uses the user's frequency tiers: frequent ores cost 9 ingots, medium-frequency ores 6, rare ores 3. Current generator ranks the 99 metals by configured ore availability (`attempts / rarity`), assigning 33 to each band with metal ID as deterministic tie-breaker.
- Tier-1 alloy recipe: 3 plates of each of two different base metals -> 1 alloy. Tier-2: 3 plates of each of two different tier-1 alloy plates -> 1 alloy. Each alloy item can be rolled into one matching alloy plate. All 250 alloy items and 250 alloy plates are registered, have generated models/textures, and appear in the existing Alloys Creative tab.
- Press recipe matching counts item quantities across stacks in the 3×3 input grid. A stack of 9 ingots in one slot works; ingredients may also be distributed across slots. The press consumes exact required quantities and rejects unrelated items.
- Energy cable connects to the generator and press only at their rear faces. Fluid, gas, and item pipes are explicitly prevented from connecting to either machine. This is required because the generator exposes its fuel inventory as an item capability on top; do not remove the explicit pipe exclusion.
- Generator output is 28 FE/tick (560 FE/second) at full heat while fuel burns; the generator has no internal energy buffer and unextracted energy is discarded. Only the rear energy cable is accepted.
- Current generator source defaults are heat-up 40 seconds, coal burn 80 seconds, coal-block burn 260 seconds, output ramp-up 6 seconds and ramp-down 4 seconds. These durations/ramp values are NOT user-approved. The user explicitly approved only generator output 560 FE/s and press consumption 80 FE/s; do not treat the current durations as final or silently change them.
- Current AK-47 item model has synchronized first-person and third-person right-hand transforms in `ak47.json` and `ak47.bbmodel`; the display-only tests check both. Rendering uses Minecraft item-model display transforms, not a separate Java AK renderer. Actual first-/third-person client appearance still requires visual QA.
- CI run #52096537196 on commit `a9ed89f207c1563deeede3e171d0ed59afbb4d39` passed: 172 Python tests, resource generation/validation, Forge build, packaged-JAR validation, dedicated Forge server startup reaching `Done`, checksum and artifact upload. Artifact `Arcon-0.5.7`, ID `17970962175`, expires 2027-01-26; digest `sha256:d611b5c4c949d0ad84ffc5ee800014eaf960e4769f1c5b78bc293a530779c079`.
- Client/world QA is now the next gate: test generator fuel/heat/output, generator → energy cable → press power transfer, 9/6/3 plates, both alloy tiers, alloy plates, pipe exclusions, press GUI/animations/output blocking/persistence, and AK first-/third-person visuals. CI/server success is not client gameplay verification.
- Crusher and sound work are not included. Do not begin them until the user has tested the generator and press together and directed continuation.

## Previous milestone — Arcon 0.5.6 (coal generator and transport blocks)

- Active branch: `feature/arcon-0.5.6-coal-generator-pipes`, based on `feature/arcon-0.5.5-ak47-attachment-mounts). Draft PR #41 remains open and unmerged. Never merge without explicit user approval.
- The final two Creative tabs are appended after the existing twelve: 13) `Промышленные блоки`, 14) `Трубы`. The industrial tab contains the coal generator and is represented by the generator icon. The pipes tab contains `energy_cable`, `fluid_pipe`, `gas_pipe`, and `item_pipe`.
- The approved generator crafting recipe is `IOI / OBO / COC`: top row iron block / obsidian / iron block; middle row obsidian / vanilla blast furnace / obsidian; bottom row copper block / obsidian / copper block. Do not substitute a smoker or change the bottom row.
- Nine original 16×16 PNG files are stored under `assets/reference/industrial/` and copied byte-for-byte into generated block textures: five coal-generator faces/states and four pipe textures. Preserve the supplied source files; do not redraw them.
- `CoalGeneratorBlock` faces the player when placed and has a lit/unlit front texture. Its menu accepts only vanilla coal and coal blocks. The GUI currently uses the vanilla furnace panel with a heat bar and output readout.
- Generator runtime implementation: heat-up 400 ticks (20 seconds); coal burn 1,600 ticks (80 seconds); coal-block burn 16,000 ticks (800 seconds); output 28 FE/tick (560 FE/second) once heat reaches 100% while fuel is burning and an energy cable is attached directly to the rear. These timing values are implementation defaults and remain subject to the user's later balance confirmation.
- The generator has no internal energy buffer. Available output is a per-tick shared budget; energy not extracted during that tick is discarded. The generator's energy capability is exposed only on the rear face. A cable network traverses adjacent `energy_cable` blocks and aggregates connected generators only where the cable meets each generator's rear. No other pipe type connects to the generator.
- `fluid_pipe`, `gas_pipe`, and `item_pipe` are registered/placeable Creative blocks with their approved textures; their transport mechanics are not implemented yet. Do not claim they transfer fluids, gases, or items until a separate implementation is completed.
- The press is intentionally postponed to the next implementation block. Do not begin it until the generator/cable work has been reviewed and the user directs continuation.
- CI run #51974521581 passed: Python unit tests, generated catalogue/resources, Forge 1.20.1 / 47.2.0 build, packaged-JAR validation, and dedicated Forge server startup reaching `Done`. Artifact: `Arcon-0.5.6`, artifact ID `17922761686`. JAR SHA-256: `c876119ce5d39429e36192ee159f1b2aacabf0e87a069a1a1c8bc4f1b46ab71c`.
- CI does not verify client rendering or actual in-world gameplay. Placing the generator, inserting fuel, watching the GUI, connecting cables, and drawing power through a consumer still require client/world QA.

## Previous milestone — Arcon 0.5.5 (superseded by 0.5.6)

- Active branch: `feature/arcon-0.5.5-ak47-display`, based on `feature/arcon-0.5.5-creative-tabs`.
- Draft PR #38 (Creative tabs) and draft PR #39 (AK-47 display) remain open and unmerged. Never merge without explicit user approval.
- 0.5.5 Stage 1 is complete: ingots, nuggets (Russian UI term: самородки), dust, crystals, and plates use vanilla `minecraft:item/generated` item models with only `layer0`; metal tools use `minecraft:item/handheld`. No custom `display` or `elements` overrides are used for those material items.
- 0.5.5 Stage 2 is complete. Exact Creative tab order: Руды, Слитки, Пыль, Кристаллы, Блоки, Сплавы, Оружие ближнего боя, Оружие дальнего боя, Инструменты, Броня, Боеприпасы, Книги зачарований. Melee icon is a sword; ranged icon is the AK-47. The separate `firearms` tab is removed. The ammunition tab currently contains vanilla arrow variants and the Arcon bolt; no bullet item is registered yet, so do not add a placeholder.
- Consolidated 0.5.7 test branch AK-47 display candidate: third-person right hand rotation `[90, 0, 90]`, translation `[0, -5.628103136663823, 1.874953754865575]`, scale `[0.6, 0.6, 0.6]` (muzzle down, pistol grip at hand origin, model turned off its flat side); first-person right hand rotation `[0, -55, 0]`, translation `[-3.2281473405437806, 1.874953754865575, -4.610272189867457]`, scale `[0.6, 0.6, 0.6]` (larger three-quarter forward presentation). Keep `ak47.bbmodel` and `ak47.json` transforms synchronized. These transforms require in-game visual confirmation.
- Preserve the AK-47's 31 model elements and the supplied 32×32 texture bytes. Do not change the texture or geometry during display-only work.
- CI passing and dedicated Forge server startup do not establish client visual correctness. First-/third-person AK-47 visual QA is pending user/Kent confirmation. Do not mark the AK JSON as the accepted reusable weapon template until that confirmation.
- Current AK-47 display scope excludes firing, reload, sound, animations, ammunition mechanics, enchantments, and attachment points. Sounds/animations and the reusable weapon mounting-point/attachment system are future separate blocks. Vehicles including motorcycles and the 1967 Impala are future project scope, not part of 0.5.5.

- The reusable weapon attachment layout foundation is now implemented on branch `feature/arcon-0.5.5-ak47-attachment-mounts`, stacked on the AK-47 display branch; draft PR #40 remains open and unmerged. Never merge without explicit user approval.
- The shared API is `AttachmentFamily`, `AttachmentMountType`, `AttachmentMountPoint`, `WeaponAttachmentLayout`, and `WeaponAttachmentLayouts`. Bundled per-weapon layout data lives under `src/main/resources/data/metalcore/weapon_attachments/`; the registry loads and validates the layouts during mod startup.
- The current AK-47 layout defines eight mount points: top optic rail, left and right side rails, magazine well, stock socket, barrel socket, muzzle, and underbarrel foregrip rail. Coordinates use Blockbench model pixels with origin [8, 8, 8]. Do not alter the base AK geometry, texture, display transforms, or registry ID for attachment-layout work.
- One laser and one flashlight may be installed simultaneously on separate side points; duplicate modules of the same family are forbidden. The AK-47 underbarrel point currently accepts a foregrip only. Do not assign a bayonet point to the AK-47 without user approval.
- This block is mount metadata/API only. Attachment inventory items, separate 3D models/textures, installation UI, composite weapon rendering, optics behavior, laser/flashlight effects, firing, suppressor sound attenuation, and bayonet attacks remain separate future blocks. Do not claim that installed attachments are visible or usable yet.
- Design and implementation plan: `docs/superpowers/specs/2026-12-26-ak47-attachment-mounts-design.md` and `docs/superpowers/plans/2026-12-26-ak47-attachment-mounts.md`.
- Successful current AK-47 CI run: https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/51950162944. Artifact: `Arcon-0.5.5`; JAR SHA-256 `9c4ca5ae3f87c794b2f3af9a2ab7ca57ed98bd69df599566ba081243a8259897`.

## Historical milestone — Arcon 0.5.3 (superseded by 0.5.5)

- Active branch: `feature/arcon-0.5.3-crystals`, based on Arcon 0.5.2 commit `ef5427975fe327d9dcb58f381439ef9001b30e15`.
- Current source-of-truth roster: exactly 99 metals and 24 natural mineral-dust resources. Historical 89/90/120 metal/mineral counts are not current targets.
- All 99 metals have matching metal dust. No legacy `NO_DUST` exclusions are allowed.
- During the current base-world milestone, all metals and natural mineral-dust ores are generated only in the Overworld. No planetary duplicate resource IDs are allowed for these families.
- One material has one registry ID and one texture reused across dimensions if/when later world content is added. Do not infer future planet resource distribution; the user will direct it separately.
- Crystal roster: exactly 24 unique crystal IDs. Do not create planet-prefixed duplicate IDs or duplicate texture variants; one crystal ID and one item/block texture pair are reused wherever the resource is available. Preserve each unique crystal's currently assigned world unless the user directs a separate distribution change.
- Crystal ore drops use the same fixed weighted distribution as natural mineral dust: 1 crystal = 80%, 2 = 15%, 3 = 5%. An intact crystal ore block smelts deterministically into exactly one matching crystal (200 ticks, 0.7 XP), matching natural mineral ore processing. Fortune remains out of scope.
- Russian UI terminology is `самородок`; preserve technical registry IDs ending in `_nugget`.
- Metal-chain scope includes ore, raw metal chunk, smelting, ingot, nugget, storage block, metal dust, and downstream metal equipment. Preserve the established Silk Touch ore-block drop behavior from 0.5.0.
- Do not add unrequested machinery, gears, panels, or unrelated intermediate items. Pressed-metal plates remain outside the ingot Creative tab. In Arcon 0.5.2, each plate has a temporary 2×2 recipe using four matching ingots; replace this placeholder with production through the dedicated block station when the user directs it.
- Creative tab organization follows the user's current 0.5.2 instructions, not conflicting historical 0.4.x/0.5.0 tab rules.
- Do not generate or edit crystal textures until the user supplies them.

## Preserved Arcon resource foundation (0.4.0–0.4.2)
- Do not migrate old 0.3.x catalogues, IDs, counts, recipes, tabs, or worldgen records automatically. Arcon 0.4.3 must continue from the verified 0.4.2 baseline and preserve its accepted resource catalogues, recipes, tabs, and world generation.
- Preserve the six material Creative tabs: Руда, Слитки, Сплавы, Блоки, Пыль, Кристаллы. Arcon 0.4.3 adds one separate Книги зачарований tab; do not create per-category enchantment tabs.
- Base-metal ore drops a raw chunk only; chunks smelt to their matching ingots.
- Each base metal has ingot, nugget, plate, and storage block. Nine nuggets make an ingot; nine ingots make a storage block; two identical ingots make that metal's plate.
- Mineral-dust ores drop mineral dust. Crystal ores drop crystals. No raw-chunk-to-dust or dust-to-ingot recipe.
- Metal dusts are made only by dedicated recipes from selected base-metal ingots.
- Every ore has a specific world/planet, host tag, Y range, vein size, attempts, rarity, and mining tier.
- Planet-exclusive ores use dedicated biome tags. Addon datapacks must add biome IDs unique to that dimension and host blocks to the matching planet tags.
- Alloys are Creative-only material entries with explicit composition ratios. No alloy recipes, press, UI, production, or alloy use in recipes in 0.4.0.
- Catalogues are extensible. Counts are current starting content, not immutable targets.
- Use only the approved 16x16 shape templates in assets/reference. Do not silently substitute unrelated old infographic assets.

## Historical release line — Arcon 0.5.0 (Claude texture replacement first)

- Active branch: feature/arcon-0.5.0, based on the verified 0.4.9 Claude-armor integration head.
- First block: replace generated procedural resource/tool sprites with the two approved Claude texture archives; preserve all 89 material sets and source PNG bytes; keep archive-only IDs in the JAR and report catalogue gaps.
- The generator must overlay Claude textures after procedural texture generation on every build. Verify the 979 packaged PNGs against per-file source hashes and pinned archive SHA-256 values.
- Do not begin enchantments or other gameplay systems until the texture block is implemented, tested, built, and reported. Keep the PR draft/open; do not merge without explicit user approval.

## Historical release line — Arcon 0.4.9 (pickaxe enchantments implemented)

- Current branch: `feature/arcon-0.4.9-pickaxes`, based on `feature/arcon-0.4.8-crossbow`.
- Draft PR #21: https://github.com/moonlord4212-del/MetalCoreV1/pull/21. Keep draft and unmerged; do not merge without explicit user approval.
- Arcon 0.4.9 implements all ten existing pickaxe enchantments, with specific Russian and English descriptions. No new enchantment IDs were added; the catalogue remains 295 entries.
- Pickaxe behavior: Жилоруб mines the full six-directionally connected same-block ore vein without an artificial block-count cap and only checks loaded chunks; Глубокая добыча adds 5–50% speed to ore blocks at Y <= 0; Крепкий наконечник gives a 5–50% chance to save one mining durability point; Дробитель gives a 5–50% chance for one extra raw metal chunk; Плавитель smelts drops through registered furnace recipes and is incompatible with Silk Touch; Горный мастер adds 5–50% speed where the block cannot see the sky; Камнелом adds 5–50% speed against base stone; Минералог gives a 5–50% chance for one extra mineral dust from MetalCore mineral ore; Обогатитель gives a 5–50% chance for one matching metal nugget from MetalCore metal ore; Чистая порода gives a 5–50% chance for a random MetalCore dust from base stone.
- Deep Mining keeps the existing 1–10 catalogue curve and scales each level by 5 percentage points. All other existing pickaxe value arrays are preserved.
- Runtime implementation is pickaxe-scoped: PlayerEvent.BreakSpeed handles speed effects; DiggerItemMixin redirects mining durability only for PickaxeItem; BlockDropResourcesMixin injects into the entity/tool-aware Block.getDrops result and transforms its list while preserving vanilla loot generation and post-break behavior. The explicit item allowlist remains mandatory; drills, bores, firearms, vehicles and unrelated tool categories remain excluded.
- CI run #51764403498 passed 78 Python tests, catalogue/resource generation, Forge compilation, packaged-JAR validation, dedicated Forge server startup reaching `Done`, SHA-256 generation and artifact upload. Artifact `Arcon-0.4.9`, ID `17840521340`, expires 2027-01-24. Uploaded artifact ZIP SHA-256: `6b287af2e848beb0a61d154883ecdac9ab2ec9206ff08342907882981ede0952`.
- Actual Minecraft client/world gameplay testing of the ten pickaxe effects remains outstanding. CI and dedicated-server startup do not prove in-world effect correctness.
- Previously implemented categories remain: shields (27), bows (32), shears (15), crossbows (37). Arcon 0.4.7 is PR #19; Arcon 0.4.8 is PR #20. Both remain draft and unmerged.
- Remaining tool catalogue categories: axes (6), shovels (5), hoes (6), fishing rods (26). Pickaxes are complete in 0.4.9. Do not begin another tool subtype until the user directs the next block.
- Armor and melee remain later planned categories. The explicit Arcon item-category allowlist remains mandatory. Do not modify the vanilla crossbow item, model, textures, base stats or mechanics as part of enchantment work.

## Historical release line — Arcon 0.4.3

- Active branch: `feature/arcon-0.4.3-enchantment-system`.
- Draft PR: [#14](https://github.com/moonlord4212-del/MetalCoreV1/pull/14), based on `fix/arcon-0.4.2-gameplay-qa` at `b24de5daa066771fe96562df77fde337b5388a3b`.
- Continue from 0.4.2. Do not use the abandoned `feature/arcon-4.0.0-foundation` line.
- The catalogue contains 295 unique enchantment registrations across 11 item categories. Registration, localization, Creative book display, anvil handling, enchanting-level handling and a subset of gameplay hooks exist; many of the 295 effects remain data-only or partial. Never describe all entries as fully functional.
- The physical crossbow bolt uses `BoltItem` and `ArconBoltEntity`; shrapnel creates separate bolt entities. The in-flight renderer and actual client gameplay behavior require separate visual/in-game verification.
- Keep the PR draft and do not merge or publish a release without explicit user approval.

## Preserved broader gameplay constraints
- No raider system.
- No jewelry/rings/amulets as an equipment system.
- No fuel or durability-wear system for vehicles.
- No chunk-loaded effects while no player is present.
- Machine status colors: gray = off; green = active; white = missing energy/materials; red = error.
- Smart station: 2×2×1, public, no tiers, consumes blueprints, FIFO queue of 10.
- Storage cell capacity: 2,000,000.
- Chunk anchor radii: 1 / 3 / 5 chunks.
- Mob perception prioritizes hearing over vision.

## Development and verification
1. Inspect current source, build configuration, assets, and repository history before changing code.
2. Keep the catalogue generator as the single source for generated registrations/resources. Do not hand-maintain duplicate JSON.
3. Add tests for catalogue integrity, generated resource completeness, and recipe/worldgen constraints.
4. Use APIs for Minecraft 1.20.1 / Forge 47.2.0 only; verify version-specific assumptions.
5. Diagnose the first real failure. Do not suppress or bypass errors.
6. Never commit credentials, tokens, passwords, private keys, or local machine data.

Run:
```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.5.5.jar
```

A successful CI build proves compilation and packaging, not an in-game launch. Report separately whether the mod compiled, packaged, launched, and was tested in a Minecraft world.

## Git and review
- Work on feature branches; do not change main directly.
- Keep pull requests open for review. Never merge without explicit user approval.
- Do not change repository visibility, permissions, collaborators, secrets, or billing settings without explicit approval.
