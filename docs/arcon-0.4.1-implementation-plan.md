# Arcon 0.4.2 — gameplay and validation corrections

Status: implementation in progress on `fix/arcon-0.4.2-gameplay-qa`, based on verified Arcon 0.4.1 commit `70cd4697c2f7eba9a003d5a653e947f3aa373c98`. This is a separate patch branch. Do not merge without explicit user approval.

## Release target

- Artifact: `Arcon-0.4.2.jar`
- Minecraft 1.20.1, Forge 47.2.0, Java 17
- Mod ID: `metalcore`; Java package: `com.metalcore`

## Fixes in this patch

### Mining progression
- Base metal ore harvest tags are now derived from explicit material groups, not catalogue index.
- Each base metal's ore tag is intended to match its corresponding pickaxe harvest level: stone=1, iron=2, diamond=3.
- Generator and packaged-JAR validator both check that a base ore appears in exactly its declared tier tag.

### Runner zombie
- Added a separately registered `metalcore:runner_zombie` EntityType and entity attributes.
- Uses the vanilla zombie renderer/model.
- Only natural vanilla zombie spawns are eligible for the 20% replacement roll; chunk reloads and spawner-created zombies are not rerolled.
- Runner retains slow-start, sustained-pursuit acceleration and obstacle vault behavior.
- Replacement runs vanilla spawn finalization again at the same difficulty and spawn type, then preserves baby state, persistence, name, AI, silence and invulnerability flags.
- Runner has its own loot table matching vanilla zombie rotten-flesh and rare iron/carrot/potato drops.

### Skeleton close-range behavior
- Under 4 blocks, the close-range goal pre-empts the ranged goal and approaches the target.
- Melee now triggers a visible main-hand swing and impact sound before applying damage.
- This is a signalled arm-swing melee attack, not a literal leg-kick animation. A custom leg animation remains outside this patch.

### Hearing
- Player entity sounds and block-category sounds are captured server-side.
- Mobs investigate the sound position through navigation without receiving an immediate through-wall combat target.
- Investigation expires after 5 seconds and yields immediately when the mob obtains a combat target.
- Candidate search is bounded; per-mob stimulus throttling prevents excessive repeated updates.

## Validation requirements
- Python unit tests, catalogue generation, ForgeGradle build and packaged JAR validation.
- Validator checks required entity classes and matching base-metal ore harvest tags.
- Inspect JAR entries, JSON, PNG decoding/dimensions, recipes, loot tables, models, translations and worldgen references.
- CI does not prove in-game behavior. Minecraft 1.20.1 client/world checks remain required for entity replacement, renderer, sound investigation, skeleton melee, equipment rendering and ore mining.

## Known runtime test cases
1. Natural zombie spawn: approximately 20% runner replacement; ordinary zombie remains otherwise.
2. Reload a chunk repeatedly: no new conversion of existing zombies.
3. Spawn from a zombie spawner: no runner conversion.
4. Runner slow start, 50-tick pursuit acceleration, vault, death and reload.
5. Skeleton at 3.9 blocks and 4.0 blocks; visible swing and damage cooldown.
6. Player footsteps/actions and block breaking behind opaque walls; mob navigates toward sound, then returns to normal AI.
7. Mine every base-metal ore with its matching pickaxe; lower-tier and wrong-tier tools must obey tags.
8. Verify daylight shelter behavior using vanilla sun-avoidance goals.

## Status
Source edits are present; Forge compilation and in-game validation are pending. Do not distribute this branch as a verified release until CI succeeds and a client/world test is completed.
