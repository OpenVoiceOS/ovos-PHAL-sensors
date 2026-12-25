# Bus messages

<!-- agent-hint
covers: the two bus message types that the plugin emits and their fields
source: ovos_PHAL_sensors/loggers/base.py, ovos_PHAL_sensors/sensors/base.py
generated: no
verify: python3 docs/check_examples.py
see: sensors.md
-->

This page is for a program that reads the sensors from the OVOS messagebus.

The plugin emits one message for each reading:

| Message type | Readings |
|---|---|
| `ovos.phal.sensor` | numbers and text, and the true or false value of `BluetoothSpeakerConnected` |
| `ovos.phal.binary_sensor` | the other true or false readings |

Both types have the same data fields:

| Field | Content |
|---|---|
| `state` | the value of the reading |
| `sensor_id` | `<device_name>_<name>` |
| `device_name` | device `name` and group, for example `ovosdevice_cpu`. [Sensors](sensors.md) gives the exceptions |
| `name` | id of the sensor, for example `temperature` |
| `attributes` | `friendly_name` (the class name, or a device text for Bluetooth sensors), and for some sensors `unit_of_measurement`, `icon`, `device_class`, `state_class` or `state_color` |

The plugin changes `device_name` and `name` to lower case. It replaces each space and dot with `_` and removes each hyphen. It writes other characters in ASCII and removes the ones that are not letters, digits or `_`.

The plugin does not answer requests for a reading. A program subscribes to both types and keeps the last value of each `sensor_id`. A sensor with the read rate `once` sends one message after the start, so a program that starts later does not get it.

The [README example](../readme.md#example) subscribes to both types.

To stop the messagebus output, set `disable_bus` to `true`.

---
[← Prev](sensors.md) · [Home](index.md) · [Next →](home-assistant.md)
