# Arcon 0.6.3 — Persistent Metal Crafting Table

## Goal

Add a metal crafting table that behaves like the vanilla 3×3 crafting table, with one important difference: its crafting grid belongs to the placed block and remains filled when the interface is closed or the player leaves the world.

## Confirmed requirements

- Registry ID: `metal_crafting_table`.
- The block has a persistent 3×3 crafting grid (nine item slots).
- All normal `RecipeType.CRAFTING` recipes are supported, including recipes supplied by other mods.
- Arcon press recipes remain press-only. They identify the press-specific input container and must not become craftable in the metal crafting table.
- Taking a result consumes ingredients according to the matched recipe.
- Recipe remainder items (for example, empty buckets) are returned using the recipe's normal remainder list.
- The result is calculated from the current grid and is not stored as a persistent inventory slot.
- Closing the GUI does not return, clear, or drop the grid contents.
- Reopening the GUI shows the same grid contents.
- Leaving and rejoining preserves the grid.
- Breaking the block drops every item stored in its nine grid slots.
- Crafting recipe for the block: eight Arcon iron plates around one vanilla crafting table in the center.

## GUI geometry

- Screen size: 176×166.
- Crafting grid origin: x=30, y=17; 18-pixel spacing.
- Result slot: x=124, y=35.
- Player inventory origin: x=8, y=84; 18-pixel spacing.
- Hotbar origin: x=8, y=142.
- The interface follows the familiar vanilla crafting-table layout.

## Persistence and compatibility

- Grid data is stored in the block entity NBT under the `Items` list.
- Save data is versioned. An absent version is treated as the legacy empty-grid format.
- The crafting result is transient and is recomputed from the grid after opening and whenever inputs change.
- No existing block or item registry IDs are changed.

## Visual source caveat

The earlier project notes identify `ARCON_METAL_VERSTAK.zip` and its `TZ.txt` as the original visual source. That archive is not present in the currently accessible branch tree or the searched Library files. This implementation therefore uses the vanilla crafting-table GUI texture and existing Arcon industrial block texture as temporary visuals; no replacement design or unapproved artwork is invented.

## Out of scope

- Automated crafting or machine processing.
- Energy, fuel, progress timers, tiers, or output storage.
- New recipe categories or changes to vanilla recipe behavior.
- Any changes to the press or weapon station.
