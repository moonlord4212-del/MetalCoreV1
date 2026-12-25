# Arcon 0.4.6

Arcon is a Minecraft Forge 1.20.1 resource and planetary-mining mod. The mod ID remains `metalcore`; Java package remains `com.metalcore`.

## Build

Requirements: JDK 17, Gradle 8.1.1, Python 3.12, and Pillow. There is no Gradle Wrapper in this repository.

```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.4.6.jar
```

The catalogue generator creates Java registrations, recipes, loot tables, models, blockstates, translations, worldgen data and 16x16 PNG textures from the reference shapes in `assets/reference/`.

## Initial 0.4.2 catalogue

The initial catalogue contains 90 base metals, 74 metal dusts, 120 mineral-dust ores, 120 crystal ores, and 1,000 named alloy materials (400 first-stage + 600 second-stage). These are starting contents, not hard limits. New entries are added in `scripts/generate_catalog.py`; every ore receives its own world, host tag, vertical range, vein size, attempts, rarity, and mining tier.

The six Creative tabs are exactly: `Руда`, `Слитки`, `Сплавы`, `Блоки`, `Пыль`, and `Кристаллы`.

Alloy entries are Creative-only in 0.4.2. The catalogue records explicit compositions: first-stage alloys use base-metal plates; second-stage alloys combine two different first-stage alloy plates. No alloy recipes or press are active in this release. Their composition and ratios are recorded in the packaged catalogue; no alloy recipes, press block, UI, or production mechanics are implemented in this phase.

## Planet integration

See [Planet integration](docs/PLANET_INTEGRATION.md). Third-party planets extend Arcon's dedicated biome and host-block tags; do not use biomes shared with another dimension if strict planet exclusivity is required.
