# Filament Brand Library Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add bundled manufacturer filament profiles and persistent user profiles grouped by brand.

**Architecture:** A focused `filament_profiles.py` module owns bundled catalog generation, validation, and atomic personal-profile persistence. Flask-SocketIO exposes save/delete operations and serves a merged library to the existing single-page desktop UI, which adds compact selectors and an in-app save dialog without changing NFC encoding.

**Tech Stack:** Python 3, Flask, Flask-SocketIO, vanilla JavaScript, CSS, pytest

**Spec:** `docs/superpowers/specs/2026-12-20-filament-brand-library-design.md`

## Global Constraints

- Personal profiles use schema version `1` in `filament-profiles.json` beside `settings.json`.
- Built-in profiles are read-only and usable without network access.
- Brand/profile metadata is never written to NFC tags.
- Existing settings and tag workflows remain backward compatible.
- UI must support light/dark themes and narrow layouts.

## Review Focus

- Corrupt or unsupported profile files must not prevent startup.
- Duplicate names differing only in case must require overwrite and retain one stable profile.
- Malformed Socket.IO payloads must return user-facing errors without changing disk state.
- A tag read must not remain associated with the previously selected library profile.
- Long brand/profile names must remain usable without overflowing compact controls.

---

### Task 1: Profile Catalog And Persistence

**Files:**
- Create: `anycubic_nfc_app/filament_profiles.py`
- Create: `tests/test_filament_profiles.py`
- Modify: `anycubic_nfc_app/settings.py`

**Interfaces:**
- Produces: `get_builtin_profiles() -> list[dict[str, Any]]`, `load_custom_profiles(path: Path | None = None) -> list[dict[str, Any]]`, `save_custom_profile(brand: str, name: str, data: dict[str, Any], overwrite: bool = False, path: Path | None = None) -> dict[str, Any]`, `delete_custom_profile(profile_id: str, path: Path | None = None) -> bool`, and `get_profile_library(path: Path | None = None) -> list[dict[str, Any]]`.

- [ ] Write catalog tests asserting all nine brands exist, built-ins use supported tag types, manufacturer profiles have valid ranges and source URLs, and Anycubic exposes every existing preset.
- [ ] Run `pytest tests/test_filament_profiles.py -v` and verify the import fails because the module does not exist.
- [ ] Implement bundled profiles and shared config-path access.
- [ ] Write persistence tests for empty/missing/corrupt files, atomic schema-1 output, trimming, validation, case-insensitive collision, explicit overwrite, stable UUID on overwrite, and delete behavior.
- [ ] Run the focused tests and verify they fail for missing persistence behavior.
- [ ] Implement validation and atomic storage, then run `pytest tests/test_filament_profiles.py -v` and the full `pytest -q` suite.
- [ ] Commit catalog and persistence.

### Task 2: Socket API And Page Bootstrap

**Files:**
- Modify: `anycubic_nfc_app/web_app.py`
- Modify: `anycubic_nfc_app/templates/root.html`
- Modify: `tests/test_web_app.py`

**Interfaces:**
- Consumes: Task 1 profile-library functions.
- Produces: bootstrap `window.FILAMENT_LIBRARY`; Socket.IO events `save_profile`/`profile_saved`, `delete_profile`/`profile_deleted`, and `profile_library` payloads.

- [ ] Add failing page and Socket.IO tests for bootstrap data, successful save/delete, duplicate confirmation, malformed payloads, and built-in delete rejection.
- [ ] Run focused tests and verify expected failures.
- [ ] Implement the route bootstrap and guarded socket handlers with refreshed merged-library broadcasts.
- [ ] Run `pytest tests/test_web_app.py -v` and full `pytest -q`.
- [ ] Commit the backend API.

### Task 3: Library User Interface

**Files:**
- Modify: `anycubic_nfc_app/templates/root.html`
- Modify: `anycubic_nfc_app/static/script/app.js`
- Modify: `anycubic_nfc_app/static/style.css`
- Modify: `tests/test_web_app.py`

**Interfaces:**
- Consumes: Task 2 bootstrap data and Socket.IO events.
- Produces: brand/profile selection, built-in source metadata, save/replace dialog, personal-profile deletion, and unsaved tag state.

- [ ] Add failing DOM-contract tests for all new controls and dialog accessibility attributes.
- [ ] Run focused tests and verify expected failures.
- [ ] Add semantic HTML for the library controls and save dialog.
- [ ] Implement library grouping, selection, form loading, save/replace/delete flows, and tag-read deselection in JavaScript.
- [ ] Add responsive light/dark styling with stable compact control dimensions and no nested cards.
- [ ] Run focused tests and full `pytest -q`.
- [ ] Launch the app and inspect desktop and narrow screenshots for overflow, dialog usability, theme coverage, and unchanged tag controls.
- [ ] Commit the UI.

### Task 4: Documentation, Version, And Packaging

**Files:**
- Modify: `README.md`
- Modify: `anycubic_nfc_app/version.py`
- Modify: packaging output under `dist/`

**Interfaces:**
- Consumes: completed library feature.
- Produces: documented version `0.4.0` and installable artifacts.

- [ ] Add failing version assertion and update user documentation for built-in/personal profiles and storage locations.
- [ ] Set application version to `0.4.0`; run the focused version test and full `pytest -q`.
- [ ] Build Windows portable and installer artifacts, then run their available smoke checks.
- [ ] Build Linux packages when the configured build environment is available and verify package metadata/launch command.
- [ ] Commit documentation, version, and verified packaging metadata.

## Final Verification

- Run `pytest -q`; expected: all tests pass.
- Run the Windows build command; expected: exit `0` and versioned portable/installer artifacts.
- Inspect `git diff --check`; expected: no whitespace errors.
- Confirm `git status --short` contains only intended files and generated release artifacts.

