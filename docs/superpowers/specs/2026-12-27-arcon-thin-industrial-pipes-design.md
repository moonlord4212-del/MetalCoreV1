# Arcon thin industrial wires and pipes — design

Date: 2026-12-27

## Intent
Replace full-cube presentation of the four registered industrial network blocks with the supplied thin, connection-aware models. Keep this strictly visual/connectivity-state work; it does not implement item, fluid, gas, or energy transport beyond the existing energy-cable/generator behavior.

## Requirements
- Apply the supplied archive's geometry and six-direction multipart blockstates to energy_cable, fluid_pipe, gas_pipe, and item_pipe.
- Convert the archive namespace `arcon` to the repository's `metalcore` mod ID.
- Add north/south/east/west/up/down boolean properties and recompute them on placement and neighbor updates.
- Wires connect to their own energy-cable network and the coal generator only at its rear-facing cable connection.
- Each pipe connects to pipes of its own type and to machines exposing the matching capability. Gas machines may opt in through a dedicated marker interface because Forge 1.20.1 has no built-in gas-handler capability.
- Use centered VoxelShapes matching the supplied geometry: energy cable 4×4 pixels; other pipes 6×6 pixels. Call noOcclusion().
- Preserve existing pipe registration, item IDs, textures and generator restrictions. Do not add transport mechanics.

## Approaches
- One block class per pipe: rejected because the three pipes share identical state/shape logic.
- One generic directional TransportPipeBlock plus the existing specialized EnergyCableBlock: selected because it shares pipe behavior without changing the generator's special rear-only energy rule.

## Constraints and non-goals
- Minecraft 1.20.1, Forge 47.2.0, Java 17; mod ID `metalcore`.
- Generated resources remain authored through `scripts/generate_catalog.py`.
- No PR merge, release, or changes to transport mechanics.
- In-game rendering and collision still require client QA after CI.
