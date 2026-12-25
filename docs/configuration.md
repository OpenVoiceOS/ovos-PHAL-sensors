# Configuration

<!-- agent-hint
covers: the configuration keys of the plugin, their defaults and effects
source: ovos_PHAL_sensors/__init__.py, ovos_PHAL_sensors/__main__.py, ovos_PHAL_sensors/device.py
generated: no
verify: python3 docs/check_examples.py
see: home-assistant.md, sensors.md
-->

This page lists each configuration key. The keys go in `mycroft.conf`, under `PHAL` and then `ovos-PHAL-sensors`.

The block below holds the defaults of the keys that have one:

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "name": "OVOSDevice",
      "time_between_checks": 5,
      "disable_bus": false,
      "disable_ha": true,
      "disable_mqtt": false,
      "disable_filelog": true,
      "mqtt_config": {},
      "cpu_sensors": true,
      "memory_sensors": true,
      "network_sensors": true,
      "battery_sensors": true,
      "fan_sensors": true,
      "os_sensors": true,
      "app_sensors": true,
      "screen_sensors": true,
      "pulseaudio_sensors": true,
      "bluetooth_sensors": true,
      "rpi_sensors": true,
      "wifi_sensors": false
    }
  }
}
```

## Device and timing

| Key | Default | Effect |
|---|---|---|
| `name` | `"OVOSDevice"` | device name, part of the sensor ids |
| `time_between_checks` | `5` | seconds that the plugin waits after each cycle of readings |

The plugin reads some sensors less often than each cycle. [Sensors](sensors.md) gives the rate of each sensor.

## Outputs

| Key | Default | Effect |
|---|---|---|
| `disable_bus` | `false` | `true` stops the messagebus output |
| `disable_ha` | `true` | `false` turns on the Home Assistant REST output |
| `ha_host` | not set | URL of Home Assistant |
| `ha_token` | not set | long-lived access token of Home Assistant |
| `mqtt_config` | `{}` | MQTT broker settings, which turn on the MQTT output |
| `disable_mqtt` | `false` | `true` stops the MQTT output when `mqtt_config` is set |
| `disable_filelog` | `true` | `false` turns on the log file |
| `standalone` | not set | `true` makes `ovos-sensors` skip the messagebus connection |

If `ha_host` is not set, the plugin uses `host` from `PHAL`, `ovos-PHAL-plugin-homeassistant`. If `ha_token` is not set, it uses `api_key` from the same place.

The log file is `~/.local/state/sensors/readings.log`. Each line holds the time, the sensor id and the value. The plugin does not rotate the file.

## Sensor groups

A group with an extra stays off when its package is not installed.

| Key | Default | Group | Extra |
|---|---|---|---|
| `cpu_sensors` | `true` | CPU | none |
| `memory_sensors` | `true` | memory and disk | none |
| `network_sensors` | `true` | network | none |
| `battery_sensors` | `true` | battery | none |
| `fan_sensors` | `true` | fans | none |
| `os_sensors` | `true` | operating system | none |
| `app_sensors` | `true` | running programs | none |
| `screen_sensors` | `true` | screen brightness | `screen` |
| `pulseaudio_sensors` | `true` | PulseAudio | `pulse` |
| `bluetooth_sensors` | `true` | Bluetooth | `bluetooth` |
| `rpi_sensors` | `true` | Raspberry Pi throttling, only when the `vcgencmd` command exists | none |
| `wifi_sensors` | `false` | Wi-Fi scan with the `iwlist` command | none |

## Turn off the plugin

The PHAL service does not load the plugin when `enabled` is `false`:

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "enabled": false
    }
  }
}
```

---
[← Prev](index.md) · [Home](index.md) · [Next →](sensors.md)
