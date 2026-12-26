# Arcon 0.5.0 — implementation plan

## Release boundary

Arcon 0.5.0 is the next integrated development milestone on top of the verified Arcon 0.4.9 line. The user's explicit scope is to complete the mod's systems while deferring the Arcon enchantment system to a later milestone.

- Keep Minecraft 1.20.1, Forge 47.2.0, Java 17, mod ID `metalcore`, and package `com.metalcore`.
- Do not implement, expand, or redesign enchantments in this milestone. Preserve existing enchantment code unless a non-enchantment change requires a compatibility fix; isolate such fixes and report them.
- Preserve accepted exclusions: no raiders; no jewelry/rings/amulets as an equipment system; no vehicle fuel or durability-wear system; no chunk-loaded effects while no player is present.
- Preserve machine status colors (gray/off, green/active, white/missing energy or materials, red/error), smart station dimensions 2×2×1 with no tiers, public access, consumed blueprints and FIFO queue of 10, storage cell capacity 2,000,000, and chunk-anchor radii 1/3/5 chunks.
- Keep all work on feature branches and draft PRs. Never merge without the user's explicit approval.

## Execution order

### Block 1 — approved texture integration (first)
- Integrate the user's immutable tool texture pack, resource texture pack, and Claude armor pack.
- Preserve source PNG bytes exactly; do not redraw, recolor, resize, retouch, or regenerate approved PNGs.
- Map tool sprites to the five existing tool item texture IDs; map resource sprites to ingot, nugget, raw chunk, ore, storage block, and dust texture IDs; map armor icons and layers to their existing resource IDs.
- Keep crystal textures on the already-approved crystal reference workflow; the supplied combined resource archive does not contain a crystal folder.
- Validate archive integrity, PNG decoding, dimensions, complete per-material sets, resource-ID coverage, and byte-for-byte equality between supplied originals and packaged JAR entries.
- Do not silently change the approved material catalogue to hide archive/catalogue mismatches. Reconcile the current 79-entry generator with the approved 89-metal target before claiming all 89 sets are active.

### Block 2 — resource catalogue alignment
- Align the generator and tests to the approved targets: 89 metals, 97 minerals, 97 crystals, and approximately 1,000 alloys.
- Reconcile IDs, localized names, world assignments, dust eligibility, recipes, tabs, ore drops, worldgen tags and generated-resource counts against the accepted specification.
- Keep the catalogue generator as the single source of truth.

### Block 3 — resource and world-generation completion
- Complete ore registration, drop behavior, mining tiers, per-ore world/biome/host/Y/vein/attempt/rarity settings, and dimension integration boundaries.
- Preserve loaded-chunk-only behavior where required; never force-load chunks.
- Verify every generated feature, placed feature, biome modifier, block/item model, texture, loot table, tag, localization and recipe.

### Block 4 — equipment and combat systems (excluding enchantments)
- Audit and complete metal armor, melee weapons, conventional ranged weapons, shields, crossbows/bolts and other non-enchantment combat behavior.
- Keep powered drills and firearms outside the Arcon enchantment allowlist.
- Preserve existing equipment progression and user-approved weapon/model assets.

### Block 5 — mobs and AI
- Complete natural spawn distribution, mob packs, family spawn eggs, hearing-first perception, pursuit/navigation and combat behaviors.
- Do not add raiders. Verify behavior in an actual world separately from server smoke tests.

### Block 6 — industrial automation and storage
- Implement the accepted machine network, processing stations, energy handling, smart station, storage cells, chunk anchors and production progression.
- Enforce no machine/chunk-anchor processing while no player is present.
- Enforce the accepted status colors, queue semantics, blueprint consumption, storage capacity and anchor radii.

### Block 7 — vehicles and planetary progression
- Complete vehicle registration, models, interaction and travel/progression systems using the accepted no-fuel/no-wear rule.
- Keep planet-specific world generation and travel distinct; biome tags alone do not constitute implemented dimensions or travel.

### Block 8 — integrated verification and 0.5.0 candidate
- Run the full Python suite, catalogue generation, Forge build/reobfuscation, packaged-JAR validation, checksum generation and dedicated-server smoke test.
- Verify resource counts and archive hashes in the JAR.
- Perform client/world QA for rendering, recipes, drops, world generation, equipment, mobs, machines and vehicles where the environment permits.
- Report separately what is compiled, packaged, server-launched and tested in a Minecraft client/world.
- Produce an Arcon 0.5.0 candidate only after all in-scope blocks pass their acceptance checks. Keep the final PR unmerged pending the user's approval.

## Current baseline and first-block dependency

- Baseline commit: 45d8fa751655590d356e0f1de21aa32dd2bd74b8 (the 0.4.9 Claude-armor integration head, stacked on the user's merged pickaxe-line commit).
- Active branch: feature/arcon-0.5.0. The two user-supplied source archives are present in assets/texture_packs/:
  - arcon_all_textures.zip — 534 PNGs: 89 each of ingots, nuggets, raw chunks, ores, storage blocks, and dust.
  - arcon_tools_16.zip — 445 PNGs: 89 each of swords, pickaxes, axes, shovels, and hoes.
- Both archives are immutable source assets. Preserve each PNG byte-for-byte, including dimensions, color mode, alpha and palette data. Do not redraw, recolor, resize, retouch, or optimize.
- Texture replacement must happen after procedural generation on every build. The generated PNGs for covered IDs are overwritten from the Claude archives; the generator must never overwrite them afterward.
- The six resource categories map to the existing item/block texture IDs; tool sprites map to the five existing tool item IDs. All 89 archive material sets must be retained, including IDs not yet registered in the current catalogue.
- The current generator/catalogue contains 90 metal IDs: 80 overlap the 89 archive IDs, 9 are archive-only (copernicium, darmstadtium, flerovium, livermorium, meitnerium, moscovium, nihonium, roentgenium, technetium), and 10 catalogue IDs have no matching archive set (antimony, arsenic, boron, copper, germanium, gold, iron, selenium, silicon, tellurium). Preserve all 89 archive sets, keep the 9 unmatched archive sets in the JAR, and report the 10 catalogue gaps; do not silently drop assets or invent metadata/world assignments.
- The archives do not include plate item icons or crystal item icons. Keep the existing approved/reference-based generation for those uncovered families and report the gap; do not fabricate Claude replacements.
- Claude armor integration is already present in the baseline and remains unchanged. Apply the new resource/tool overlays after the procedural textures and keep armor overlay behavior intact.
- Acceptance requires archive SHA-256 verification, ZIP/PNG validation, 979 source PNGs copied, a generated manifest with per-PNG hashes, unit tests, Forge build, packaged-JAR validation against source hashes, dedicated-server smoke test, and an uploaded Arcon-0.5.0.jar artifact. A successful server smoke test is not client/in-game QA.

## Completion rule

One independently verifiable block at a time. Do not start the next block until the current block's implementation, tests, build/CI evidence, and status report are complete. If blocked, record the exact blocker and stop rather than claiming completion.
