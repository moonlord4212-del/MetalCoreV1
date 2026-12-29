# Arcon — Axe Enchantments Design (2026-12-29)

## Scope
Implement the four approved axe enchantments for Minecraft 1.20.1 / Forge 47.2.0:
- Раскрой (cutting_plan, effect wood_yield)
- Сбор коры (bark_collector, effect bark_yield)
- Валка леса (forest_felling, effect tree_fell)
- Удачливый сбор (lucky_harvest, effect leaf_bonus_chance)

The axe category excludes Лесоруб, Зачистка, Острый край and Точная рубка. The axe category is now part of the reviewed active roster. After the broader catalogue reconciliation on 2026-12-29, the active Arcon catalogue contains 69 entries; this count is independent of the four-entry axe subset.

## Approved numerical rules
Chance curve for Раскрой, Сбор коры and Удачливый сбор: [5, 10, 20, 30, 40, 50, 60, 70, 85, 100] percent for levels I–X.

For Раскрой and Сбор коры, a successful roll grants an additional quantity: I=2, II=2, III=2–3, IV=2–4, V=2–5, VI=2–6, VII=2–7, VIII=2–8, IX=2–9, X=2–10.

The normal block loot remains unchanged. Раскрой adds the harvested log block as an extra resource. Сбор коры adds a species-specific bark item.

Валка леса has one level. It starts when any natural log or leaf block in a connected tree group is broken. It traverses touching logs and leaves (26-neighbour adjacency) with a hard cap of 64 connected tree blocks per activation, does not force-load chunks, and destroys connected natural blocks through their normal loot processing with the held axe.

## Bark item identity
Each wood species has its own stable Arcon item ID. Vanilla 1.20.1 tree types and Nether stems are registered in the content catalogue. Bark items currently use the bundled Arcon bolt icon as a temporary visual; no new bark texture is authored. Future modded tree blocks resolve to an Arcon bark item ID based on their namespace and normalized log/stem path, so adding a tree requires adding its bark item to the content catalogue rather than changing the runtime algorithm.

## Lucky Harvest data contract
Lucky Harvest makes an additional roll against the exact leaf block's own loot table. It does not hard-code tree names or item types, and it does not multiply stack counts. Vanilla and modded leaf loot tables retain their own conditions and eligible outputs. New trees/items are connected through their loot tables without changing the enchantment helper.

## Player-placed wood protection and compatibility
Minecraft 1.20.1 does not persist a generated-vs-player-placed flag on ordinary logs/leaves. New player placements are therefore recorded by position in per-dimension SavedData and excluded from forest traversal. The marker is removed when the player breaks that block.

**Known old-save limitation:** blocks placed by players before this implementation have no provenance marker and cannot be reliably distinguished from world-generated blocks after the fact. Forest Felling must not be recommended for established builds until an explicit migration or manual protection mechanism is designed. Do not silently claim complete old-world protection.

## Verification boundary
Automated CI must cover catalogue invariants, bark item/resource generation, runtime hooks, Forge compilation, packaged-JAR validation and dedicated-server startup. Actual Minecraft client/world QA remains a separate required step and must verify bonus drops, leaf loot-table behavior, connected forest traversal, player-placement exclusion, save/reload persistence and large connected forests.
