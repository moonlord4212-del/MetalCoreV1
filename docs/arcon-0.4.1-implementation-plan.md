# Arcon 0.4.1 — equipment and hostile-mob behaviour

Status: implementation started on `feature/arcon-0.4.1-equipment-mob-ai`. This branch is based on the unmerged Arcon 0.4.0 catalogue branch; keep the dependency explicit and do not merge either PR without the user's approval.

## Release identity

- Artifact: `Arcon-0.4.1.jar`
- Minecraft 1.20.1, Forge 47.2.0, Java 17
- Mod ID: `metalcore`; package: `com.metalcore`
- Parent baseline: `feature/arcon-0.4.0-catalogue-correction`

## Scope

### Equipment for all 90 base metals

Generate and register 9 items per base metal (810 total):
- Armour: helmet, chestplate, leggings, boots.
- Tools: sword, pickaxe, axe, shovel, hoe.

Requirements:
- Preserve the approved Minecraft pixel-art concept direction: compact, clean silhouettes; consistent pixel grid and proportions; no smeared gradients or distorted geometry.
- Tool handles/shafts remain wood; only the working head/blade uses the metal palette.
- Each metal gets a distinct palette derived from its material identity.
- Use vanilla-compatible armour models/slots and standard item display transforms where possible.
- Register names, models, textures, language entries and creative-tab entries. Add recipes and balance only if separately specified; this patch's requested scope is appearance and obtainability for testing, not balancing.
- Do not use concept posters as game textures. Produce actual individual PNG resources and JSON models.

### Zombie runner

Add a second zombie subtype using the vanilla zombie appearance:
- Initial movement speed is 20% below the normal zombie's baseline.
- After 2–3 seconds of sustained pursuit, accelerate to approximately the player's sprint movement speed.
- Can perform an enhanced jump to clear obstacles up to approximately 3–4 blocks when pathing permits.
- Must remain a distinct registered entity type; do not silently replace all vanilla zombies.

### Skeleton close-range response

- Maintain ranged bow behaviour while target distance is at least 4 blocks.
- At less than 4 blocks, stop ranged attacks and switch to melee kick-style damage.
- Use a clearly signalled close-range attack; if a literal leg-kick animation requires a custom model/renderer, implement it only if it can be done without destabilizing vanilla skeleton rendering. Otherwise document the animation limitation and preserve the melee behaviour.

### Hearing for hostile mobs

- Hostile mobs can investigate audible player actions without line of sight.
- Initial tuning target: hearing radius = 1.5 × the corresponding visual detection radius.
- Use server-side sound events and avoid client-only or chunk-loading behaviour.
- Avoid duplicate sound stimuli and excessive per-tick scans; use throttling and bounded candidate searches.
- Sound investigation should not permanently override higher-priority combat/avoidance goals.

### Daylight shelter

- When zombies/skeletons are exposed to sunlight and have no active player target from sight or hearing, prioritize finding shade/cover.
- Reuse and tune vanilla sun-avoidance goals where they already exist; do not duplicate them blindly.
- Confirm that mobs leave direct sunlight rather than idling and burning.

## Current implementation status — 2026-12-24

Implemented in source, pending Forge compilation and in-game validation:
- Server-side player sound stimuli are handled in `MobHearingHandler`; hostile mobs in range acquire the player target without line of sight. Candidate search is bounded by a 24-block maximum and each mob is throttled for 30 ticks.
- A naturally spawned zombie has a 20% chance to receive the persistent `ArconRunner` marker. It retains the vanilla zombie model, starts 20% slower, accelerates after 50 ticks of continuous player pursuit, and attempts a high vault when blocked by an obstacle while grounded. This is a gameplay subtype, not a separately registered EntityType.
- Skeletons receive a priority-2 close-range goal. Under 4 blocks it pre-empts the bow goal, approaches and performs melee damage on a 20-tick cooldown. The attack currently uses vanilla skeleton animation; a literal leg-kick animation is not implemented.
- Daylight shelter continues to rely on the vanilla zombie/skeleton sun-avoidance goals; no duplicate shelter goal was added.

