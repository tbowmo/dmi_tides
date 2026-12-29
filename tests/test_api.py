"""Tests for the DMI Ocean Observations API client."""

from datetime import datetime
from typing import Any

import pytest

from custom_components.dmi_tides.api import (
    DmiTideApi,
    DmiTideApiError,
    Prediction,
    SeaLevelMeasurement,
    Station,
)


class FakeResponse:
    """Minimal async response used to test the API client without network access."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload

    async def __aenter__(self) -> FakeResponse:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    def raise_for_status(self) -> None:
        return None

    async def json(self) -> dict[str, Any]:
        return self.payload


class FakeSession:
    """Queue canned responses and retain request details."""

    def __init__(self, payloads: list[dict[str, Any]]) -> None:
        self.payloads = iter(payloads)
        self.requests: list[tuple[str, dict[str, Any]]] = []

    def get(self, url: str, *, params: dict[str, Any]) -> FakeResponse:
        self.requests.append((url, params.copy()))
        return FakeResponse(next(self.payloads))


@pytest.mark.asyncio
async def test_async_get_stations_parses_station_data() -> None:
    """Station properties and GeoJSON coordinates are mapped correctly."""
    session = FakeSession(
        [
            {
                "features": [
                    {
                        "properties": {"stationId": "station-1", "name": "Aarhus"},
                        "geometry": {"coordinates": [10.2, 56.1]},
                    }
                ]
            }
        ]
    )

    stations = await DmiTideApi(session).async_get_stations()

    assert stations == [Station("station-1", "Aarhus", 56.1, 10.2)]
    assert session.requests[0][0].endswith("/tidewaterstation/items")


@pytest.mark.asyncio
async def test_async_get_predictions_parses_values_and_formats_query() -> None:
    """Prediction timestamps and query boundaries use the DMI API format."""
    session = FakeSession(
        [
            {
                "features": [
                    {
                        "properties": {
                            "predictionTime": "2026-01-01T12:00:00+00:00",
                            "value": "1.25",
                        }
                    }
                ]
            }
        ]
    )

    predictions = await DmiTideApi(session).async_get_predictions(
        "station-1",
        start=datetime.fromisoformat("2026-01-01T00:00:00+00:00"),
        end=datetime.fromisoformat("2026-01-02T00:00:00+00:00"),
    )

    assert predictions == [
        Prediction(
            datetime.fromisoformat("2026-01-01T12:00:00+00:00"),
            1.25,
        )
    ]
    assert session.requests[0][1]["stationId"] == "station-1"
    assert session.requests[0][1]["datetime"] == (
        "2026-01-01T00:00:00Z/2026-01-02T00:00:00Z"
    )


@pytest.mark.asyncio
async def test_async_get_latest_sea_level_returns_newest_observation() -> None:
    """Recent observation features are filtered and ordered by observed time."""
    session = FakeSession(
        [
            {
                "features": [
                    {
                        "properties": {
                            "observed": "2026-01-01T10:10:00Z",
                            "value": 12,
                        }
                    },
                    {
                        "properties": {
                            "observed": "2026-01-01T10:00:00Z",
                            "value": 9,
                        }
                    },
                ]
            }
        ]
    )

    measurement = await DmiTideApi(session).async_get_latest_sea_level(
        "station-1",
        start=datetime.fromisoformat("2026-01-01T09:00:00+00:00"),
        end=datetime.fromisoformat("2026-01-01T10:30:00+00:00"),
    )

    assert measurement == SeaLevelMeasurement(
        datetime.fromisoformat("2026-01-01T10:10:00+00:00"),
        12.0,
    )
    assert session.requests[0][0].endswith("/observation/items")
    assert session.requests[0][1]["stationId"] == "station-1"
    assert session.requests[0][1]["parameterId"] == "sealev_ln"
    assert session.requests[0][1]["datetime"] == (
        "2026-01-01T09:00:00Z/2026-01-01T10:30:00Z"
    )


@pytest.mark.asyncio
async def test_async_get_latest_sea_level_returns_none_when_no_data() -> None:
    """Stations without recent sea-level records have no measurement."""
    session = FakeSession([{"features": []}])

    measurement = await DmiTideApi(session).async_get_latest_sea_level(
        "station-1",
        start=datetime.fromisoformat("2026-01-01T09:00:00+00:00"),
        end=datetime.fromisoformat("2026-01-01T10:00:00+00:00"),
    )

    assert measurement is None


@pytest.mark.asyncio
async def test_async_get_features_fetches_all_pages() -> None:
    """A full page is followed by a request at the next offset."""
    session = FakeSession(
        [
            {"features": [{"id": index} for index in range(1000)]},
            {"features": [{"id": 1000}]},
        ]
    )

    features = await DmiTideApi(session)._async_get_features("tidewater")

    assert len(features) == 1001
    assert [params["offset"] for _, params in session.requests] == [0, 1000]


@pytest.mark.asyncio
async def test_async_get_stations_rejects_invalid_station_data() -> None:
    """Malformed station features raise the documented API error."""
    session = FakeSession(
        [
            {
                "features": [
                    {
                        "properties": {"stationId": "station-1", "name": "Aarhus"},
                        "geometry": {"coordinates": []},
                    }
                ]
            }
        ]
    )

    with pytest.raises(DmiTideApiError, match="Invalid station data"):
        await DmiTideApi(session).async_get_stations()
