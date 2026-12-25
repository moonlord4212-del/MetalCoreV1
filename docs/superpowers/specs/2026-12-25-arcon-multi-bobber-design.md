# Arcon 0.4.9 — Multi-bobber fishing design

## Intent

Implement the existing fishing-rod enchantment `multi_bobber` / «Многопоплавковая оснастка» as a real multi-hook rig. Every bobber must produce its own independent catch, while all bobbers in one rig share synchronized bite timing.

## Accepted behavior

- No enchantment: one vanilla bobber.
- Enchantment levels I–IX: 2–10 bobbers, matching the existing catalogue values.
- Level X: 14 bobbers.
- One cast launches the whole rig.
- Bobbers in one rig share the master bobber's bite countdown and bite state; they do not run independent bite timers.
- On retrieval, each bobber is retrieved separately through vanilla `FishingHook.retrieve`, so each gets its own loot roll and fishing event.
- Rod durability damage is the sum of the damage returned by each retrieved bobber, preserving per-catch vanilla wear.
- The additional bobbers are actual vanilla `FishingHook` entities, not multiplied drops from one bobber.

## Architecture and alternatives

1. **Chosen — grouped vanilla FishingHook entities.** Keep the first vanilla hook as the master, spawn the remaining hooks for the same player, synchronize their bite timer/state from the master, and redirect the vanilla retrieval call to retrieve every hook in the group. This preserves vanilla loot generation and Forge's per-hook fishing events while producing separate catches.
2. **Rejected — one hook with multiplied loot.** This cannot provide actual additional bobbers or individual hook entities and would only imitate the number of catches.
3. **Rejected — a custom fishing-hook entity.** This would duplicate substantial vanilla projectile, fishing, persistence, and client-rendering behavior without being necessary for this feature.

## Implementation calls

- Use the existing Arcon enchantment catalogue as the source of bobber counts; do not duplicate the level curve in runtime data.
- Keep the rig server-authoritative. The client continues using the normal fishing-rod interaction and receives the spawned hook entities from the server.
- Spread additional bobbers in a narrow lateral row so the entities remain visually distinguishable while following the same cast direction.
- Store the rig only while its hooks are active; discard secondary hooks if the master disappears, and clear the rig on retrieval or player logout.
- Do not modify the other 25 fishing-rod enchantments in this block.
- Do not edit textures or other resources.

## Constraints

- Minecraft 1.20.1, Forge 47.2.0, Java 17.
- Keep all changes on `feature/arcon-0.4.9-fishing-rod-enchantments`.
- Do not merge any pull request.
- CI compilation, JAR validation, and dedicated-server startup do not replace in-world gameplay QA.