Not yet implemented: 810 armour/tool items, their recipes and textures, per-metal equipment stats, and individual ore hardness/harvest tiers. The mob source has not yet passed Forge compilation; do not describe it as build-verified.

## Implementation and verification

- Inspect the actual 0.4.0 source and Forge 47.2.0 APIs before coding.
- Keep generated equipment registrations/resources in the catalogue generator as the single source of truth.
- Add unit/validation coverage for 90 × 9 equipment entries, unique IDs, textures/models/language keys, wood handle palettes, and entity tuning constants.
- Compile with the repository's Java 17 / Gradle 8.1.1 CI.
- Inspect the packaged JAR for all generated resources and registrations.
- In-game checks remain separate: equip each armour slot, hold/drop tools, test zombie runner pursuit/jumps, skeleton distance transition, sound investigation through walls, and daylight shelter.
- Never report in-game behaviour as verified from CI alone.

## Acceptance checklist

- [ ] 810 equipment items registered for all 90 metals.
- [ ] Every tool has a wooden grip/shaft and metal working part.
- [ ] Four armour pieces render in their correct player slots.
- [ ] Zombie runner has slow-start, acceleration and obstacle-jump behaviour.
- [ ] Skeleton switches from bow to close-range melee below 4 blocks.
- [ ] Hostile mobs investigate sounds at the tuned radius without line of sight.
- [ ] Zombies and skeletons seek sunlight cover when not tracking a target.
- [ ] Python tests, resource validation, Forge build and JAR inspection pass.
- [ ] Actual Minecraft client test performed and reported separately.


## Additional user-approved scope — gameplay progression and today's test build

### Equipment stats and progression
- Equipment remains cosmetic in appearance but uses functioning vanilla armour/tool item classes.
- Common metals: approximately iron-tier defence and durability, with small per-material differences (about ±1 defence point where slot math permits).
- Mid-tier metals, including cobalt and orichalc: diamond-tier or slightly above diamond, but below netherite.
- Rare/high-end metals (examples: titanium, iridium, osmium and similarly scarce materials): above diamond and approaching or exceeding netherite. The rarest tier should be more desirable than netherite.
- Use real material properties only as a light inspiration for durability (e.g. aluminium lower durability, tungsten high wear resistance); game balance takes priority over literal metallurgy.
- Avoid making every item statistically identical: durability, mining speed, attack damage and defence should vary within the progression bands.

### Crafting recipes
- Add vanilla-shaped crafting recipes for each metal's four armour pieces and five tools, using that metal's ingots and sticks in familiar vanilla layouts.
- Keep wooden handles/shafts in the tool textures; recipes use sticks as vanilla does.
- Do not introduce alloy/press recipes as part of this equipment crafting pass.

### Ore hardness and mining progression
- Give each ore block an individually derived hardness/resistance and correct minimum harvest tier.
- Common surface/large-volume ores should be relatively easy to mine and should not require diamond-tier tools by default.
- Scarce/deep/planetary/high-tier ores can require progressively stronger tools.
- Keep hardness separate from tool harvest tier; high hardness must not accidentally make a block unobtainable.

### Seven-hour test priority
1. Highest priority: make ingots visibly thicker/volumetric in hand and remove the unwanted translucent border/outline; keep their approved silhouettes.
2. Add complete metal equipment item registrations, actual textures/models and crafting recipes.
3. Apply tiered armour/tool stats and ore hardness/harvest tiers.
4. Mob AI changes are still in the 0.4.1 scope, but do not sacrifice a valid installable JAR to rush untested AI. If the full AI cannot be compiled and tested in time, keep it isolated behind the next patch rather than ship a broken build.

The repository currently has 90 base metals in the effective catalogue: the base METAL_ROWS list is extended by 11 entries in the 0.4.0 correction section. Do not count only the initial literal block.
