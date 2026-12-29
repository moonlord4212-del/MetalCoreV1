# Arcon — integrate reviewed enchantments (2026-12-29)

## Status
Authorized by the user on 2026-12-29. Work is on `feature/arcon-axe-enchantments`, draft PR #89, based on the unified content-pipeline branch. Keep the PR draft/open and do not merge without explicit user approval.

## Confirmed scope
The current approved set contains 40 Arcon enchantments across reviewed categories:
- Tools: 21 (axe 4, fishing rod 3, shovel 2, hoe 6, pickaxe 3, shears 3).
- Armor: 8.
- Shield: 3.
- Melee: 8 currently confirmed effects (Bloodletting, Vampirism, Berserk, Disarmament, Mastery, Immobilization, Energy Wave, Thunder Blade).

This is not the final total for all future enchantments. Vanilla enchantments are tracked separately and are not included in 40. Ranged weapons and universal books have not been fully reviewed. The historical melee candidate pool of about 50 has not been recovered; the eight current entries are not to be represented as the full historical catalogue.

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
- The current enchantment JSON still contains 293 legacy entries across 11 categories. It is not the approved final roster and must not be used as the new target count.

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
3. **Armor**
   - Integrate the eight approved Arcon effects and the agreed universal armor-slot/stacking rules. Validate attribute aggregation and avoid hidden caps.
   - Apply the accepted vanilla armor level changes only where explicitly approved.
4. **Shield**
   - Integrate Repulse, Counterblow and Light Grip with the confirmed provisional level curves; retain Mending and Unbreaking as approved vanilla entries. All five can be applied through an anvil.
5. **Melee**
   - Integrate the five confirmed effects and the three newly confirmed mechanics, without claiming the eight are the complete historical pool.
   - Energy Wave: I chance 10%, I damage 0.5 hearts; X chance 100%, X damage 4 hearts, X slow 30%; slow duration 0.3 seconds per level (I–X: 0.3–3.0 seconds). Intermediate chance, damage and slow percentage values remain unspecified. The wave must not trigger other enchantment effects.
   - Thunder Blade: ordinary melee hit calls the vanilla lightning behavior on the struck target, preserving vanilla consequences such as charged creeper conversion. Proc chance/levels remain unspecified.
   - Immobilization: struck target cannot move temporarily but continues to take damage; duration/chance/levels and final stable ID remain unspecified.
   - Keep fire enchantments out of the new list; do not add a duplicate burning enchantment.
6. **Final catalogue and books**
   - Build the six approved book categories (tools, armor, melee, ranged, shield, universal) after user supplies the promised book assets. Do not invent or replace missing art.
   - Verify creative inventory, enchanting/anvil applicability, localization, save compatibility and the actual gameplay effects in a Minecraft client/world.

## Open blockers — do not guess
- Exact historical melee catalogue beyond the eight currently confirmed entries.
- Ranged-weapon category review and universal-book applicability.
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
