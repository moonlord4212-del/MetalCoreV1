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
