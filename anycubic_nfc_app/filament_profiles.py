from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import re
from typing import Any
from uuid import uuid4

from .filaments import FILAMENT_PRESETS
from .settings import config_dir


ANYCUBIC_SOURCE = "https://store.anycubic.com/collections/filaments"
BAMBU_SOURCE = "https://cdn1.bambulab.com/filament/filament-guide/bcv8wbl4hj/filament-guide-en.pdf"
ESUN_SOURCE = "https://www.esun3d.com/uploads/eSUN-3D-Product-Manual2024.pdf"
SUNLU_SOURCE = "https://www.sunlu.com/wiki/general-filament"
POLYMAKER_SOURCE = "https://polymaker.com/"
PRUSAMENT_SOURCE = "https://www.prusa3d.com/category/prusament/"
OVERTURE_SOURCE = "https://wiki.overture3d.com/pla_professional_tds.pdf"
ELEGOO_SOURCE = "https://www.elegoo.com/collections/3d-printing/products/petg-pro-filament-1-75mm-colored-1kg"
CREALITY_SOURCE = "https://store.creality.com/blogs/basics/3d-printing-retraction"


def _data(
    filament_type: str,
    nozzle_min: int,
    nozzle_max: int,
    bed_min: int,
    bed_max: int,
    speed_min: int | None = None,
    speed_max: int | None = None,
) -> dict[str, Any]:
    range_a: dict[str, int] = {
        "nozzle_min": nozzle_min,
        "nozzle_max": nozzle_max,
    }
    if speed_min is not None:
        range_a["speed_min"] = speed_min
    if speed_max is not None:
        range_a["speed_max"] = speed_max
    return {
        "type": filament_type,
        "range_a": range_a,
        "bed_min": bed_min,
        "bed_max": bed_max,
        "diameter": 1.75,
        "length": 330,
        "weight": 1000,
    }


def _builtin(
    brand: str,
    name: str,
    data: dict[str, Any],
    source_url: str,
) -> dict[str, Any]:
    profile_id = f"builtin:{brand.lower().replace(' ', '-')}:{name.lower().replace(' ', '-')}"
    return {
        "id": profile_id,
        "brand": brand,
        "name": name,
        "kind": "builtin",
        "source_url": source_url,
        "data": data,
    }


