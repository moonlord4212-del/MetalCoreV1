# Arcon 4.0.0

Arcon is a Minecraft Forge 1.20.1 resource and planetary-mining mod. The mod ID remains `metalcore`; Java package remains `com.metalcore`.

## Build

Requirements: JDK 17, Gradle 8.1.1, Python 3.12, and Pillow. There is no Gradle Wrapper in this repository.

```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-4.0.0.jar
```

The catalogue generator creates Java registrations, recipes, loot tables, models, blockstates, translations, worldgen data and 16x16 PNG textures from the reference shapes in `assets/reference/`.

## Initial 4.0 catalogue

The initial catalogue contains 80 base metals, 64 metal dusts, 24 mineral-dust ores, 24 crystal ores, and 32 named alloy materials. These are starting contents, not hard limits. New entries are added in `scripts/generate_catalog.py`; every ore receives its own world, host tag, vertical range, vein size, attempts, rarity, and mining tier.

The six Creative tabs are exactly: `Руда`, `Слитки`, `Сплавы`, `Блоки`, `Пыль`, and `Кристаллы`.

Alloy entries are Creative-only in 4.0.0. Their composition and ratios are recorded in the packaged catalogue; no alloy recipes, press block, UI, or production mechanics are implemented in this phase.

## Planet integration

See [Planet integration](docs/PLANET_INTEGRATION.md). Third-party planets extend Arcon's dedicated biome and host-block tags; do not use biomes shared with another dimension if strict planet exclusivity is required.
