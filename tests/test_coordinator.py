"""Tests for tide prediction calculations."""

from datetime import UTC, datetime, timedelta

from custom_components.dmi_tides.api import Prediction, SeaLevelMeasurement
from custom_components.dmi_tides.coordinator import TideEvent, calculate_tide_data

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _prediction(hours_from_now: int, value: float) -> Prediction:
    return Prediction(NOW + timedelta(hours=hours_from_now), value)


def test_calculate_tide_data_finds_previous_and_next_tides() -> None:
    """Unordered predictions yield the surrounding extrema and direction."""
    sea_level = SeaLevelMeasurement(NOW - timedelta(minutes=10), 12.0)
    result = calculate_tide_data(
        [
            _prediction(3, 2),
            _prediction(2, 0),
            _prediction(1, 4),
            _prediction(-1, 2),
            _prediction(-2, 1),
            _prediction(-3, 5),
            _prediction(-4, 2),
        ],
        NOW,
        sea_level,
    )

    assert result.direction == "rising"
    assert result.previous_high == TideEvent(NOW - timedelta(hours=3), 5)
    assert result.previous_low == TideEvent(NOW - timedelta(hours=2), 1)
    assert result.next_high == TideEvent(NOW + timedelta(hours=1), 4)
    assert result.next_low == TideEvent(NOW + timedelta(hours=2), 0)
    assert result.sea_level == sea_level


def test_calculate_tide_data_uses_later_interval_when_tide_is_steady() -> None:
    """A flat interval at now does not mask the next change in direction."""
    result = calculate_tide_data(
        [
            _prediction(-1, 1),
            _prediction(0, 2),
            _prediction(1, 2),
            _prediction(2, 3),
            _prediction(3, 2),
        ],
        NOW,
    )

    assert result.direction == "rising"


def test_calculate_tide_data_handles_no_predictions() -> None:
    """Empty input has no tide events and reports a steady direction."""
    result = calculate_tide_data([], NOW)

    assert result.direction == "steady"
    assert result.previous_high is None
    assert result.previous_low is None
    assert result.next_high is None
    assert result.next_low is None


def test_calculate_tide_data_interpolates_sea_level_when_unobserved() -> None:
    """A short interval around now provides an estimated sea level."""
    result = calculate_tide_data(
        [
            Prediction(NOW - timedelta(minutes=5), 10.0),
            Prediction(NOW + timedelta(minutes=5), 20.0),
        ],
        NOW,
    )

    assert result.sea_level is None
    assert result.sea_level_estimate is not None
    assert result.sea_level_estimate.time == NOW
    assert result.sea_level_estimate.value == 15.0


def test_calculate_tide_data_does_not_extrapolate_or_bridge_large_gaps() -> None:
    """An estimate requires predictions that closely bracket the current time."""
    result = calculate_tide_data(
        [
            Prediction(NOW - timedelta(minutes=15), 10.0),
            Prediction(NOW + timedelta(minutes=15), 20.0),
        ],
        NOW,
    )

    assert result.sea_level_estimate is None


def test_calculate_tide_data_uses_exact_prediction_at_current_time() -> None:
    """A prediction exactly at now can be used without interpolation."""
    result = calculate_tide_data([_prediction(0, 12.0)], NOW)

    assert result.sea_level_estimate is not None
    assert result.sea_level_estimate.value == 12.0


def test_calculate_tide_data_prefers_observed_sea_level() -> None:
    """A real observation takes precedence over tide-prediction estimates."""
    measurement = SeaLevelMeasurement(NOW - timedelta(minutes=10), 12.0)
    result = calculate_tide_data(
        [
            Prediction(NOW - timedelta(minutes=5), 10.0),
            Prediction(NOW + timedelta(minutes=5), 20.0),
        ],
        NOW,
        measurement,
    )

    assert result.sea_level == measurement
    assert result.sea_level_estimate is None
