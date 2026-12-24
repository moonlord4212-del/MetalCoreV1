# Arcon 0.4.3 — unified enchantment system

Status: **0.4.3 test build created; gameplay implementation is partial.** This release continues the verified 0.4.2 source line. It does not use the abandoned 4.0.0 line.

## Release baseline

- Base: `fix/arcon-0.4.2-gameplay-qa`, commit `b24de5daa066771fe96562df77fde337b5388a3b`.
- 0.4.0 catalogue correction is an ancestor of 0.4.1; 0.4.1 is an ancestor of 0.4.2. Therefore 0.4.2 already contains the intended 0.4.0 and 0.4.1 work.
- Preserve the 90-metal resource catalogue, mineral/crystal catalogues, alloys, six material Creative tabs plus the separate Arcon enchantment-books tab, world generation, volumetric ingots, equipment, mob hearing, runner zombie, skeleton close-range behavior, harvest-tier corrections, tests and QA checklist.
- Minecraft 1.20.1, Forge 47.2.0, Java 17, mod ID `metalcore`, package `com.metalcore`.
- Output: `Arcon-0.4.3.jar`.
- Do not use the separate `feature/arcon-4.0.0-foundation` branch or migrate its proof-of-concept catalogue.

## Scope

Arcon 0.4.3 adds the unified enchantment system to the preserved 0.4.2 baseline.

Categories:
1. Armor — previously designed category; retrieve and implement its approved catalogue and stacking rules.
2. Shields — 27 approved enchantments.
3. Bows — 32 approved enchantments.
4. Crossbows — 37 approved enchantments.
5. Tools — pickaxes, axes, shovels, hoes, shears and fishing rods.
6. Melee weapons — 50 beneficial and 50 harmful enchantment candidates from the design discussion.

Do not enchant firearms, powered drills, mechanized equipment or throwable weapons. Powered drills have their own native large-area excavation function; do not add the rejected pickaxe enchantment “Карьер”.

### Tool decisions already confirmed

- “Жилоруб” mines the entire connected vein of the matching ore, without an 11-block cap.
- “Карьер” is rejected for pickaxes; large-area excavation belongs to powered drills.
- “Рудоискатель” is rejected.
- Keep “Глубокая добыча”, “Крепкий наконечник” and “Дробитель”.
- Shears and fishing rods are full enchantable tool categories.
- “Шёлковое касание” is the only Silk Touch-style enchantment and is incompatible with “Плавитель”.
- “Плавитель” has exactly level I.
- Fishing rod enchantment “Многопоплавковая оснастка”: I–IX add one bobber per level (2–10 total); X gives 14 bobbers. All bobbers from a cast share synchronized bite timing.

### Cross-category rules

- Maximum level is X unless a specific enchantment has an explicitly approved exception.
- No arbitrary cap on the number of enchantments per item.
- Do not add mutual-exclusion rules unless explicitly specified. The explicit exception currently recorded is “Шёлковое касание” vs “Плавитель”.
- “Опытный” is allowed on melee weapons and conventional ranged weapons; not armor or firearms.
- Vanilla anvil “Too Expensive!” limit is removed. Repeated combining of valid enchantments/books must not hit an artificial cost ceiling.
- Enchantment level limits inherited from vanilla must not restrict Arcon enchantments to level III. Arcon enchantments can be generated at levels I–X.
- Preserve vanilla enchantment behavior where explicitly designated as vanilla (e.g. Power, Infinity, Punch, Flame, Efficiency, Unbreaking, Mending, Fortune, Silk Touch, Quick Charge, Lure, Luck of the Sea).
- Negative enchantments may coexist and compound; do not silently clamp or discard their effects.

## Enchanting table and acquisition

- Keep the ordinary vanilla enchanting-table interface. Do not add a separate Arcon page, category, tab or custom screen.
- The same enchanting table must be able to offer both vanilla enchantments and Arcon enchantments. The available options are filtered by the item being enchanted; do not replace or disable vanilla enchantments.
- Arcon enchantments may roll at any level from I to X; do not cap them at III. Vanilla enchantments retain their normal vanilla level rules.
- Enchantment generation must be data-driven and deterministic under a seeded test harness.
- Define and test rarity weights, level weights, item applicability and positive/negative roll rules. Do not silently use placeholder weights as final balance.
- The enchanting table must not offer enchantments invalid for the item.
- Books can carry Arcon enchantments and can be applied through the anvil.
- Additional acquisition routes (structures, mobs, exploration rewards, NPC trades) are optional follow-up systems, not a reason to block the core table/anvil implementation.

