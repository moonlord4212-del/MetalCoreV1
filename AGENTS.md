# MetalCore — Agent and Contributor Instructions

## Source of truth
- This repository is authoritative for source code, assets, Gradle configuration, build workflows, and release artifacts.
- Keep durable project context and decisions in the private Notion page linked below; do not copy source files or full chat transcripts into Notion.
- Project context: [MetalCore — Engineering Home](https://app.notion.com/p/43fe1977555e8103be78dc853c8ace26).

## Fixed technical target
- Minecraft: 1.20.1
- Forge: 47.2.0
- Java: 17
- Gradle in CI: 8.1.1
- Mod ID: `metalcore`
- Java package: `com.metalcore`
- Artifact: `build/libs/MetalCore-0.1.0.jar` (update this reference when project version changes).

There is currently no Gradle Wrapper in the repository. CI installs Gradle 8.1.1 explicitly. Do not assume `./gradlew` or `gradlew.bat` exists.

## Current baseline
The current small test build registers tin, zinc, and silver ingots and a MetalCore creative tab. This is only a smoke-test baseline, not the intended full mod.

A successful CI build proves compilation and packaging only. It does not prove that Minecraft launches, the mod loads, items appear in-game, or textures render correctly. Report these verification levels separately.

## Product constraints
Preserve these established decisions unless the user explicitly changes them:
- The long-term direction is industrialization, automation, tactical combat, vehicles, and endgame systems.
- No raider system.
- No jewelry/rings/amulets as a gameplay equipment system.
- No fuel or durability-wear system for vehicles.
- No chunk-loaded effects while no player is present.
- Machine status colors: gray = off; green = active; white = missing energy/materials; red = error.
- Smart station: 2×2×1, public, no tiers, consumes blueprints, FIFO queue of 10.
- Storage cell capacity: 2,000,000.
- Chunk anchor radii: 1 / 3 / 5 chunks.
- Mob perception prioritizes hearing over vision.
- A future resource-catalogue target of at least 120 distinct ores was requested. Do not implement duplicates; verify registry IDs and resource names for uniqueness before generating content. This target is not yet implemented in the current baseline.

## Development workflow
1. Inspect the current code, assets, build configuration, and repository history before changing anything.
2. For non-trivial features, establish the design and implementation plan before coding. Preserve accepted decisions and identify unresolved product choices rather than guessing.
3. Prefer test-first implementation. Add focused automated checks for registries, generated data, and resource consistency as the project grows.
4. Diagnose the first real failure before changing code. Do not hide or bypass errors.
5. Keep changes small and coherent. Avoid duplicate item/block registrations, translation keys, model files, textures, and data definitions.
6. Use official Forge/Minecraft documentation for version-specific APIs; do not assume APIs from other Minecraft or Forge versions.
7. Do not add dependencies or change Forge/Gradle versions without checking compatibility and documenting the reason.
8. Never commit credentials, tokens, passwords, private keys, or local machine data.

## Build and verification
With Gradle 8.1.1 and JDK 17 installed, run:

```bash
gradle --no-daemon build
python -m unittest discover -s tests -v
python scripts/validate_mod.py build/libs/MetalCore-0.1.0.jar --source-root src/main
```

Expected distributable:
```
build/libs/MetalCore-0.1.0.jar
```

GitHub Actions workflow: `.github/workflows/build.yml`.
CI runs validator unit tests, builds the mod, validates the packaged JAR, and creates a SHA-256 checksum. Push/manual builds upload the JAR and checksum as an artifact; pull-request builds do not upload distributables. Dependabot may propose weekly Gradle and GitHub Actions updates; review them manually and never auto-merge.

Before claiming completion:
- inspect the actual Gradle/CI result;
- confirm the expected JAR exists;
- inspect the JAR contents when resources or registrations changed;
- state whether a Minecraft client/server launch was tested separately;
- never call a compile-only result an in-game test.

## Git and review
- Work on a feature branch; do not make unreviewed changes directly on `main`.
- Open a pull request with a concise summary and verification evidence.
- Merge only after required checks pass. If checks cannot be run or are unavailable, leave the PR open and explain the exact blocker.
- Do not change repository visibility, permissions, collaborators, secrets, or billing settings without explicit user approval.