_MANUFACTURER_PROFILES = [
    _builtin("Bambu Lab", "PLA Basic", _data("PLA Basic", 190, 230, 35, 65, 0, 300), BAMBU_SOURCE),
    _builtin("Bambu Lab", "PETG HF", _data("PETG", 230, 260, 60, 80, 0, 300), BAMBU_SOURCE),
    _builtin("Bambu Lab", "ABS", _data("ABS", 240, 280, 90, 100, 0, 300), BAMBU_SOURCE),
    _builtin("Bambu Lab", "ASA", _data("ASA", 240, 280, 90, 100, 0, 300), BAMBU_SOURCE),
    _builtin("Bambu Lab", "TPU 95A HF", _data("TPU 95A", 220, 240, 45, 65, 0, 200), BAMBU_SOURCE),
    _builtin("Bambu Lab", "PC", _data("PC", 260, 290, 30, 45, 0, 300), BAMBU_SOURCE),
    _builtin("Bambu Lab", "PLA-CF", _data("PLA-CF", 210, 240, 60, 80, 0, 250), BAMBU_SOURCE),
    _builtin("Bambu Lab", "PETG-CF", _data("PETG-CF", 240, 270, 70, 100, 0, 200), BAMBU_SOURCE),
    _builtin("eSUN", "ePLA+ HS", _data("PLA+", 210, 230, 45, 60, 40, 350), ESUN_SOURCE),
    _builtin("eSUN", "ePETG+ HS", _data("PETG", 230, 260, 60, 80, 40, 300), ESUN_SOURCE),
    _builtin("eSUN", "eABS+ HS", _data("ABS", 240, 270, 90, 110, 40, 300), ESUN_SOURCE),
    _builtin("eSUN", "eTPU-95A", _data("TPU 95A", 220, 250, 45, 60, 20, 50), ESUN_SOURCE),
    _builtin("SUNLU", "PLA+", _data("PLA+", 205, 245, 50, 60), SUNLU_SOURCE),
    _builtin("SUNLU", "PETG", _data("PETG", 240, 260, 50, 70), SUNLU_SOURCE),
    _builtin("SUNLU", "PETG 2.0", _data("PETG", 230, 270, 70, 80, 50, 200), SUNLU_SOURCE),
    _builtin("SUNLU", "ABS", _data("ABS", 250, 290, 80, 100), SUNLU_SOURCE),
    _builtin("Polymaker", "PolyLite PLA", _data("PLA Basic", 190, 230, 25, 60, 30, 70), POLYMAKER_SOURCE),
    _builtin("Polymaker", "Polymaker PETG", _data("PETG", 240, 260, 60, 70, 0, 300), POLYMAKER_SOURCE),
    _builtin("Polymaker", "PolyLite PETG", _data("PETG", 230, 260, 70, 80, 30, 50), POLYMAKER_SOURCE),
    _builtin("Prusament", "PLA", _data("PLA Basic", 215, 215, 50, 60), PRUSAMENT_SOURCE),
    _builtin("Prusament", "PETG", _data("PETG", 240, 260, 70, 90), PRUSAMENT_SOURCE),
    _builtin("Prusament", "ASA", _data("ASA", 255, 265, 105, 115), PRUSAMENT_SOURCE),
    _builtin("Prusament", "PC Blend", _data("PC", 265, 285, 100, 120), PRUSAMENT_SOURCE),
    _builtin("Overture", "PLA Professional", _data("PLA+", 190, 220, 25, 60, 40, 70), OVERTURE_SOURCE),
    _builtin("ELEGOO", "PETG PRO", _data("PETG", 230, 260, 65, 75, 40, 100), ELEGOO_SOURCE),
    _builtin("Creality", "Hyper PLA", _data("PLA High Speed", 190, 230, 0, 60, 40, 100), CREALITY_SOURCE),
    _builtin("Creality", "CR-PETG", _data("PETG", 230, 250, 60, 100, 40, 80), CREALITY_SOURCE),
    _builtin("Creality", "CR-ABS", _data("ABS", 220, 260, 90, 110, 40, 80), CREALITY_SOURCE),
    _builtin("Creality", "HP-TPU", _data("TPU 95A", 200, 220, 0, 60, 30, 120), CREALITY_SOURCE),
]

_PROFILE_SCHEMA_VERSION = 1
_NAME_LIMIT = 60
_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
_RANGE_FIELDS = ("speed_min", "speed_max", "nozzle_min", "nozzle_max")


def get_builtin_profiles() -> list[dict[str, Any]]:
    anycubic_profiles = [
        _builtin("Anycubic", name, deepcopy(data), ANYCUBIC_SOURCE)
        for name, data in FILAMENT_PRESETS.items()
    ]
    return deepcopy(anycubic_profiles + _MANUFACTURER_PROFILES)


def _profiles_path(path: Path | None) -> Path:
    return path if path is not None else config_dir() / "filament-profiles.json"


def _clean_name(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text.")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} is required.")
    if len(cleaned) > _NAME_LIMIT:
        raise ValueError(f"{label} must be {_NAME_LIMIT} characters or fewer.")
    return cleaned


def _number(value: Any, label: str, minimum: float, maximum: float) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a number.")
    if value < minimum or value > maximum:
        raise ValueError(f"{label} is outside the supported range.")
    return value


def _normalize_range(value: Any, label: str, required_nozzle: bool = False) -> dict[str, int | float]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} is required.")
    result: dict[str, int | float] = {}
    for field in _RANGE_FIELDS:
        candidate = value.get(field)
        if candidate in (None, ""):
            continue
        maximum = 400 if field.startswith("nozzle") else 5000
        result[field] = _number(candidate, f"{label} {field}", 0, maximum)
    if required_nozzle and not {"nozzle_min", "nozzle_max"}.issubset(result):
        raise ValueError("The primary nozzle range is required.")
    for minimum_field, maximum_field in (
        ("speed_min", "speed_max"),
        ("nozzle_min", "nozzle_max"),
    ):
        if minimum_field in result and maximum_field in result:
            if result[minimum_field] > result[maximum_field]:
                raise ValueError(f"{label} minimum cannot exceed maximum.")
    return result