## Creative book descriptions

- Every one of the 295 Arcon enchantments must have a Russian and English natural-language description in the catalogue.
- The Creative enchantment-books tab remains the only special book browsing interface. Each book tooltip shows its description, valid item category, positive/negative group and level-specific numerical value.
- Descriptions explain the intended effect; they do not imply that the corresponding gameplay mechanic is already implemented. Effect implementation and runtime verification remain separate work.

## Anvil rules

- Remove the vanilla “Too Expensive!” rejection for Arcon-compatible combinations.
- Permit repeated book/item combinations without an arbitrary cumulative-work penalty cap.
- Preserve valid enchantment-level combination rules and max level X.
- Reject only genuinely invalid operations, such as incompatible item applicability or the explicit Silk Touch/Smelter incompatibility.
- Test the supported item + enchanted-book flow and enchanted-book + enchanted-book merging, including repeated equal-level upgrades. Do not claim reverse-slot item/book insertion is supported unless output and input consumption are explicitly implemented and tested.

## Creative inventory

Preserve the six existing material tabs exactly. Add one dedicated tab for Arcon enchantment books, with clearly named and described books. Organize books into positive, negative and complete Arcon book groups within the tab's ordering/search conventions; do not create one Creative tab per category or enchantment.

Each book must expose localized Russian and English name, effect description, level and valid item category.

## Melee weapon catalogue

The initial design contains 50 beneficial and 50 harmful candidates. Treat them as a catalogue to implement, not as 100 copies of one generic effect. Each entry must have a unique ID, localized name, description, item applicability, level range, numeric progression and an actual effect implementation. Avoid duplicate mechanics under different names.

Beneficial candidates:
- Damage/penetration: Сокрушитель, Палач, Бронебой, Разрушитель брони, Кровопускатель, Раскалыватель, Крушитель, Мясник, Уязвимое место, Последовательный удар.
- Speed/rhythm: Быстрый клинок, Молниеносность, Боевой темп, Лёгкая рука, Реакция, Неудержимый натиск, Танцующий клинок, Боевая готовность, Серия, Контратака.
- Control: Оглушение, Сбивание, Подсечка, Обезоруживание, Сдерживание, Разоружающий удар, Отбрасывающий удар, Разрыв дистанции, Тяжёлый удар, Прерывание.
- Elemental/special: Пламенный клинок, Ледяной клинок, Грозовой клинок, Ядовитое лезвие, Иссушение, Кислотный след, Рваные раны, Тёмный удар, Пожиратель, Энергетический разряд.
- Defense/resources/special: Вампиризм, Поглощение, Неутомимый боец, Опытный, Сохранность, Добивание, Охотник, Мастер клинка, Вихрь, Последний натиск.

Harmful candidates:
- Damage/accuracy: Тупое лезвие, Слабый удар, Трещины, Кривое лезвие, Плохая заточка, Хрупкая кромка, Слабый наконечник, Тяжёлый промах, Нестабильный удар, Обратное лезвие.
- Speed/control: Медленный клинок, Тяжёлая рукоять, Плохой баланс, Долгое восстановление, Тугой хват, Неуклюжесть, Сбитый ритм, Перегрузка, Слабая рукоять, Запоздалая реакция.
- Combat problems: Отдача, Самоподсечка, Открытая стойка, Потеря равновесия, Слабая защита, Плохая контратака, Неустойчивый хват, Слепой замах, Слабый замах, Открытая рука.
- Owner debuffs: Кровоточащая рукоять, Ядовитая рукоять, Обморожение, Перегрев, Иссушение владельца, Усталость, Слабость, Головокружение, Тяжёлое дыхание, Проклятая связь.
- Weapon defects: Пожиратель прочности, Ржавчина, Скользкая рукоять, Ломкий металл, Нестабильная сила, Тяжёлый наконечник, Плохая геометрия, Обратный импульс, Проклятие промаха, Ненадёжное оружие.

