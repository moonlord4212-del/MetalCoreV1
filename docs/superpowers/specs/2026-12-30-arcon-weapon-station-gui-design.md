# Arcon weapon station GUI — design

Date: 2026-12-30
Source: user's clarification in chat (2026-12-30), previously reviewed `ARCON_ORUZHEINAYA_GUI.zip` specification recorded in Engineering Home, and current Arcon 0.6.1 crusher branch.

## Goal
Implement a usable weapon-station block and its GUI foundation now. The station must support seven weapon categories, category-specific blueprint unlocking, universal component storage, save/reload, and safe item drops. Actual weapon assembly remains unavailable until component items and the labelled slot map are supplied.

## Accepted behavior
- Stable block ID: `weapon_station`; Java package `com.metalcore`; Minecraft 1.20.1 / Forge 47.2.0 / Java 17.
- Seven tabs, all visible: pistols, SMG, rifles, snipers, shotguns, chemical, machineguns.
- A locked category shows “ВСТАВЬТЕ ЧЕРТЁЖ” and a blueprint slot at GUI coordinate (121,48). Only the matching category blueprint can be inserted. A valid blueprint is consumed once and unlocks that category. Unlocks persist in station NBT and are copied into the dropped station item when the block is broken.
- Open categories show their component slots. Component slots remain generic and accept non-blueprint items; do not infer module names, types, compatibility rules, or blueprint silhouettes.
- Use the existing per-category component slot coordinates from the previously inspected `gui_slots.json`:
  - pistols: (96,22), (122,42), (182,40), (66,66), (108,80)
  - smg: (48,44), (114,46), (195,46), (84,80), (144,80)
  - rifles: (119,22), (44,50), (119,46), (198,42), (86,80), (148,80)
  - snipers: (108,24), (46,54), (108,46), (196,45), (76,80), (122,80)
  - shotguns: (40,52), (108,44), (196,38), (150,64), (182,78)
  - chemical: (76,38), (120,56), (194,56), (110,82), (156,80)
  - machineguns: (112,22), (44,52), (112,44), (196,42), (72,80), (122,72)
- Window size 230×236. Component slot frames are 18×18. The result placeholder frame is at (38,107), create button at (162,110) sized 58×18. Player inventory starts at x=50+18*i, y=151/169/187; hotbar y=213.
- Since the original GUI archive is not present in the accessible repository tree, implement the GUI with vanilla `GuiGraphics` drawing (dark panel, tab frames, slot frames and text), not invented replacement artwork. Keep the specified geometry and labels.
- The Create control is visibly disabled and does not consume components or create an item. Show that assembly is unavailable until modules and the labelled slot map exist.
- Add seven single-stack blueprint items for testing/unlocking. They use vanilla paper as a temporary icon; do not add weapon modules or weapon recipes.
- Put the station in the existing industrial-blocks Creative tab and the seven blueprint items in the existing ranged-weapons tab. Do not add a new tab.
- No station crafting recipe is specified; do not invent one. Make the station available in Creative for testing.

## Explicit non-goals
- No AK-47 crafting or output, no other weapon crafting.
- No module item registrations, module recipes, slot-to-module mapping, or module silhouettes.
- No sounds or weapon assembly logic.
- No guessed replacement of the missing original GUI/blueprint art.

## Approaches
1. Reconstruct the absent PNG artwork — rejected because the source archive is not available and recreating its exact artwork would be guesswork.
2. Wait for the archive and module map — rejected because the user explicitly asked to implement the GUI foundation now.
3. Build the GUI from vanilla drawing primitives while preserving the recorded dimensions and coordinates — selected because it delivers a working screen without inventing art or module semantics.

## Persistence and compatibility
- New station saves use a versioned block-entity format. Store inventory, unlocked-category bitmask, and selected tab.
- The dropped station item carries the unlock bitmask through a loot-table `copy_nbt` function. Component items are dropped separately on block removal.
- Keep registry IDs stable. No existing save data is migrated or reinterpreted.

## Verification
- Add contract tests for registration, category blueprint matching/consumption, unlock persistence, GUI geometry, tab selection, and disabled crafting.
- Run the full repository unit-test suite, resource generation, Forge build, packaged-JAR validation, and dedicated-server startup through GitHub Actions.
- Minecraft client/world QA remains separate and must verify actual screen rendering, click hitboxes, item movement, blueprint unlocking, save/reload, and block-break drops.
