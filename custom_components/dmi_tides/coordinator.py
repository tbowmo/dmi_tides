"""Data coordinator for DMI Tides."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise
from typing import override

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DmiTideApi, DmiTideApiError, Prediction, SeaLevelMeasurement
from .const import CONF_STATION_ID, DOMAIN

_LOGGER = logging.getLogger(__name__)
UPDATE_INTERVAL = timedelta(minutes=15)
PREDICTION_HISTORY = timedelta(hours=24)
PREDICTION_HORIZON = timedelta(hours=24)
SEA_LEVEL_MAX_AGE = timedelta(hours=1)
MAX_PREDICTION_GAP = timedelta(minutes=20)


@dataclass(frozen=True)
class TideEvent:
    """A predicted high or low tide."""

    time: datetime
    height: float


@dataclass(frozen=True)
class SeaLevelEstimate:
    """An interpolated sea level from tide predictions."""

    time: datetime
    value: float


@dataclass(frozen=True)
class TideData:
    """Calculated tide data for a station."""

    direction: str
    previous_high: TideEvent | None
    previous_low: TideEvent | None
    next_high: TideEvent | None
    next_low: TideEvent | None
    sea_level: SeaLevelMeasurement | None = None
    sea_level_estimate: SeaLevelEstimate | None = None


type DmiTideConfigEntry = ConfigEntry[DmiTideCoordinator]


class DmiTideCoordinator(DataUpdateCoordinator[TideData]):
    """Fetch and calculate tide predictions."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DmiTideConfigEntry,
        api: DmiTideApi,
    ) -> None:
        """Initialize the coordinator."""
        self.api = api
        self.station_id = entry.data[CONF_STATION_ID]
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )

    @override
    async def _async_update_data(self) -> TideData:
        """Fetch predictions and calculate recent and upcoming tide changes."""
        now = dt_util.utcnow()
        try:
            predictions = await self.api.async_get_predictions(
                self.station_id,
                now - PREDICTION_HISTORY,
                now + PREDICTION_HORIZON,
            )
        except (aiohttp.ClientError, TimeoutError, DmiTideApiError) as err:
            raise UpdateFailed(f"Error fetching tide predictions: {err}") from err

        if not predictions:
            raise UpdateFailed("No tide predictions were returned")

        try:
            sea_level = await self.api.async_get_latest_sea_level(
                self.station_id,
                now - SEA_LEVEL_MAX_AGE,
                now,
            )
        except (aiohttp.ClientError, TimeoutError, DmiTideApiError) as err:
            _LOGGER.warning(
                "Error fetching sea-level observation for station %s: %s",
                self.station_id,
                err,
            )
            sea_level = None

        return calculate_tide_data(predictions, now, sea_level)


def calculate_tide_data(
    predictions: list[Prediction],
    now: datetime,
    sea_level: SeaLevelMeasurement | None = None,
) -> TideData:
    """Calculate tide direction and recent and upcoming high and low tides."""
    ordered = sorted(predictions, key=lambda prediction: prediction.time)
    direction = "steady"

    for previous, current in pairwise(ordered):
        if previous.time <= now < current.time:
            difference = current.value - previous.value
            if difference:
                direction = "rising" if difference > 0 else "falling"
                break

    if direction == "steady":
        for previous, current in pairwise(ordered):
            if current.time <= now:
                continue
            difference = current.value - previous.value
            if difference:
                direction = "rising" if difference > 0 else "falling"
                break

    previous_high: TideEvent | None = None
    previous_low: TideEvent | None = None
    next_high: TideEvent | None = None
    next_low: TideEvent | None = None
    for index, current in enumerate(ordered[1:-1], start=1):
        previous = ordered[index - 1]
        following = ordered[index + 1]
        if current.value > previous.value and current.value >= following.value:
            event = TideEvent(current.time, current.value)
            if current.time <= now:
                previous_high = event
            elif next_high is None:
                next_high = event
        elif current.value < previous.value and current.value <= following.value:
            event = TideEvent(current.time, current.value)
            if current.time <= now:
                previous_low = event
            elif next_low is None:
                next_low = event

    sea_level_estimate = (
        None if sea_level is not None else _estimate_sea_level(ordered, now)
    )

    return TideData(
        direction,
        previous_high,
        previous_low,
        next_high,
        next_low,
        sea_level,
        sea_level_estimate,
    )


def _estimate_sea_level(
    predictions: list[Prediction], now: datetime
) -> SeaLevelEstimate | None:
    """Interpolate within a short interval of tide predictions around now."""
    for prediction in predictions:
        if prediction.time == now:
            return SeaLevelEstimate(now, prediction.value)

    for previous, current in pairwise(predictions):
        if previous.time < now < current.time:
            interval = current.time - previous.time
            if interval > MAX_PREDICTION_GAP:
                return None
            elapsed = now - previous.time
            fraction = elapsed / interval
            value = previous.value + (current.value - previous.value) * fraction
            return SeaLevelEstimate(now, value)
    return None