def _normalize_data(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("Profile data is required.")
    filament_type = data.get("type")
    if filament_type not in FILAMENT_PRESETS:
        raise ValueError("The filament type is not supported by ACE tags.")
    color = data.get("color")
    if not isinstance(color, str) or not _COLOR_PATTERN.fullmatch(color):
        raise ValueError("Color must be a six-digit hex value.")

    result: dict[str, Any] = {
        "type": filament_type,
        "color": color.lower(),
        "range_a": _normalize_range(data.get("range_a"), "Range 1", required_nozzle=True),
        "bed_min": _number(data.get("bed_min"), "Bed minimum", 0, 200),
        "bed_max": _number(data.get("bed_max"), "Bed maximum", 0, 200),
        "diameter": _number(data.get("diameter", 1.75), "Diameter", 0.1, 10),
        "length": _number(data.get("length", 330), "Length", 1, 100000),
        "weight": _number(data.get("weight", 1000), "Weight", 1, 100000),
    }
    if result["bed_min"] > result["bed_max"]:
        raise ValueError("Bed minimum cannot exceed maximum.")
    for range_name in ("b", "c"):
        value = data.get(f"range_{range_name}")
        if value:
            normalized = _normalize_range(value, f"Range {2 if range_name == 'b' else 3}")
            if normalized:
                result[f"range_{range_name}"] = normalized
    return result


def _normalize_stored_profile(profile: Any) -> dict[str, Any]:
    if not isinstance(profile, dict):
        raise ValueError("Invalid profile entry.")
    profile_id = profile.get("id")
    if not isinstance(profile_id, str) or not profile_id.startswith("custom:"):
        raise ValueError("Invalid profile identifier.")
    return {
        "id": profile_id,
        "brand": _clean_name(profile.get("brand"), "Brand"),
        "name": _clean_name(profile.get("name"), "Profile name"),
        "kind": "custom",
        "data": _normalize_data(profile.get("data")),
    }


def load_custom_profiles(path: Path | None = None) -> list[dict[str, Any]]:
    profile_path = _profiles_path(path)
    try:
        document = json.loads(profile_path.read_text(encoding="utf-8"))
        if document.get("schema_version") != _PROFILE_SCHEMA_VERSION:
            return []
        profiles = document.get("profiles")
        if not isinstance(profiles, list):
            return []
        normalized = [_normalize_stored_profile(profile) for profile in profiles]
        keys = {(item["brand"].casefold(), item["name"].casefold()) for item in normalized}
        if len(keys) != len(normalized):
            return []
        return normalized
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError, AttributeError):
        return []


def _write_custom_profiles(profiles: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".tmp")
    document = {"schema_version": _PROFILE_SCHEMA_VERSION, "profiles": profiles}
    temporary_path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    temporary_path.replace(path)


def save_custom_profile(
    brand: str,
    name: str,
    data: dict[str, Any],
    overwrite: bool = False,
    path: Path | None = None,
) -> dict[str, Any]:
    clean_brand = _clean_name(brand, "Brand")
    clean_profile_name = _clean_name(name, "Profile name")
    normalized_data = _normalize_data(data)
    profile_path = _profiles_path(path)
    profiles = load_custom_profiles(profile_path)
    key = (clean_brand.casefold(), clean_profile_name.casefold())
    existing_index = next(
        (
            index
            for index, profile in enumerate(profiles)
            if (profile["brand"].casefold(), profile["name"].casefold()) == key
        ),
        None,
    )
    if existing_index is not None and not overwrite:
        raise FileExistsError("A profile with that brand and name already exists.")

    profile = {
        "id": profiles[existing_index]["id"] if existing_index is not None else f"custom:{uuid4()}",
        "brand": clean_brand,
        "name": clean_profile_name,
        "kind": "custom",
        "data": normalized_data,
    }
    if existing_index is None:
        profiles.append(profile)
    else:
        profiles[existing_index] = profile
    _write_custom_profiles(profiles, profile_path)
    return deepcopy(profile)


def delete_custom_profile(profile_id: str, path: Path | None = None) -> bool:
    if not isinstance(profile_id, str) or not profile_id.startswith("custom:"):
        return False
    profile_path = _profiles_path(path)
    profiles = load_custom_profiles(profile_path)
    remaining = [profile for profile in profiles if profile["id"] != profile_id]
    if len(remaining) == len(profiles):
        return False
    _write_custom_profiles(remaining, profile_path)
    return True


def get_profile_library(path: Path | None = None) -> list[dict[str, Any]]:
    return get_builtin_profiles() + load_custom_profiles(path)
