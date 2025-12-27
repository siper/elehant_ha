# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Home Assistant custom component for Elehant Bluetooth utility meters. It monitors BLE advertisements from Elehant water, gas, and heat meters and creates sensor entities in Home Assistant.

## Development and Testing

### Local Development Setup
1. **File Placement**: Copy entire `elehant_ha/` directory to Home Assistant's `custom_components/elehant_ha/`
2. **Home Assistant Restart**: Required to reload the integration after changes
3. **Configuration**: Add integration via Settings → Devices & Services → Add Integration → Elehant HA

### Debug Logging
Enable debug logging to see BLE packet parsing:
```yaml
# configuration.yaml
logger:
  level: DEBUG
  default: WARN
  logs:
    elehant_ha: DEBUG
    homeassistant.components.bluetooth: DEBUG
```

Or use Home Assistant UI: Settings → System → Logs → Set log level to DEBUG

### Testing BLE Advertisements
1. **Use BLE Scanner Apps**: nRF Connect, LightBlue, or similar to verify device broadcasting
2. **Look for**: Manufacturer ID 65535 (0xFFFF) in advertisement data
3. **Expected Packet Structure**: 17 bytes starting with 0x80
4. **Debug Output**: Watch for "🎯 DISCOVERED NEW Elehant device" messages in logs
5. **Device Discovery**: New devices automatically create sensors when first detected

## Architecture

### Core Components

1. **`__init__.py`** - Main integration entry point
   - Sets up basic domain data structure
   - Handles integration lifecycle and config entry forwarding

2. **`elehant_parser.py`** - Elehant protocol parser
   - Parses BLE advertisement data from manufacturer data
   - Extracts meter readings, battery, temperature, and device info
   - Supports packet versions 1, 5, and 8
   - Device ID format: `elehant_{type}_{serial}`

3. **`sensor.py`** - Combined sensor platform and device management
   - BLE advertisement callback registration and processing
   - Automatic device discovery and sensor creation
   - `ElehantMeterSensor` - Main meter reading sensor with state restoration
   - `ElehantBatterySensor` - Dedicated battery level sensor
   - Device tracking with 5-minute timeout
   - Global device storage (`_devices` dictionary)

4. **`config_flow.py`** - Integration configuration
   - Simple setup flow for adding the integration

5. **`const.py`** - Constants and domain definition

### Key Data Flow

1. BLE advertisement → `_ble_advertisement_callback()` in `sensor.py:213`
2. Raw manufacturer data → `ElehantParser.parse_packet()` → structured `ElehantData`
3. `ElehantData` → device discovery/lookup in global `_devices` dictionary
4. Device updates → sensor callbacks → Home Assistant entity updates

### Elehant Protocol Details

- **Manufacturer ID**: 65535 (0xFFFF)
- **Packet Structure**: 17 bytes total
  - Byte 0: Always 0x80 (packet marker)
  - Byte 3: Packet version (1, 5, 8 supported)
  - Byte 4: Meter type (1=gas, 2=water)
  - Byte 5: Meter model
  - Bytes 6-8: Serial number (little endian)
  - Bytes 9-12: Meter readings (0.1 liter units, convert to m³)
  - Byte 13: Battery level (max 100, take minimum)
  - Bytes 14-15: Temperature (signed, divide by 100)
  - Byte 16: Firmware version (divide by 10)

- **Data Units**:
  - Water/Gas: cubic meters (m³)
  - Battery: percentage
  - Temperature: Celsius
  - Firmware: version number

### Key Features

- **Auto-discovery**: Automatically creates sensors for discovered Elehant devices
- **Multi-sensor support**: Creates meter and battery sensors per device
- **State restoration**: Restores previous meter readings after restart via RestoreEntity
- **Device availability**: 5-minute timeout based on last advertisement timestamp
- **Global device tracking**: Uses `_devices` dictionary for device lifecycle management

## Localization

### Strings Configuration
The integration supports multiple languages through translation files:
- **English**: `strings.json` - default configuration flow strings
- **Russian**: `translations/ru.json` - Russian localization for all UI elements

**Integration Name**: "Elehant HA"
**English Description**: "Configure Elehant HA Bluetooth advertisement monitoring"
**Russian Description**: "Настройте мониторинг рекламных пакетов Bluetooth Elehant HA"

### Adding New Translations
To add support for a new language:
1. Create `translations/{lang}.json` following the structure of `translations/ru.json`
2. Translate all strings: config steps, entity names, and descriptions
3. Follow Home Assistant translation conventions

### Sensor Naming and Units
Sensor entities use English naming with standard Home Assistant units:
- **Meter Sensors**: "Elehant {type} {serial}" (e.g., "Elehant Gas 12345")
- **Battery Sensors**: "Elehant {type} {serial} Battery"
- **Temperature Sensors**: "Elehant {type} {serial} Temperature"
- **Units**:
  - Volume: m³ (cubic meters)
  - Battery: % (percentage)
  - Temperature: °C (Celsius)

### Device Classes and Icons
- **Water Meters**: `SensorDeviceClass.WATER` with `mdi:water` icon
- **Gas Meters**: `SensorDeviceClass.GAS` with `mdi:fire` icon
- **Battery**: `SensorDeviceClass.BATTERY` with `mdi:battery` icon

## Publication and Distribution

### GitHub Repository
- **Repository**: https://github.com/siper/elehant_ha
- **Manifest URL**: Configured in `manifest.json`
- **HACS Support**: Integration is compatible with HACS (Home Assistant Community Store)
- **Documentation**: README.md contains user-facing documentation in Russian

### AI-Assisted Development
This integration was developed with assistance from AI (Claude Code by Anthropic). This is documented in:
- **README.md**: Explicitly mentions AI-assisted development
- **Development Notes**: AI assistance used for protocol parsing, sensor implementation, and automation

### Version Management
- **Version**: Defined in `manifest.json` (currently 1.0.0)
- **Code Owners**: Maintained by @siper
- **Dependencies**: Requires official `bluetooth` integration

### Release Process
When preparing a release:
1. Update version in `manifest.json`
2. Test with latest Home Assistant version
3. Update documentation if needed
4. Create GitHub release with changelog
5. Tag release for HACS automatic updates

## Development Guidelines

### Git Commit Practices
- **DO NOT** include AI generation notices in commit messages
- **DO NOT** add "Generated with Claude Code" footers to commits
- Write clear, descriptive commit messages following conventional commit format
- Focus on what changed and why, not on how it was created
- Keep commit history professional and clean

### Code Quality Standards
- Write real implementations only - no stubs or placeholder code
- Comment only complex logic, avoid obvious comments
- Place companion objects at the end of classes
- Use extension functions instead of utility classes in Kotlin
- Always use strings.xml for localization strings