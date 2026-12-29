"""Sensors for DMI Tides."""

from datetime import datetime
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_STATION_ID, CONF_STATION_NAME, DOMAIN
from .coordinator import DmiTideConfigEntry, DmiTideCoordinator, TideEvent

PARALLEL_UPDATES = 0

SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="previous_high_tide",
        translation_key="previous_high_tide",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="previous_low_tide",
        translation_key="previous_low_tide",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="next_high_tide",
        translation_key="next_high_tide",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="next_low_tide",
        translation_key="next_low_tide",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="tide_direction",
        translation_key="tide_direction",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DmiTideConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up DMI Tides sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        DmiTideSensor(coordinator, entry, description) for description in SENSORS
    )


class DmiTideSensor(CoordinatorEntity[DmiTideCoordinator], SensorEntity):
    """Represent a DMI tide prediction sensor."""

    entity_description: SensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: DmiTideCoordinator,
        entry: DmiTideConfigEntry,
        description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        station_id = entry.data[CONF_STATION_ID]
        self._attr_unique_id = f"{station_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, station_id)},
            name=entry.data[CONF_STATION_NAME],
            manufacturer="Danish Meteorological Institute",
        )

    @property
    @override
    def native_value(self) -> str | datetime | None:
        """Return the sensor value."""
        data = self.coordinator.data
        if data is None:
            return None

        if self.entity_description.key == "tide_direction":
            return data.direction

        events: dict[str, TideEvent | None] = {
            "previous_high_tide": data.previous_high,
            "previous_low_tide": data.previous_low,
            "next_high_tide": data.next_high,
            "next_low_tide": data.next_low,
        }
        event = events[self.entity_description.key]
        return event.time if event is not None else None
