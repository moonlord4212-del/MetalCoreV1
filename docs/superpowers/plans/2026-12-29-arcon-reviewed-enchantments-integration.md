# Arcon — integrate reviewed enchantments (2026-12-29)

## Status
Authorized by the user on 2026-12-29. Work is on `feature/arcon-axe-enchantments`, draft PR #89, based on the unified content-pipeline branch. Keep the PR draft/open and do not merge without explicit user approval.

## Confirmed scope
The latest reviewed allowlist contains 73 Arcon effects before the user's 2026-12-29 ranged exclusion. The active catalogue now contains 36 entries; all 33 Arcon bow/crossbow/ranged effects are deferred outside active registration. Four approved melee effects remain pending until their missing mechanics are specified.
- Tools: 21 (axe 4, fishing rod 3, shovel 2, hoe 6, pickaxe 3, shears 3).
- Armor: 8.
- Shield: 3.
- Melee: 8 reviewed effects; four currently active (Bleeding, Vampirism, Disarm, Mastery), while Berserk, Immobilization, Energy Wave and Thunder Blade remain in the pending file.
- Ranged: 33 custom effects (25 shared bow/crossbow, 2 bow-only, 6 crossbow-only) are deferred by the user and excluded from active registration. Preserve their historical records for a later return; do not implement or balance them in this work block.
Vanilla ranged enchantments are documented separately in `vanilla_ranged_enchantments.json`; runtime level overrides and compatibility are not yet wired. The historical melee candidate pool of about 50 has not been recovered; the eight reviewed entries are not the full historical catalogue.

## Integration rules
- The approved user decisions and current Notion Engineering Home are the gameplay source of truth; the repository is the source of truth for code and generated assets.
- Remove unapproved legacy entries from the active catalogue only after a complete, explicit allowlist has been encoded and regression-tested. Preserve historical decisions in docs/Notion; do not silently revive legacy entries.
- Do not invent missing level curves, proc chances, durations, names, compatibility rules or formulas. Mark unresolved values as blockers and implement only confirmed values.
- Preserve vanilla enchantment behavior except where the user explicitly approved an Arcon-specific change (for example the agreed armor rules and melee level changes).
- All effect application must be server-authoritative, avoid duplicate triggering, and have tests for item/category applicability, effect isolation, stacking, and edge cases.
- Keep effects separated by item category and use explicit allowlists; do not let an effect bleed into unrelated tools/weapons.
- Preserve old-save compatibility and stable registry IDs. Any removed registry ID needs a deliberate compatibility decision rather than silent reuse.
- Work in independently verifiable blocks. For each block run unit tests, catalogue generation, Forge compilation, packaged-JAR validation and dedicated-server smoke test. Client/world QA remains a separate final gate.

## Current repository baseline
- PR #89 already implements the four reviewed axe enchantments and their bark items.
- PR #89 full CI passed on code head `3663676edb41789c9948face3c38d22b85685d41`; a docs-only commit followed. The packaged Arcon 0.5.9 JAR was inspected.
- Axe forest felling has an old-save limitation: player-placed logs/leaves placed before marker tracking cannot be reliably distinguished from natural blocks in Minecraft 1.20.1. Do not describe that protection as complete.
- The active enchantment JSON now contains 69 approved entries. Four additional approved melee effects remain in `enchantments_pending.json`, not active. The separate vanilla ranged configuration is descriptive only and is not yet connected to runtime.

## Implementation sequence
1. **Catalogue audit and reconciliation**
   - Build an explicit reviewed allowlist from the latest Notion decisions.
   - Map each approved enchantment to stable ID, category, effect, level cap, values, localization and applicable item set.
   - Identify all unapproved legacy entries, duplicate vanilla effects, missing entries and registry/save compatibility implications.
   - Add regression tests before changing active catalogue membership.
