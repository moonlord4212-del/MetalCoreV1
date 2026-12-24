# Planetary ore integration

Arcon assigns every natural deposit to one biome tag and one host-block tag. Overworld, Nether, and End deposits use their corresponding biome selectors. Moon, Mars, Venus, and Mercury deposits use Arcon-owned biome tags so a planet-exclusive ore does not automatically appear in another dimension.

## Add a third-party planet

An addon datapack extends only the relevant Arcon tags with that planet's unique biome and host-block IDs. For example, a Moon integration adds its Moon biome IDs to `data/metalcore/tags/worldgen/biome/planet/moon.json` and its regolith/stone blocks to `data/metalcore/tags/blocks/planet/moon_host.json`.

Use the same pattern for Mars, Venus, and Mercury. The shipped planet tags are intentionally empty because Arcon does not assume a particular planet mod is installed or that its registry IDs are stable.

Biome modifiers select biomes, not dimension keys. Therefore a planet integration must add biome IDs exclusive to its dimension; do not add a biome shared with the Overworld or another dimension. Each ore's configured feature stores its own host tag, vein size, attempt count, rarity, and vertical range.

The packaged `data/metalcore/catalog/resources.json` is the authoritative generated catalogue, including each ore's world assignment and each alloy's composition.
