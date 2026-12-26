# Arcon 0.4.2 — mob test checklist for Minecraft 1.20.1

Run these checks in a disposable test world with Forge 47.2.0 and Arcon 0.4.2 installed. Enable cheats. Keep a backup of any world that matters.

## 1. Confirm the mod and entity registry load

Run:
```mcfunction
/summon metalcore:runner_zombie ~ ~ ~
```
Expected: a normal-looking zombie appears; no "unknown entity" error and no crash. It should pursue the player.

Then run:
```mcfunction
/summon minecraft:zombie ~ ~ ~
```
Expected: ordinary vanilla zombie appears. Command-spawned zombies are deliberately not converted into runners.

## 2. Runner movement

For a repeatable test, summon a runner in a flat, enclosed test area:
```mcfunction
/time set midnight
/summon metalcore:runner_zombie ~ ~ ~
```
Let it acquire the player and keep a clear path for at least 3 seconds.
Expected: initially slower movement; after about 50 consecutive pursuit ticks it accelerates. If it loses its target, the pursuit counter resets and the slow-start state returns.

Obstacle test: put a one-block-high obstacle in its path while it is pursuing. Expected: it attempts a vault; it must not jump repeatedly every tick or launch uncontrollably.

Persistence test: save and quit while a runner exists, reload the world, and let it acquire the player again. Expected: no duplicate speed modifiers and no crash.

## 3. Natural runner conversion

In a fresh test area at night, allow ordinary natural zombie spawning. Observe a sufficiently large sample.
Expected: approximately 20% of naturally finalized vanilla zombie spawns are replaced by runners. The exact ratio in a small sample will vary.

Use a zombie spawner or `/summon minecraft:zombie` as a control.
Expected: spawner-created and command-created zombies remain ordinary zombies. Repeatedly unload/reload a chunk containing an ordinary zombie.
Expected: it does not randomly turn into a runner after reload.

## 4. Runner drops

Kill a runner directly and with a player.
Expected: rotten flesh behaves like vanilla zombie drops; player kills can produce the normal rare iron ingot, carrot or potato drops. Check looting and fire-smelt behavior if possible.

## 5. Skeleton close-range behavior

Summon a skeleton and approach within 4 blocks:
```mcfunction
/summon minecraft:skeleton ~ ~ ~
```
Expected: it switches from bow use to close-range pursuit and makes a visible main-hand swing when in striking distance. Damage should have a cooldown, not apply every tick.

Move beyond 4 blocks.
Expected: skeleton resumes its ranged behavior. Repeat with a stray if it should inherit the same close-range behavior.

## 6. Hearing and line of sight

Use a normal hostile mob (zombie is easiest) in a test room. Keep it from acquiring a direct visual target, then:
- walk or run nearby;
- jump/land nearby;
- break a block nearby;
- repeat behind a solid wall.

Expected: mob navigates toward the sound position without immediately receiving a combat target through the wall. It should stop investigating after reaching the position or after the stimulus expires, and return to normal behavior if it gains a real target.

Check that mobs do not permanently run toward stale sound positions and that repeated footsteps do not make them freeze or jitter.

## 7. Crash/log check

After the above tests, save and exit. Inspect `logs/latest.log` for:
- exceptions mentioning `metalcore`, `ArconRunnerZombie`, `MobHearingHandler` or `HostileMobBehaviorHandler`;
- entity registration or renderer errors;
- repeated navigation/goal errors.

Record pass/fail for each section and attach the relevant log excerpt or a short video for any failure.

## Important limits

CI verifies source tests, resource generation, Forge compilation, packaged JAR structure and dedicated-server startup. It does not simulate client rendering, natural spawn probabilities, mob navigation, attack animations or player/block sound reactions. Those checks require a real Minecraft client/world.
