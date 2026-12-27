# Arcon industrial press — design

Date: 2026-12-27
Source: user's press GUI/block reference images, supplied `press.zip`, and accepted press specification in Notion Engineering Home (2026-12-26).

## Goal
Implement the Arcon press block, its exact supplied block/GUI art, server-authoritative inventory/energy/progress, and a 12-second shapeless 3×3 processing loop.

## Accepted behavior
- Registry ID: `press`; add to the existing final Creative tab `Промышленные блоки`, alongside `coal_generator`. Do not create a new tab.
- Placement: front faces the player. Rear is opposite front and is the only energy input side; only `energy_cable` may connect.
- Textures are copied byte-for-byte from the updated `NEW_PRESS (1).zip` archive: `press_front.png`, `press_back.png`, `press_side.png`, `press_top.png`, `press_front_on.png`, `press_top_on.png`, and their two matching `.mcmeta` files. Front uses the front texture, rear the back texture, top the top texture, and other faces the side texture.
- While the press is actively advancing a valid recipe, its blockstate sets `lit=true`: the front and top switch to the supplied animated sprite sheets. The front uses 3 ticks/frame with interpolation; the top uses 3 ticks/frame without interpolation. When idle, starved of energy, blocked by output, or finished, the static black front/top textures are shown.
- Updated GUI background `press_panel.png` from `NEW_PRESS (1).zip` is 176×86 and must be drawn unchanged. The archive's separate coal-generator panel/template are not part of this press GUI change. Player inventory remains the vanilla 3-row + hotbar layout below the panel.
- Nine input slots: first slot (30,24), 18 px spacing, 3×3. Output slot (122,34). Progress image `press_arrow_full.png` at (91,35), revealed left-to-right. Energy image `press_energy_fill.png` at (151,23), filled bottom-to-top.
- All machine state is authoritative on the server and synchronized through menu data.
- Local energy buffer: 1,680 FE. Active processing draw: 7 FE/tick (140 FE/s), only while a valid recipe is progressing and the output slot can accept the result. No idle draw, no draw when no valid recipe exists, and no draw while output is blocked. One operation takes 240 ticks (12 seconds) and consumes 1,680 FE. If disconnected from cable, stored energy remains and processing continues until the buffer is depleted. Cable input is capped at 7 FE/tick per press, so charging an empty buffer takes 240 ticks (12 seconds). Four initial consumers at 7 FE/tick each use 28 FE/tick, exactly matching one generator's maximum 560 FE/s output.
- Press pulls energy from an adjacent energy cable on its rear side; no other pipe type connects. The transport-pipe implementation explicitly rejects fluid, gas, and item pipes for both press and coal generator, including the generator's top fuel-inventory side.
- Recipes are shapeless across the 3×3 input grid and output one item per completed operation. Ingredient counts are matched across stack quantities, not just occupied slots: a stack of 9 ingots in one slot can satisfy a 9-ingot recipe, and ingredients may be distributed across slots. Exact required quantities are consumed only when processing completes and output can accept the result. Unrelated items in the grid invalidate the recipe; extra quantities of matching ingredients may remain in their stacks.
- Machine-only recipes use the dedicated `metalcore:press` recipe type and serializer, stored under `data/metalcore/recipes/press/`. They must never be vanilla `minecraft:crafting_shapeless` recipes or appear in the crafting table.

