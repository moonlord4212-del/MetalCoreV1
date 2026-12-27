# Arcon 0.5.9

Arcon is a long-term personal Minecraft Forge project for Minecraft Java Edition 1.20.1. Its direction is industrialization, automation, tactical combat, vehicles, large interconnected systems and a creator-driven catalogue of original assets.

## Compatibility
- Minecraft: 1.20.1
- Minecraft Forge: 47.2.0
- Java: 17
- Mod ID: `metalcore`

Use the matching Forge version on both client and dedicated server.

## Project status
Arcon 0.5.9 is an active development line, not a finished public release. The current work includes industrial systems, a generated material catalogue, enchantments, weapons, transport blocks and the foundations for a much larger personal mod collection.

The architecture work is focused on making content independently changeable: display names, descriptions, recipes, mechanics, textures and models should be replaceable without forcing unrelated systems to be rewritten. Registry identity and save compatibility must remain stable or be migrated explicitly.

Architecture documents:
- [Flexible architecture specification](docs/architecture/arcon-flexible-architecture.md)
- [Repository/source-of-truth map](docs/architecture/arcon-repository-source-map.md)

## Install a test build
Use the latest successful GitHub Actions workflow artifact for the branch or pull request you intend to test:
[Arcon 0.5.9 GitHub Actions](https://github.com/moonlord4212-del/MetalCoreV1/actions).

Extract the artifact ZIP and copy the contained JAR into the Minecraft instance's `mods` folder. Keep the same mod build on the server and each connecting client. Back up existing worlds before testing a new build.

A successful CI build confirms automated tests, resource generation, compilation, packaging and the configured dedicated-server startup smoke test. It does **not** prove that every GUI, recipe, model, transport system or gameplay mechanic has been manually verified in a Minecraft client/world.

## Build from source
Requirements: JDK 17, Gradle 8.1.1, Python 3.12 and Pillow (see `requirements-build.txt`). This repository does not include a Gradle Wrapper.

```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.5.9.jar
```

The catalogue generator produces Java catalogue data and generated resources such as recipes, localization, models, blockstates, loot tables, tags and world-generation data. Treat `build/generated/**` as disposable output; edit the authored inputs instead.

## Development rules
Read [AGENTS.md](AGENTS.md) before contributing. Preserve the Minecraft/Forge compatibility target, stable registry IDs, old-world save compatibility and the user's approved gameplay constraints. Work in small feature branches, add regression tests, verify packaged output where relevant, and do not merge pull requests without explicit approval.
