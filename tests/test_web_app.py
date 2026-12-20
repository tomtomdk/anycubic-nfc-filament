import json

import anycubic_nfc_app.web_app as web_app
from anycubic_nfc_app.web_app import app, socketio


def profile_data(color="#e6322b"):
    return {
        "type": "PLA+",
        "color": color,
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


def event_payload(messages, name):
    return next(message["args"][0] for message in messages if message["name"] == name)


def test_root_is_self_contained_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "profile_store_path", tmp_path / "filament-profiles.json")
    response = app.test_client().get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "SpoolTag Studio" in html
    assert 'id="readerSelect"' in html
    assert 'id="themeToggle"' in html
    assert 'id="writeButton"' in html
    assert "spooltag-theme" in html
    assert "window.FILAMENT_LIBRARY" in html
    assert '"brand": "Anycubic"' in html
    assert "cdn.jsdelivr.net" not in html
    assert "code.jquery.com" not in html


def test_root_exposes_accessible_filament_library_controls(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "profile_store_path", tmp_path / "filament-profiles.json")
    html = app.test_client().get("/").get_data(as_text=True)

    assert 'id="brandSelect"' in html
    assert 'id="profileSelect"' in html
    assert 'id="profileMeta"' in html
    assert 'id="profileSource"' in html
    assert 'id="saveProfileButton"' in html
    assert 'aria-label="Save current settings as a profile"' in html
    assert 'id="deleteProfileButton"' in html
    assert 'aria-label="Delete personal profile"' in html
    assert 'id="saveProfileModal"' in html
    assert 'role="dialog"' in html
    assert 'aria-modal="true"' in html
    assert 'aria-labelledby="saveProfileTitle"' in html
    assert 'id="saveProfileForm"' in html
    assert 'id="profileBrandInput"' in html
    assert 'maxlength="60"' in html
    assert 'id="profileNameInput"' in html
    assert 'id="confirmSaveProfile"' in html
    assert 'id="cancelSaveProfile"' in html


def test_socket_reports_reader_inventory():
    client = socketio.test_client(app)
    client.get_received()
    client.emit("ping")

    messages = client.get_received()
    state = next(message["args"][0] for message in messages if message["name"] == "nfc_state")
    assert set(state) == {
        "reader_connected", "selected_reader", "active_reader", "readers", "busy", "updates"
    }
    assert isinstance(state["readers"], list)
    assert state["updates"]["current_version"] == "0.3.1"
    assert isinstance(state["updates"]["automatic"], bool)
    client.disconnect()


def test_socket_saves_and_deletes_personal_profile(tmp_path, monkeypatch):
    path = tmp_path / "filament-profiles.json"
    monkeypatch.setattr(web_app, "profile_store_path", path)
    client = socketio.test_client(app)
    client.get_received()

    client.emit("save_profile", {
        "brand": "Workshop",
        "name": "Everyday PLA",
        "data": profile_data(),
    })
    messages = client.get_received()
    result = event_payload(messages, "profile_saved")
    library = event_payload(messages, "profile_library")

    assert result["success"] is True
    assert result["profile"]["kind"] == "custom"
    assert library[-1] == result["profile"]
    assert json.loads(path.read_text(encoding="utf-8"))["profiles"] == [result["profile"]]

    client.emit("delete_profile", {"id": result["profile"]["id"]})
    messages = client.get_received()
    deleted = event_payload(messages, "profile_deleted")
    library = event_payload(messages, "profile_library")

    assert deleted == {"success": True, "id": result["profile"]["id"]}
    assert all(profile["id"] != result["profile"]["id"] for profile in library)
    client.disconnect()


def test_socket_requires_explicit_duplicate_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "profile_store_path", tmp_path / "filament-profiles.json")
    client = socketio.test_client(app)
    client.get_received()
    payload = {"brand": "eSUN", "name": "PLA Plus", "data": profile_data()}

    client.emit("save_profile", payload)
    original = event_payload(client.get_received(), "profile_saved")["profile"]
    client.emit("save_profile", {**payload, "brand": "ESUN", "name": "pla plus"})
    duplicate = event_payload(client.get_received(), "profile_saved")

    assert duplicate["success"] is False
    assert duplicate["duplicate"] is True

    client.emit("save_profile", {
        **payload,
        "brand": "ESUN",
        "name": "pla plus",
        "data": profile_data("#212721"),
        "overwrite": True,
    })
    replaced = event_payload(client.get_received(), "profile_saved")["profile"]

    assert replaced["id"] == original["id"]
    assert replaced["data"]["color"] == "#212721"
    client.disconnect()


def test_socket_rejects_malformed_profile_requests_without_writing(tmp_path, monkeypatch):
    path = tmp_path / "filament-profiles.json"
    monkeypatch.setattr(web_app, "profile_store_path", path)
    client = socketio.test_client(app)
    client.get_received()

    client.emit("save_profile", {"brand": "Brand", "name": "Broken", "data": {}})
    save_result = event_payload(client.get_received(), "profile_saved")
    client.emit("delete_profile", {"id": "builtin:anycubic:pla-basic"})
    delete_result = event_payload(client.get_received(), "profile_deleted")

    assert save_result["success"] is False
    assert save_result["duplicate"] is False
    assert save_result["message"]
    assert delete_result["success"] is False
    assert delete_result["message"]
    assert not path.exists()
    client.disconnect()
