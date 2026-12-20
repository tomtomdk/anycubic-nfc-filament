import json

import pytest

from anycubic_nfc_app.filament_profiles import (
    delete_custom_profile,
    get_builtin_profiles,
    get_profile_library,
    load_custom_profiles,
    save_custom_profile,
)
from anycubic_nfc_app.filaments import FILAMENT_PRESETS


EXPECTED_BRANDS = {
    "Anycubic",
    "Bambu Lab",
    "eSUN",
    "SUNLU",
    "Polymaker",
    "Prusament",
    "Overture",
    "ELEGOO",
    "Creality",
}


def sample_profile_data(**overrides):
    data = {
        "type": "PLA+",
        "color": "#e6322b",
        "range_a": {
            "speed_min": 40,
            "speed_max": 100,
            "nozzle_min": 200,
            "nozzle_max": 220,
        },
        "bed_min": 50,
        "bed_max": 60,
        "diameter": 1.75,
        "length": 330,
        "weight": 1000,
    }
    data.update(overrides)
    return data


def test_builtin_catalog_covers_major_brands_with_valid_tag_profiles():
    profiles = get_builtin_profiles()

    assert {profile["brand"] for profile in profiles} == EXPECTED_BRANDS
    assert all(profile["kind"] == "builtin" for profile in profiles)
    assert all(profile["data"]["type"] in FILAMENT_PRESETS for profile in profiles)
    assert all(profile["source_url"].startswith("https://") for profile in profiles)
    assert all(profile["data"]["range_a"]["nozzle_min"] <= profile["data"]["range_a"]["nozzle_max"] for profile in profiles)
    assert all(profile["data"]["bed_min"] <= profile["data"]["bed_max"] for profile in profiles)


def test_anycubic_builtin_catalog_retains_every_existing_preset():
    anycubic_names = {
        profile["name"]
        for profile in get_builtin_profiles()
        if profile["brand"] == "Anycubic"
    }

    assert anycubic_names == set(FILAMENT_PRESETS)


def test_missing_corrupt_and_unsupported_profile_files_load_empty(tmp_path):
    path = tmp_path / "filament-profiles.json"
    assert load_custom_profiles(path) == []

    path.write_text("not json", encoding="utf-8")
    assert load_custom_profiles(path) == []

    path.write_text(json.dumps({"schema_version": 99, "profiles": []}), encoding="utf-8")
    assert load_custom_profiles(path) == []


def test_save_writes_normalized_schema_atomically(tmp_path):
    path = tmp_path / "filament-profiles.json"

    saved = save_custom_profile("  My Brand  ", "  Everyday PLA  ", sample_profile_data(), path=path)
    document = json.loads(path.read_text(encoding="utf-8"))

    assert saved["brand"] == "My Brand"
    assert saved["name"] == "Everyday PLA"
    assert saved["kind"] == "custom"
    assert document == {"schema_version": 1, "profiles": [saved]}
    assert not path.with_suffix(".tmp").exists()


@pytest.mark.parametrize(
    ("brand", "name", "data"),
    [
        (" ", "Profile", sample_profile_data()),
        ("Brand", " ", sample_profile_data()),
        ("Brand", "x" * 61, sample_profile_data()),
        ("Brand", "Profile", sample_profile_data(type="Nylon")),
        ("Brand", "Profile", sample_profile_data(color="red")),
        ("Brand", "Profile", sample_profile_data(bed_min=80, bed_max=60)),
        (
            "Brand",
            "Profile",
            sample_profile_data(range_a={"nozzle_min": 230, "nozzle_max": 200}),
        ),
    ],
)
def test_save_rejects_invalid_profile_without_writing(tmp_path, brand, name, data):
    path = tmp_path / "filament-profiles.json"

    with pytest.raises(ValueError):
        save_custom_profile(brand, name, data, path=path)

    assert not path.exists()


def test_duplicate_name_requires_overwrite_and_retains_profile_id(tmp_path):
    path = tmp_path / "filament-profiles.json"
    original = save_custom_profile("eSUN", "PLA Plus", sample_profile_data(), path=path)

    with pytest.raises(FileExistsError):
        save_custom_profile("ESUN", "pla plus", sample_profile_data(color="#212721"), path=path)

    replaced = save_custom_profile(
        "ESUN",
        "pla plus",
        sample_profile_data(color="#212721"),
        overwrite=True,
        path=path,
    )

    assert replaced["id"] == original["id"]
    assert replaced["data"]["color"] == "#212721"
    assert load_custom_profiles(path) == [replaced]


def test_delete_only_removes_existing_custom_profile(tmp_path):
    path = tmp_path / "filament-profiles.json"
    saved = save_custom_profile("Brand", "Profile", sample_profile_data(), path=path)

    assert delete_custom_profile("builtin:anycubic:pla-basic", path) is False
    assert delete_custom_profile("missing", path) is False
    assert delete_custom_profile(saved["id"], path) is True
    assert load_custom_profiles(path) == []


def test_merged_library_appends_valid_custom_profiles(tmp_path):
    path = tmp_path / "filament-profiles.json"
    saved = save_custom_profile("Local Brand", "Workshop PLA", sample_profile_data(), path=path)

    library = get_profile_library(path)

    assert library[-1] == saved
    assert library[-1]["kind"] == "custom"
