# Filament Brand Library Design

## Goal

Add a local filament library to SpoolTag Studio so users can choose manufacturer profiles and save their own reusable filament settings under brand names.

## User Experience

- Add compact Brand and Profile selectors above the existing Material section.
- Selecting a built-in profile loads its ACE-compatible material, temperature, speed, and physical defaults into the existing form without forcing a color.
- Show whether a profile is built-in or personal and link built-in profiles to the manufacturer's published source where available.
- Built-in profiles are read-only. The delete control is available only for personal profiles.
- `Save as profile` opens an in-app dialog with brand and profile-name fields. Saving captures the entire current form, including color and advanced ranges.
- A duplicate personal brand/name pair can be replaced only after explicit confirmation in the dialog.
- Reading a tag clears the active library selection and labels the form as an unsaved tag profile. The user can then save it into any brand.

## Catalog

The initial catalog contains:

- All existing Anycubic material presets.
- Representative current profiles from Bambu Lab, eSUN, SUNLU, Polymaker, Prusament, Overture, ELEGOO, and Creality.
- Manufacturer values are static, bundled data. No network access is required to use the library.
- Every profile maps its product name to an existing ACE-compatible filament type. Brand and product names are local metadata and are never written to the NFC tag.

Official sources used for the initial values include:

- Bambu Lab Filament Guide: https://cdn1.bambulab.com/filament/filament-guide/bcv8wbl4hj/filament-guide-en.pdf
- eSUN product manual: https://www.esun3d.com/uploads/eSUN-3D-Product-Manual2024.pdf
- SUNLU general filament guide: https://www.sunlu.com/wiki/general-filament
- Polymaker product pages: https://polymaker.com/
- Prusament product pages: https://www.prusa3d.com/category/prusament/
- Overture technical data sheets: https://wiki.overture3d.com/
- ELEGOO filament product pages: https://www.elegoo.com/collections/3d-printing
- Creality filament settings: https://store.creality.com/blogs/basics/3d-printing-retraction

## Persistence

- Store personal profiles in `filament-profiles.json` beside the existing `settings.json` application settings file.
- Use schema version `1` and an atomic temporary-file replacement.
- Each personal profile has an immutable UUID, trimmed brand and name, and a normalized copy of the form data.
- Invalid, corrupt, or unsupported files load as an empty personal library without preventing application startup.
- A save or delete updates every connected client with the refreshed merged library.

## Validation

- Brand and profile names are required, trimmed, and limited to 60 characters.
- Personal brand/name pairs are case-insensitively unique.
- Saved form data must use a supported ACE filament type, a six-digit hex color, numeric temperature and speed fields, and minimum values no greater than their maximums.
- Requests cannot modify or delete built-in profiles.

## Compatibility

- Existing tag read/write behavior and tag encoding remain unchanged.
- Existing `settings.json` content remains compatible.
- The feature works without a reader connected and in both light and dark themes.

