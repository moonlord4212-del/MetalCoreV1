# Arcon 0.5.5

Arcon is a Minecraft Forge mod for Minecraft Java Edition 1.20.1.

## Compatibility

- Minecraft: 1.20.1
- Minecraft Forge: 47.2.0
- Java: 17
- Mod ID: `metalcore`

Use the matching Forge version on both the client and dedicated server.

## Install a prebuilt JAR

1. Download the `Arcon-0.5.5` artifact ZIP from the successful GitHub Actions run linked to the 0.5.5 pull request. The artifact is available only after the relevant CI run succeeds.
2. Extract the artifact ZIP. Keep `Arcon-0.5.5.jar` as a JAR; do not extract the JAR itself.
3. Copy `Arcon-0.5.5.jar` into the Minecraft instance's `mods` folder.
4. Start the game with Minecraft 1.20.1 and Forge 47.2.0. For multiplayer, install the same mod build on the server and each connecting client.
5. Back up an existing world before testing a new mod build.

The CI build and dedicated-server startup check passed. A Minecraft client/world visual and gameplay test has **not** yet been performed, so treat this as a test build rather than a fully in-game-verified release.

## Build from source

Requirements: JDK 17, Gradle 8.1.1, Python 3.12, and Pillow. This repository does not include a Gradle Wrapper.

```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.5.5.jar
```

The catalogue generator creates Java registrations, recipes, loot tables, models, blockstates, translations, world-generation data, and generated textures. Approved Claude resource and tool textures are overlaid after procedural generation; the packaged JAR is checked against the source-PNG SHA-256 manifest.

## Historical texture coverage from 0.5.0

- 979 PNG files from the two approved Claude resource/tool archives are preserved byte-for-byte in the JAR.
- 80 material IDs currently overlap the registered catalogue and use the matching Claude textures.
- 9 archive-only material IDs are retained in the JAR but are not registered in the current catalogue.
- 10 registered catalogue IDs have no matching set in the supplied archives.
- The supplied archives do not include plate or crystal item icons; existing generated textures remain for those families.
- Claude armor integration is retained from the preceding branch.

These coverage notes describe packaged assets, not client-side visual QA.

## Arcon 0.5.5 visual-fix scope

The 0.5.5 patch sequence is: (1) correct ingot held-display orientation, (2) reorganize the Creative tabs into the approved resource/equipment/ammunition order, and (3) correct AK-47 held-display orientation and first-person visibility. The approved AK-47 texture and existing gameplay behavior are preserved. The existing Enchantment Books tab will not be removed or hidden; its placement is to be confirmed before the Creative-tab block.

The resource catalogue and implementation are still under development. Passing CI confirms automated checks, packaging, and dedicated-server startup; it does not prove that every recipe, texture, world-generation feature, or gameplay system has been manually tested in a Minecraft client.
