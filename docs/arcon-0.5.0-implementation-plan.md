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

- Baseline commit: `45d8fa751655590d356e0f1de21aa32dd2bd74b8` (the current 0.4.9 Claude-armor integration head, stacked on the user's merged pickaxe-line commit).
- Existing Claude armor integration code is present in the baseline branch.
- The two other approved source archives are available in the user's ChatGPT Library but are not yet present in the GitHub branch. The connected GitHub actions in this session can create UTF-8 files and Git blobs, but do not expose a direct binary upload from a Library file. The tool/resource archives must therefore be placed in the repository before the generator can package their original PNG bytes.
- Current generator inspection found 79 metal IDs; the approved packs contain 89 IDs. There are 75 matching IDs, 4 generator-only IDs (antimony, germanium, selenium, tellurium), and 14 pack-only IDs (cadmium, copernicium, darmstadtium, flerovium, livermorium, manganese, meitnerium, mercury, moscovium, nihonium, polonium, roentgenium, rubidium, technetium). Resolve this against the approved 89-metal catalogue; do not silently discard or invent entries.

## Completion rule

One independently verifiable block at a time. Do not start the next block until the current block's implementation, tests, build/CI evidence, and status report are complete. If blocked, record the exact blocker and stop rather than claiming completion.
