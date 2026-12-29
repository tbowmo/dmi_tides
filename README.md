# DMI Tides

The DMI Tides custom integration provides tide predictions from the Danish
Meteorological Institute (DMI) for a selected tide station. It uses DMI's
public Ocean Observations API and does not require an API key.

## Installation

### HACS

If this repository is available in the HACS store, open **HACS > Integrations**,
search for **DMI Tides**, and download it.

To install it before it is listed in the store:

1. Open **HACS > Integrations**.
2. Open the menu and select **Custom repositories**.
3. Add `https://github.com/tbowmo/dmi_tides` with the category **Integration**.
4. Find **DMI Tides** in HACS and download it.
5. Restart Home Assistant.

### Manual installation

Copy the `custom_components/dmi_tides` directory into the `custom_components`
directory of your Home Assistant configuration, then restart Home Assistant.

## Configuration

After restarting, go to **Settings > Devices & services > Add integration** and
select **DMI Tides**. Choose the tide station to monitor. The station closest to
your configured Home Assistant home location is highlighted and selected by
default.

## Sensors

The integration creates these sensors for the selected station:

- Previous high tide
- Previous low tide
- Next high tide
- Next low tide
- Tide direction (rising, falling, or steady)

Tide predictions are refreshed every 15 minutes. The integration requires an
internet connection to reach DMI's API.

## Removal

Remove **DMI Tides** from **Settings > Devices & services**. For a manual
installation, also delete `custom_components/dmi_tides` and restart Home
Assistant.

## Development

Development checks use Python 3.14. Set up a virtual environment and install
the test tools:

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements_test.txt
```

Run the checks before submitting changes:

```sh
ruff check .
ruff format --check .
pytest
```