Before registration, reconcile overlaps (e.g. duplicate damage/speed/knockback effects) and make sure each candidate has a distinct mechanical purpose. Effects that require nonexistent stamina, blocking, disarming, or knockdown systems must be implemented with explicit Forge/Minecraft-compatible behavior or omitted with a documented reason; never ship inert enchantments.

## Quality gates

1. Python tests validate unique IDs, localization, categories, levels I–X, explicit exceptions, incompatibility rules and rarity/level tables.
2. Forge compile for Minecraft 1.20.1 / Forge 47.2.0 / Java 17.
3. Packaged-JAR validation: every registered enchantment, book, model, translation, creative-tab entry and required data entry exists; no duplicate ZIP entries; all JSON parses.
4. Runtime smoke test: dedicated Forge server reaches the Done state.
5. Client/world test checklist covers table rolls at I, III, V, VIII and X; item applicability; book appearance; anvil repeated combinations; no Too Expensive cap; negative effect stacking; all category-specific effects; save/reload.
6. Record artifact byte size and SHA-256. Report compile, package, server startup and real client/world testing separately.
7. Do not claim a finished or verified JAR until all automated gates pass. CI does not replace actual in-game tests.

## Client test checklist — bolt and shrapnel

Run in Minecraft Java 1.20.1 with Forge 47.2.0 and Java 17. Remove older Arcon JARs before installing the test build; only one JAR with mod ID `metalcore` should be present.

1. Launch a client world and confirm there is no mod-loading error or missing registry entry.
2. Open the Arcon Creative tabs. Confirm the enchantment-books tab loads and the registered crossbow bolt item is visible.
3. Put an Arcon bolt in the player's ammunition inventory, load a crossbow, fire it, and confirm the fired projectile is the Arcon bolt rather than a vanilla arrow.
4. Fire into a safe open area and let a bolt land. Confirm the projectile can be picked up and returns an Arcon bolt item.
5. Apply Shrapnel I to a crossbow through the anvil. Fire once and confirm the original projectile is replaced by three independent bolts.
6. Repeat with higher Shrapnel levels, including X. Confirm the count follows the catalogue progression (I = 3; X = 12), the fragments spread rather than overlap perfectly, and fragments do not recursively split.
7. Confirm fragments retain the crossbow's projectile-enchantment data and deal the intended half-base-damage per fragment. Compare against an otherwise identical crossbow without Shrapnel.
8. Save, leave the world, reload it, and repeat one firing/pickup test. Check the client log for errors.

Record video of the crossbow loading, firing, fragment spread, impact and pickup. A dedicated-server startup does not replace these client checks. If any step fails, keep the JAR classified as a test build and report the exact step and log.

## Release policy

- Keep this work on `feature/arcon-0.4.3-enchantment-system`.
- Do not change `main` directly.
- Open a draft PR for review when implementation and automated verification are ready.
- Do not merge the PR or publish a release without explicit user approval.


## Verified test-build status — 2026-12-24

- GitHub Actions run [51600315102](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/51600315102) succeeded on commit `5821a41a67e0ff59d17ff18330d0f727b9d25457`.
- Automated checks passed: 27 Python tests, resource generation, Forge compilation, packaged-JAR validation, and dedicated-server startup reaching the Forge `Done` state.
- Artifact: `Arcon-0.4.3.zip`, containing `Arcon-0.4.3.jar` and its SHA-256 file. JAR size: 3,869,544 bytes. SHA-256: `525b833cca84f27e5f7635c1b820d6967b37e79aa6f3d2f0c2387eff1b933ccb`.
- The packaged catalogue has 295 unique enchantment registrations and 295 Russian plus 295 English localization entries across all 11 categories.
- **Important limitation:** registration, book-tab display, table-level handling, custom anvil merging, vein mining, projectile tagging, and a core subset of hit/armor/shield effects are implemented. The full behavior of all 295 entries is not yet complete; many tool, shield, bow/crossbow and melee effects remain data-only or partial. Do not call this a finished gameplay release.
- In-game client testing, table roll behavior, repeated anvil combinations, effect stacking, and OBS review remain outstanding. Use this JAR as an initial test build only, not as final 0.4.3 release approval.
