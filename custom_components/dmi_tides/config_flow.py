"""Config flow for DMI Tides."""

import logging
from math import inf
from typing import Any, override

import aiohttp
import probatio
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.util.location import distance

from .api import DmiTideApi, DmiTideApiError, Station
from .const import CONF_STATION_ID, CONF_STATION_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)


class DmiTideConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for DMI Tides."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._stations: list[Station] = []

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the station selection step."""
        errors: dict[str, str] = {}

        if not self._stations:
            try:
                self._stations = await DmiTideApi(
                    async_get_clientsession(self.hass)
                ).async_get_stations()
            except aiohttp.ClientError, TimeoutError, DmiTideApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error fetching DMI tide stations")
                errors["base"] = "unknown"

        if user_input is not None and not errors and CONF_STATION_ID in user_input:
            station_id = user_input[CONF_STATION_ID]
            station = next(
                (station for station in self._stations if station.id == station_id),
                None,
            )
            if station is None:
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(station.id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=station.name,
                    data={
                        CONF_STATION_ID: station.id,
                        CONF_STATION_NAME: station.name,
                    },
                )

        station_options, default_station_id = self._get_station_options()
        schema = {}
        if station_options:
            schema[probatio.Required(CONF_STATION_ID, default=default_station_id)] = (
                SelectSelector(
                    SelectSelectorConfig(
                        options=station_options,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                )
            )
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(schema),
            errors=errors,
        )

    def _get_station_options(self) -> tuple[list[SelectOptionDict], str | None]:
        """Return alphabetized station options, marking the nearest home station."""
        stations = sorted(self._stations, key=lambda station: station.name.casefold())
        nearest = None
        nearest_distance = inf
        for station in stations:
            station_distance = distance(
                self.hass.config.latitude,
                self.hass.config.longitude,
                station.latitude,
                station.longitude,
            )
            if station_distance is not None and station_distance < nearest_distance:
                nearest = station
                nearest_distance = station_distance

        options: list[SelectOptionDict] = [
            {
                "label": (
                    f"{station.name} (closest to home)"
                    if station is nearest
                    else station.name
                ),
                "value": station.id,
            }
            for station in stations
        ]
        default_station_id = (
            nearest.id if nearest is not None else stations[0].id if stations else None
        )
        return options, default_station_id
