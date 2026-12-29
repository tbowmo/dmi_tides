"""API client for the DMI Ocean Observations API."""

from asyncio import timeout
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import aiohttp

_API_URL = "https://opendataapi.dmi.dk/v2/oceanObs/collections"
_PAGE_SIZE = 1000


class DmiTideApiError(Exception):
    """Error communicating with the DMI Ocean Observations API."""


@dataclass(frozen=True)
class Station:
    """A DMI tidewater station."""

    id: str
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Prediction:
    """A predicted tide height."""

    time: datetime
    value: float


@dataclass(frozen=True)
class SeaLevelMeasurement:
    """An observed sea level."""

    time: datetime
    value: float


class DmiTideApi:
    """Client for the DMI Ocean Observations API."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Initialize the API client."""
        self._session = session

    async def async_get_stations(self) -> list[Station]:
        """Fetch all tidewater stations."""
        features = await self._async_get_features("tidewaterstation")
        try:
            return [
                Station(
                    id=feature["properties"]["stationId"],
                    name=feature["properties"]["name"],
                    longitude=feature["geometry"]["coordinates"][0],
                    latitude=feature["geometry"]["coordinates"][1],
                )
                for feature in features
            ]
        except (IndexError, KeyError, TypeError, ValueError) as err:
            raise DmiTideApiError("Invalid station data received") from err

    async def async_get_predictions(
        self, station_id: str, start: datetime, end: datetime
    ) -> list[Prediction]:
        """Fetch tide predictions for a station and time interval."""
        features = await self._async_get_features(
            "tidewater",
            {
                "stationId": station_id,
                "datetime": f"{_format_datetime(start)}/{_format_datetime(end)}",
                "limit": _PAGE_SIZE,
            },
        )
        try:
            return [
                Prediction(
                    time=datetime.fromisoformat(
                        feature["properties"]["predictionTime"]
                    ),
                    value=float(feature["properties"]["value"]),
                )
                for feature in features
            ]
        except (KeyError, TypeError, ValueError) as err:
            raise DmiTideApiError("Invalid tide prediction data received") from err

    async def async_get_latest_sea_level(
        self, station_id: str, start: datetime, end: datetime
    ) -> SeaLevelMeasurement | None:
        """Fetch the latest recent sea-level observation for a station."""
        features = await self._async_get_features(
            "observation",
            {
                "stationId": station_id,
                "parameterId": "sealev_ln",
                "datetime": f"{_format_datetime(start)}/{_format_datetime(end)}",
            },
        )
        try:
            measurements = [
                SeaLevelMeasurement(
                    time=datetime.fromisoformat(feature["properties"]["observed"]),
                    value=float(feature["properties"]["value"]),
                )
                for feature in features
            ]
        except (KeyError, TypeError, ValueError) as err:
            raise DmiTideApiError(
                "Invalid sea-level observation data received"
            ) from err

        return max(measurements, key=lambda measurement: measurement.time, default=None)

    async def _async_get_features(
        self, collection: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Fetch all feature pages from a collection."""
        features: list[dict[str, Any]] = []
        offset = 0
        query = {**(params or {}), "limit": _PAGE_SIZE}

        while True:
            query["offset"] = offset
            async with timeout(30):
                async with self._session.get(
                    f"{_API_URL}/{collection}/items", params=query
                ) as response:
                    response.raise_for_status()
                    data = await response.json()

            try:
                page = data["features"]
            except (KeyError, TypeError) as err:
                raise DmiTideApiError("Invalid feature collection received") from err

            if not isinstance(page, list):
                raise DmiTideApiError("Invalid feature collection received")

            features.extend(page)
            if len(page) < _PAGE_SIZE:
                return features
            offset += len(page)


def _format_datetime(value: datetime) -> str:
    """Format a datetime for the DMI API."""
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")
