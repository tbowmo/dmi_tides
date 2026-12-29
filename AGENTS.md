# AGENTS.md — DMI Tides

Instructions for coding agents working on this Home Assistant custom
integration.

## Objectives

- Make focused, maintainable changes that preserve the integration's existing
  behavior unless a change is requested.
- Verify repository facts before changing APIs, configuration options, or
  supported behavior. Do not invent DMI API details or Home Assistant
  requirements.
- Update directly related documentation and translations when behavior or
  user-facing text changes.

## Repository structure

- `custom_components/dmi_tides/` — Home Assistant integration.
- `custom_components/dmi_tides/api.py` — DMI Ocean Observations API client.
- `custom_components/dmi_tides/config_flow.py` — station-selection flow.
- `custom_components/dmi_tides/coordinator.py` — prediction polling and tide
  event calculation.
- `custom_components/dmi_tides/sensor.py` — sensor entities.
- `custom_components/dmi_tides/translations/` — English and Danish
  translations.
- `README.md` — installation and user documentation.

The integration domain is `dmi_tides`. Keep it consistent with the integration
directory and `manifest.json`.

## Implementation guidelines

- Follow existing Home Assistant patterns for config entries, coordinator
  updates, entity naming, unique IDs, and translations.
- Use Home Assistant's shared `aiohttp` session for network requests. Keep
  explicit timeouts and surface connection or response errors; do not silently
  substitute fabricated data.
- Treat the DMI API response shape and endpoint as external contracts. Confirm
  details from the existing client or authoritative DMI documentation before
  changing them.
- Avoid new dependencies unless they are necessary and justified. Keep
  `manifest.json` aligned with actual integration requirements.
- Do not log credentials or introduce telemetry. The current integration uses
  DMI's public API without an API key.
- Preserve translation key structure across `strings.json` and all files in
  `translations/`. Keep English and Danish translations in sync for user-facing
  strings.
- Keep changes scoped; do not reformat or refactor unrelated code.

## Validation

- Use Python 3.14, matching the integration's current syntax and CI.
- Install development tools with `python -m pip install -r requirements_test.txt`.
- Run `ruff check .`, `ruff format --check .`, and `pytest` before completing
  Python changes.
- For translation or manifest changes, validate JSON and ensure translation
  keys remain consistent.
- CI also runs Home Assistant `hassfest` and HACS repository validation.
- If a change depends on a live Home Assistant instance or DMI service, state
  what could not be verified and provide a concise manual test where useful.

## Safety and workflow

- Never add secrets, credentials, or private Home Assistant data to the
  repository.
- Do not commit, push, or merge changes unless explicitly asked.
- If an API contract, compatibility requirement, or requested behavior is
  unclear and materially affects the implementation, ask for clarification
  rather than guessing.