2. **Tools**
   - Preserve and finish axe implementation.
   - Integrate pickaxe: Vein Miner I (maximum 64 connected ore blocks), Smelter I (metal chunks to ingots only), Adaptive Mining I–X (reduce underwater/airborne mining penalties by 10–100%; X removes the penalty).
   - Integrate shears: Abundant Shearing, Vegetation Collector, Bush Cutter I (maximum 64 connected leaves, no drops); resolve still-open bonus curves and protection/connectivity details before final behavior.
   - Integrate shovel: Prospector (flint chance from gravel; exact curve unresolved), Earthmover I (maximum 64 connected sand/gravel/soul-sand blocks; connectivity/protection details unresolved).
   - Integrate hoe: six approved effects; preserve the distinction between crop yield and reproduction-item yield; resolve the Green Thumb curve discrepancy before implementation.
   - Audit and repair fishing-rod runtime, then implement Multi-Bobber Rig, Double Hook and Experienced Fisher only after missing curves are specified.
   - Bows/crossbows: deferred entirely by the user. No Arcon enchantment registration, custom bow/crossbow mixins, projectile enchantment behavior or vanilla ranged level/compatibility overrides should be active. Vanilla bow/crossbow behavior remains unchanged. Keep the old implementation only as historical material until the user explicitly reopens this work.
3. **Armor**
   - Integrate the eight approved Arcon effects and the agreed universal armor-slot/stacking rules. Validate attribute aggregation and avoid hidden caps.
   - Apply the accepted vanilla armor level changes only where explicitly approved.
4. **Shield**
   - Integrate Repulse, Counterblow and Light Grip with the confirmed provisional level curves; retain Mending and Unbreaking as approved vanilla entries. All five can be applied through an anvil.
5. **Melee**
   - Four effects are active in the catalogue: Bleeding, Vampirism, Disarm and Mastery. Berserk, Immobilization, Energy Wave and Thunder Blade are preserved as pending approved entries; do not silently discard them or invent missing values.
   - Shared melee applicability currently includes swords, axes and tridents; verify this against the user's intended definition of melee weapons.
   - Energy Wave: I chance 10%, I damage 0.5 hearts; X chance 100%, X damage 4 hearts, X slow 30%; slow duration 0.3 seconds per level (I–X: 0.3–3.0 seconds). Intermediate chance, damage and slow percentage values remain unspecified. The wave must not trigger other enchantment effects.
   - Thunder Blade: ordinary melee hit calls the vanilla lightning behavior on the struck target, preserving vanilla consequences such as charged creeper conversion. Proc chance/levels remain unspecified.
   - Immobilization: struck target cannot move temporarily but continues to take damage; duration/chance/levels and final stable ID remain unspecified.
   - Keep fire enchantments out of the new list; do not add a duplicate burning enchantment.
6. **Final catalogue and books**
   - Build the six book categories after inspecting the user's uploaded `ARCON_KNIGI_V4 (1).zip`. Ranged is excluded. Do not guess the replacement category or Universal scope; map the six icons only after inspecting the supplied art and reconciling the remaining category structure.
   - Verify creative inventory, enchanting/anvil applicability, localization, save compatibility and the actual gameplay effects in a Minecraft client/world.

## Open blockers — do not guess
- Exact historical melee catalogue beyond the eight currently confirmed entries.
- Universal-book applicability and final book assets.
- Global vanilla Unbreaking conflict: ranged specifies X, while fishing rod was specified as III and shield was previously deferred. Vanilla `getMaxLevel()` is global, so do not silently make a category-specific override.
- Prospector chance curve.
- Shears bonus curves and remaining connectivity/player-build protection decisions.
- Green Thumb numerical curve discrepancy.
- Fishing-rod Double Hook chance and Experienced Fisher XP curve; audit why rod effects previously showed no in-game effect.
- Melee Immobilization name/identifier, chance and duration.
- Energy Wave intermediate values for II–IX (except slow duration, which is linear).
- Thunder Blade chance/levels.
- Any additional effect values not explicitly approved in Notion.

## Verification and handoff
For every block, report in plain Russian what changed, why, how it works, what bug it prevents, CI evidence, JAR inspection and what still requires Minecraft client/world QA. Do not say a block is complete until all code fixes and CI checks are done and only client/world QA remains.
