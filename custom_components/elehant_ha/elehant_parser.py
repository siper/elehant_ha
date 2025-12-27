"""Elehant meter protocol parser for BLE advertisement data."""

import struct
from typing import Optional
from dataclasses import dataclass


@dataclass
class ElehantData:
    """Data class for Elehant meter information."""

    address: str
    rssi: int
    meter_type_code: int  # 1=gas, 2=water
    meter_model: int
    serial: int
    value: float  # in m³
    battery: int
    temperature: float
    firmware: float


class ElehantParser:
    """Parser for Elehant meter BLE advertisement packets."""

    @classmethod
    def parse_packet(cls, address: str, rssi: int, data: bytes) -> Optional[ElehantData]:
        """Parse Elehant data packet.

        Packet structure: 80 88 A0 01 02 01 8B 8B 01 13 1E 00 00 7A 63 0F 16
        Byte positions:
        0-2: Not processed (byte 0 is always 0x80)
        3: Packet version (1, 5, 8)
        4: Meter type (1=gas, 2=water)
        5: Meter model
        6-8: Serial number
        9-12: Meter readings (0.1 liter units)
        13: Battery (value > 100, take minimum)
        14-15: Temperature (divide by 100)
        16: Firmware version (divide by 10)
        """
        try:
            if len(data) < 17:
                return None

            if data[0] != 0x80:
                return None

            packet_version = data[3]
            meter_type_code = data[4]
            meter_model = data[5]

            if meter_type_code not in [1, 2]:
                return None

            serial = int.from_bytes(data[6:9], byteorder='little')
            raw_value = int.from_bytes(data[9:13], byteorder='little')
            value = raw_value / 10000
            battery = min(data[13], 100)
            raw_temp = int.from_bytes(data[14:16], byteorder='little')
            temperature = raw_temp / 100
            firmware = data[16] / 10.0

            return ElehantData(
                address=address,
                rssi=rssi,
                meter_type_code=meter_type_code,
                meter_model=meter_model,
                serial=serial,
                value=value,
                battery=battery,
                temperature=temperature,
                firmware=firmware,
            )

        except (struct.error, IndexError):
            return None

    @classmethod
    def get_device_id(cls, data: ElehantData) -> str:
        """Generate device ID: elehant_{type}_{serial}."""
        meter_type = "gas" if data.meter_type_code == 1 else "water"
        return f"elehant_{meter_type}_{data.serial}"
