"""Sensor platform for Elehant meters."""

import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass, RestoreSensor
from homeassistant.const import (
    UnitOfVolume,
    UnitOfTemperature,
    EntityCategory,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import generate_entity_id
from homeassistant.config_entries import ConfigEntry

from .const import DOMAIN, METER_MODELS
from .elehant_parser import ElehantData, ElehantParser

_LOGGER = logging.getLogger(__name__)

# Global storage for discovered devices
_devices: Dict[str, Dict[str, Any]] = {}


def get_meter_model_name(meter_type_code: int, meter_model_code: int) -> str:
    """Get meter model name from METER_MODELS dictionary."""
    key = f"{meter_type_code}-{meter_model_code}"
    return METER_MODELS.get(key, f"Elehant {meter_type_code}-{meter_model_code}")


class ElehantMeterSensor(RestoreSensor):
    """Representation of an Elehant meter sensor."""

    def __init__(
        self,
        hass: HomeAssistant,
        device_id: str,
        data: ElehantData
    ) -> None:
        """Initialize the sensor."""
        super().__init__()
        self.hass = hass
        self._device_id = device_id
        self._address = data.address
        self._meter_type = "gas" if data.meter_type_code == 1 else "water"
        self._serial = data.serial
        self._meter_model_code = data.meter_model
        self._meter_type_code = data.meter_type_code
        self._attr_native_value = data.value  # Initialize with current value
        self._available = True
        self._last_seen = time.time()
        self._battery = data.battery
        self._temperature = data.temperature

        # Get meter model name
        self._model_name = get_meter_model_name(self._meter_type_code, self._meter_model_code)
        self._attr_name = f"{self._model_name} {self._serial}"

        # Generate unique entity ID
        self.entity_id = generate_entity_id(
            "sensor.{}",
            device_id,
            hass=hass
        )

        # Configure sensor based on meter type
        if self._meter_type == "water":
            self._attr_device_class = SensorDeviceClass.WATER
            self._attr_icon = "mdi:gauge"
        else:  # gas
            self._attr_device_class = SensorDeviceClass.GAS
            self._attr_icon = "mdi:meter-gas-outline"

        self._attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
        self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        self._attr_unique_id = device_id

        # Set device info
        self._attr_device_info = {
            "identifiers": {(DOMAIN, self._device_id)},
            "name": self._attr_name,
            "manufacturer": "Elehant",
            "model": self._model_name,
        }

    async def async_added_to_hass(self) -> None:
        """Restore state on startup."""
        await super().async_added_to_hass()

        if last_sensor_data := await self.async_get_last_sensor_data():
            self._attr_native_value = last_sensor_data.native_value

        if last_state := await self.async_get_last_state():
            if "battery_level" in last_state.attributes:
                self._battery = last_state.attributes["battery_level"]
            if "temperature" in last_state.attributes:
                self._temperature = last_state.attributes["temperature"]

            last_seen_str = last_state.attributes.get("last_seen")
            if last_seen_str:
                try:
                    self._last_seen = datetime.fromisoformat(last_seen_str).timestamp()
                except (ValueError, TypeError):
                    pass

        self.async_write_ha_state()

    @callback
    def update_data(self, data: ElehantData) -> None:
        """Update sensor data."""
        if self._meter_model_code == 0 and data.meter_model != 0:
            self._meter_model_code = data.meter_model
            self._model_name = get_meter_model_name(self._meter_type_code, self._meter_model_code)
            self._attr_name = f"{self._model_name} {self._serial}"
            self._attr_device_info["model"] = self._model_name

        self._attr_native_value = data.value
        self._battery = data.battery
        self._temperature = data.temperature
        self._last_seen = time.time()
        self._available = True

        self.async_write_ha_state()

    @property
    def native_value(self) -> Optional[float]:
        """Return the current sensor value."""
        return self._attr_native_value

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self._available and (time.time() - self._last_seen) < 300

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        """Return additional state attributes."""
        attrs = {
            "meter_type": self._meter_type,
            "serial_number": str(self._serial),
            "bluetooth_address": self._address,
            "battery_level": self._battery,
            "temperature": self._temperature,
            "last_seen": datetime.fromtimestamp(self._last_seen).isoformat(),
            "last_meter_value": self._attr_native_value,
        }
        return attrs

    @property
    def should_poll(self) -> bool:
        """Return False as we use callbacks."""
        return False


class ElehantTemperatureSensor(RestoreSensor):
    """Temperature sensor for Elehant water meters."""

    def __init__(
        self,
        hass: HomeAssistant,
        device_id: str,
        serial: int,
        address: str,
        meter_model_name: str,
    ) -> None:
        """Initialize the temperature sensor."""
        super().__init__()
        self.hass = hass
        self._device_id = device_id
        self._serial = serial
        self._address = address
        self._meter_model_name = meter_model_name
        self._attr_native_value: Optional[float] = None
        self._last_seen = time.time()

        # Generate unique entity ID
        self.entity_id = generate_entity_id(
            "sensor.{}",
            f"{device_id}_temperature",
            hass=hass
        )

        self._device_name = f"{self._meter_model_name} {self._serial}"
        self._attr_name = f"{self._device_name} температура"
        self._attr_unique_id = f"{device_id}_temperature"
        self._attr_device_class = SensorDeviceClass.TEMPERATURE
        self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_icon = "mdi:thermometer-water"

        # Link to main device
        self._attr_device_info = {
            "identifiers": {(DOMAIN, self._device_id)},
            "name": self._device_name,
            "manufacturer": "Elehant",
            "model": self._meter_model_name,
        }

    async def async_added_to_hass(self) -> None:
        """Restore state on startup."""
        await super().async_added_to_hass()

        if last_sensor_data := await self.async_get_last_sensor_data():
            self._attr_native_value = last_sensor_data.native_value

        if last_state := await self.async_get_last_state():
            if last_state.attributes.get("last_seen"):
                try:
                    self._last_seen = datetime.fromisoformat(last_state.attributes["last_seen"]).timestamp()
                except (ValueError, TypeError):
                    pass

        self.async_write_ha_state()

    @callback
    def update_data(self, data: ElehantData) -> None:
        """Update temperature data."""
        self._attr_native_value = data.temperature
        self._last_seen = time.time()
        self.async_write_ha_state()

    @property
    def native_value(self) -> Optional[float]:
        """Return the current temperature."""
        return self._attr_native_value

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self._attr_native_value is not None and (time.time() - self._last_seen) < 300

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        """Return additional state attributes."""
        return {
            "last_seen": datetime.fromtimestamp(self._last_seen).isoformat(),
        }

    @property
    def should_poll(self) -> bool:
        """Return False as we use callbacks."""
        return False

class ElehantBatterySensor(RestoreSensor):
    """Battery sensor for Elehant meters."""

    def __init__(
        self,
        hass: HomeAssistant,
        device_id: str,
        meter_type: str,
        serial: int,
        address: str,
        meter_model_name: str,
    ) -> None:
        """Initialize the battery sensor."""
        super().__init__()
        self.hass = hass
        self._device_id = device_id
        self._meter_type = meter_type
        self._serial = serial
        self._address = address
        self._meter_model_name = meter_model_name
        self._attr_native_value: Optional[int] = None
        self._last_seen = time.time()

        # Generate unique entity ID
        self.entity_id = generate_entity_id(
            "sensor.{}",
            f"{device_id}_battery",
            hass=hass
        )

        self._device_name = f"{self._meter_model_name} {self._serial}"
        self._attr_name = f"{self._device_name} заряд батареи"
        self._attr_unique_id = f"{device_id}_battery"
        self._attr_device_class = SensorDeviceClass.BATTERY
        self._attr_native_unit_of_measurement = "%"
        self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_icon = "mdi:battery"

        # Link to main device
        self._attr_device_info = {
            "identifiers": {(DOMAIN, self._device_id)},
            "name": self._device_name,
            "manufacturer": "Elehant",
            "model": self._meter_model_name,
        }

    async def async_added_to_hass(self) -> None:
        """Restore state on startup."""
        await super().async_added_to_hass()

        if last_sensor_data := await self.async_get_last_sensor_data():
            self._attr_native_value = last_sensor_data.native_value

        if last_state := await self.async_get_last_state():
            if last_state.attributes.get("last_seen"):
                try:
                    self._last_seen = datetime.fromisoformat(last_state.attributes["last_seen"]).timestamp()
                except (ValueError, TypeError):
                    pass

        self.async_write_ha_state()

    @callback
    def update_data(self, data: ElehantData) -> None:
        """Update battery data."""
        self._attr_native_value = data.battery
        self._last_seen = time.time()
        self.async_write_ha_state()

    @property
    def native_value(self) -> Optional[int]:
        """Return the current battery level."""
        return self._attr_native_value

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self._attr_native_value is not None and (time.time() - self._last_seen) < 300

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        """Return additional state attributes."""
        return {
            "last_seen": datetime.fromtimestamp(self._last_seen).isoformat(),
        }

    @property
    def should_poll(self) -> bool:
        """Return False as we use callbacks."""
        return False



async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities) -> None:
    """Set up Elehant sensor platform from config entry."""

    # Register callback for BLE advertisements
    from homeassistant.components import bluetooth

    @callback
    def _ble_advertisement_callback(
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        """Callback for BLE advertisement."""
        if 65535 not in service_info.manufacturer_data:
            return

        data_bytes = service_info.manufacturer_data[65535]
        parsed_data = ElehantParser.parse_packet(
            address=service_info.address,
            rssi=service_info.advertisement.rssi,
            data=data_bytes
        )

        if parsed_data is None:
            return

        device_id = ElehantParser.get_device_id(parsed_data)

        if device_id not in _devices:
            meter_sensor = ElehantMeterSensor(hass, device_id, parsed_data)

            # Get meter model name for other sensors
            meter_model_name = get_meter_model_name(
                parsed_data.meter_type_code,
                parsed_data.meter_model
            )

            battery_sensor = ElehantBatterySensor(
                hass, device_id, meter_sensor._meter_type, parsed_data.serial,
                parsed_data.address, meter_model_name
            )

            sensors_to_add = [meter_sensor, battery_sensor]

            # Add temperature sensor only for water meters
            if meter_sensor._meter_type == "water":
                temperature_sensor = ElehantTemperatureSensor(
                    hass, device_id, parsed_data.serial, parsed_data.address, meter_model_name
                )
                sensors_to_add.append(temperature_sensor)

            async_add_entities(sensors_to_add, True)

            # Store device and sensors
            device_data = {
                "meter_sensor": meter_sensor,
                "battery_sensor": battery_sensor,
                "meter_type": meter_sensor._meter_type,
                "serial": parsed_data.serial,
                "last_seen": time.time(),  # Initialize device last_seen time
            }

            if meter_sensor._meter_type == "water":
                device_data["temperature_sensor"] = temperature_sensor

            _devices[device_id] = device_data

        # Update existing sensors
        device_info = _devices[device_id]
        device_info["last_seen"] = time.time()  # Update device last_seen time
        device_info["meter_sensor"].update_data(parsed_data)
        device_info["battery_sensor"].update_data(parsed_data)

        # Update temperature sensor if exists (water meters only)
        if "temperature_sensor" in device_info:
            device_info["temperature_sensor"].update_data(parsed_data)

    # Register callback
    cancel = bluetooth.async_register_callback(
        hass,
        _ble_advertisement_callback,
        {},  # No filters
        bluetooth.BluetoothScanningMode.PASSIVE,
    )

    # Store cancel function for cleanup
    hass.data.setdefault(DOMAIN, {})["callback_cancel"] = cancel


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Unload Elehant sensor platform."""
    # Cancel Bluetooth callback
    if DOMAIN in hass.data and "callback_cancel" in hass.data[DOMAIN]:
        hass.data[DOMAIN]["callback_cancel"]()

    # Clear devices
    _devices.clear()