## Recipe requirements and explicit hold
- User direction: frequent base-metal ores cost 9 matching ingots per plate, medium-frequency ores cost 6, and rare ores cost 3. The current generator deterministically ranks the 99 base metals by configured ore frequency score (`attempts / rarity`), splits them into 33 per group, and breaks ties by metal ID. This is the current implemented mapping, not a separately hand-curated per-metal list; do not silently change it.
- Tier-1 alloy recipe: 3 plates of metal A + 3 plates of a different metal B -> 1 tier-1 alloy.
- Tier-2 alloy recipe: 3 plates of tier-1 alloy A + 3 plates of a different tier-1 alloy B -> 1 tier-2 alloy.
- Pair order is irrelevant; self-pairs and duplicate unordered pairs are forbidden. Target catalogue is 100 tier-1 and 150 tier-2 alloys. The current 250 entries are selected deterministically by the existing generator from the established family/composition rules; the user confirmed the 250 target, while the exact pair list is an implementation artifact rather than a separately curated user-provided table. Preserve it unless reviewed with the user.
- Remove/disable obsolete direct crafting-table plate recipes when press recipes are added.

## Current implementation status — 2026-12-27
- Supplied updated press art, GUI, active sprite sheets and animation metadata are integrated. The block has idle/active variants driven by the server-side `lit` state.
- Machine-only recipe type/serializer are implemented. The generated catalogue contains 599 press recipes: 99 base-metal plates, 250 alloy products and 250 alloy plates. All 250 alloy items and alloy plates are registered and included in the Alloys Creative tab; generated item models and textures are verified in the packaged JAR.
- Plate costs use 9/6/3 ingots by configured ore frequency (`attempts / rarity`), split into 33 metals per band. Tier-1 alloys consume 3 plates of each of two base metals; tier-2 alloys consume 3 plates of each of two tier-1 alloy plates; one alloy item rolls into one alloy plate.
- Press recipe matching now counts item quantities across stacks, supports all ingredients in one or multiple input slots, and consumes the exact recipe quantities. Unrelated items invalidate a recipe.
- Fluid, gas, and item pipes are explicitly blocked from both generator and press. Only a rear-facing energy cable connects to either machine.
- Updated energy balance implemented in PR #54 (`feature/arcon-0.5.9-press-energy`): 1,680 FE buffer, 7 FE/tick draw while processing, 7 FE/tick input cap, no idle draw, and four-consumer budget aligned to 28 FE/tick generator output. CI run #52130226561 passed 182 Python tests, resource generation, Forge build, packaged-JAR validation, dedicated server startup, checksum and artifact upload. Artifact ID `17984512540` (named `Arcon-0.5.8` pending final version bump; expires 2027-01-26).
- Press GUI is currently scaled to 60% with pointer coordinates remapped; the user's earlier report of cropping still requires in-game visual confirmation. Do not mark GUI fit as client-verified from CI.
- Latest CI run #52096537196 on commit `a9ed89f207c1563deeede3e171d0ed59afbb4d39` passed 172 Python tests, resource generation/validation, Forge build, packaged-JAR validation and dedicated Forge server startup. Artifact ID `17970962175`, expires 2027-01-26; digest `sha256:d611b5c4c949d0ad84ffc5ee800014eaf960e4769f1c5b78bc293a530779c079`.
- Client-side in-game QA remains outstanding: generator fuel/heat/output, generator-to-press energy transfer, actual plate/alloy processing, pipe connection visuals, GUI/slot behavior, animation timing, output blocking and persistence need a real Minecraft client session.
- The press's survival crafting recipe is intentionally deferred. Crusher and sound work are not included.

## Technical constraints
- Minecraft 1.20.1, Forge 47.2.0, Java 17, mod ID `metalcore`, package `com.metalcore`.
- Preserve all supplied PNG bytes. Generated resource namespace is `metalcore`.
- Keep press code isolated from coal-generator behavior. No generator balance changes.
- No PR merge without explicit user permission.

## Verification
- Regression tests for registration, tab contents, front/rear orientation, exact source asset hashes/dimensions, slot coordinates, texture rendering, energy capacity/consumption, processing duration, output blocking, persistence, and cable-only rear input.
- Run full Python tests, resource generation, Forge build, packaged-JAR validation and dedicated Forge server startup.
- Client rendering, screen interaction, recipe processing, energy behavior and rear-only cable behavior still require in-game QA; CI/server startup alone cannot prove these.
