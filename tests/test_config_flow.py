"""Tests for the DMI Tides config flow."""

from unittest.mock import AsyncMock

import aiohttp
from homeassistant.config_entries import SOURCE_USER

from custom_components.dmi_tides.api import Station
from custom_components.dmi_tides.config_flow import DmiTideApi
from custom_components.dmi_tides.const import (
    CONF_STATION_ID,
    CONF_STATION_NAME,
    DOMAIN,
)


async def test_user_flow_creates_entry_for_selected_station(hass, monkeypatch) -> None:
    """Selecting a fetched station creates a config entry for that station."""
    station = Station("station-1", "Aarhus", 56.1, 10.2)
    get_stations = AsyncMock(return_value=[station])
    monkeypatch.setattr(DmiTideApi, "async_get_stations", get_stations)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] == "form"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={CONF_STATION_ID: station.id}
    )

    assert result["type"] == "create_entry"
    assert result["title"] == station.name
    assert result["data"] == {
        CONF_STATION_ID: station.id,
        CONF_STATION_NAME: station.name,
    }
    get_stations.assert_awaited_once()


async def test_user_flow_reports_connection_error(hass, monkeypatch) -> None:
    """A DMI connection failure is presented as a config-flow error."""
    get_stations = AsyncMock(side_effect=aiohttp.ClientError)
    monkeypatch.setattr(DmiTideApi, "async_get_stations", get_stations)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}
    get_stations.assert_awaited_once()
