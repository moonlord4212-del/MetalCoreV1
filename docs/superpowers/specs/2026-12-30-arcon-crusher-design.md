# Arcon 0.6.1 — Crusher design and implementation

Date: 2026-12-30  
Branch: `feature/arcon-0.6.1-crusher`  
Source specification: `DROB.zip` and `assets/reference/crusher/INSTRUKCIYA.md`

## Scope

Implement the crusher as an energy-powered ore-processing machine in Forge 1.20.1. Preserve every supplied texture byte-for-byte. The crusher accepts metal ore block items, consumes one ore per completed cycle, and produces one matching metal dust plus one stone pebble.

The following are explicitly out of scope:
- Rubber registration, rubber recipes, rubber acquisition, and rubber-block functionality. The archive's rubber images remain reference-only.
- A survival crafting recipe for the crusher. The supplied specification does not define one; do not invent a recipe.
- Fluid, gas, or item transport through the crusher.
- Any automatic chunk loading or work in unloaded chunks.

## Machine contract

- One input slot, one metal-dust output slot, and one stone-pebble output slot.
- One operation takes 320 server ticks (16 seconds).
- Processing consumes 7 FE per tick (2,240 FE total per operation).
- Local energy capacity: 2,240 FE.
- Maximum energy input: 7 FE per tick.
- Energy is accepted only from an adjacent `energy_cable` on the rear face.
- Fluid, gas, and item pipes must not visually or functionally connect to the crusher.
- If power is unavailable or either output cannot accept its result, processing pauses. Partial progress is preserved. Progress resets when the input becomes empty or invalid, or when the input item changes.
- On completion, consume exactly one input ore, insert one matching metal dust and one `stone_pebble`, then reset progress.
- Valid ore IDs are paths ending in `_ore` that have a matching entry in `GeneratedCatalog.METAL_DUSTS`. Strip `deepslate_` and `nether_` prefixes before looking up the dust ID. This covers Arcon metal ores and matching vanilla variants such as iron, copper, and gold.
- Inventory, energy, partial progress, and active input ID are persisted in block-entity NBT. Energy/progress are synchronized to the open menu through `ContainerData`.

## Block presentation

- `crusher_front.png`: front face.
- `crusher_back.png`: rear face.
- `crusher_side.png`: both sides and bottom.
- `crusher_top.png`: inactive top.
- `crusher_front_on.png` and `crusher_top_on.png`: active front and animated top.
- Keep `crusher_top_on.png.mcmeta` alongside the active top texture.
- The active `LIT` block state selects the active front/top models. The supplied images are copied without redrawing or resampling.

## GUI contract

- Panel: 176×86 pixels, with the vanilla player inventory rendered below it.
- Input slot: (30, 35).
- Metal-dust output slot: (90, 35).
- Stone-pebble frame: 12×12 pixels at (111, 37); its item is drawn at 75% scale. The underlying 16×16 menu hit area is centered around that frame.
- Progress arrow: (57, 36), fills left-to-right using the supplied 22×15 texture.
- Energy fill: (147, 16), 13×55 pixels, clipped bottom-to-top.
- Progress and energy values are synchronized from server to client.

## Verification

The original `DROB.zip` remains in the repository as the supplied source archive. Temporary archive-intake and source-snapshot workflows have been removed after extraction.

Automated checks cover:
- Registry and creative-tab registration.
- Energy and processing constants, rear-only cable connection, and transport-pipe exclusions.
- Ore-to-dust ID normalization and output capacity pauses.
- Persistence of inventory, energy, and partial progress.
- GUI coordinates and supplied texture dimensions/metadata.
- Byte-for-byte preservation of supplied block, GUI, and pebble textures.

A passing Forge build, packaged-JAR validation, and dedicated-server smoke test do not replace Minecraft client/world QA. In-game placement, face orientation, active animation, GUI hitboxes, energy transfer, 16-second timing, output blocking, pause/resume, and save/reload behavior remain to be checked in a Minecraft client/world.
