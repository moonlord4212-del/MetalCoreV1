#!/usr/bin/env python3
"""One-time export of the currently verified legacy alloy texture mapping."""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_catalog
from texture_overlays import (
    EXPECTED_ALLOY_ARCHIVE_SHA256,
    _build_alloy_mapping,
)

def main() -> None:
    catalogue = generate_catalog.make_catalog()
    archive_path = ROOT / "assets/texture_packs/ARCON_SPLAVY_250.zip"
    with zipfile.ZipFile(archive_path, "r") as archive:
        mapping = _build_alloy_mapping(
            archive.read("spisok.txt").decode("utf-8"),
            catalogue["metals"],
            catalogue["alloys"],
        )

    payload = {
        "schema_version": 1,
        "catalogue": "alloy_texture_sources",
        "archive_sha256": EXPECTED_ALLOY_ARCHIVE_SHA256,
        "entries": [
            {"source": source, "alloy_id": alloy_id}
            for source, alloy_id in sorted(mapping.items())
        ],
    }
    print("BEGIN_LEGACY_ALLOY_TEXTURE_MAP")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print("END_LEGACY_ALLOY_TEXTURE_MAP")

if __name__ == "__main__":
    main()
