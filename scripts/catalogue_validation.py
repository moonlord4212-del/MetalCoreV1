"""Shared validation helpers for authored JSON catalogues.

Family-specific loaders keep ownership of their schemas and domain rules;
this module validates only structures and properties shared across families.
"""
import json
import math
import re
from pathlib import Path


_ROOT_FIELDS = {"schema_version", "catalogue", "entries"}
_VALID_STABLE_ID = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
_VALID_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
_VALID_TOOL_TIERS = {"wood", "stone", "iron", "diamond", "netherite"}


def load_catalogue_document(path, catalogue_name, required_root_fields):
    """Read JSON and enforce a caller-defined exact root-field set."""
    path = Path(path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {catalogue_name} catalogue {path}: {exc}") from exc

    if not isinstance(payload, dict):
        raise ValueError(f"invalid {catalogue_name} catalogue {path}: root must be an object")

    required = set(required_root_fields)
    if set(payload) != required:
        unknown = sorted(set(payload) - required)
        missing = sorted(required - set(payload))
        raise ValueError(
            f"invalid {catalogue_name} catalogue {path}: "
            f"unknown root fields={unknown}, missing root fields={missing}"
        )
    return payload


def load_catalogue_entries(path, catalogue_name, schema_version):
    """Read a standard catalogue document and return its entries."""
    payload = load_catalogue_document(
        path, catalogue_name, ("schema_version", "catalogue", "entries")
    )
    if type(payload["schema_version"]) is not int or payload["schema_version"] != schema_version:
        raise ValueError(
            f"invalid {catalogue_name} catalogue {path}: "
            f"unsupported schema_version {payload['schema_version']!r}"
        )
    if payload["catalogue"] != catalogue_name:
        raise ValueError(
            f"invalid {catalogue_name} catalogue {path}: "
            f"catalogue must be {catalogue_name!r}"
        )
    if not isinstance(payload["entries"], list):
        raise ValueError(f"invalid {catalogue_name} catalogue {path}: entries must be a list")
    return payload["entries"]


def validate_catalogue_entry(
    entry, path, catalogue_name, index, required_fields, string_fields, seen_ids
):
    """Validate a record's exact shape and stable identity; return its ID."""
    prefix = f"invalid {catalogue_name} catalogue {path}: entry {index}"
    if not isinstance(entry, dict):
        raise ValueError(f"{prefix} must be an object")

    required = set(required_fields)
    if set(entry) != required:
        unknown = sorted(set(entry) - required)
        missing = sorted(required - set(entry))
        raise ValueError(f"{prefix} unknown fields={unknown}, missing fields={missing}")

    for field in string_fields:
        value = entry[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{prefix} field {field} must be a non-empty string")

    ident = entry["id"]
    if not _VALID_STABLE_ID.fullmatch(ident):
        raise ValueError(f"{prefix} has invalid stable id {ident!r}")
    if ident in seen_ids:
        raise ValueError(f"invalid {catalogue_name} catalogue {path}: duplicate id {ident!r}")
    seen_ids.add(ident)
    return ident


def validate_positive_finite_number(value, path, catalogue_name, ident, field):
    """Require a numeric value greater than zero, excluding booleans and infinities."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(
            f"invalid {catalogue_name} catalogue {path}: "
            f"entry {ident} field {field} must be a positive finite number"
        )


def validate_ore_properties(entry, path, catalogue_name, ident):
    """Validate ore-generation and ore-block properties shared by both families."""
    prefix = f"invalid {catalogue_name} catalogue {path}: entry {ident}"

    if not _VALID_COLOR.fullmatch(entry["color"]):
        raise ValueError(f"{prefix} has invalid color {entry['color']!r}")
    if entry["tool_tier"] not in _VALID_TOOL_TIERS:
        raise ValueError(f"{prefix} has invalid tool_tier {entry['tool_tier']!r}")

    for field in ("attempts", "rarity"):
        value = entry[field]
        if type(value) is not int or value < 1:
            raise ValueError(f"{prefix} field {field} must be a positive integer")

    for field in ("hardness", "resistance"):
        validate_positive_finite_number(entry[field], path, catalogue_name, ident, field)
