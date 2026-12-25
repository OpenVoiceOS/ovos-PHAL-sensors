# ovos-PHAL-sensors

<!-- agent-hint
covers: what the plugin does, install, the main settings, one listener example and the links into docs/
source: ovos_PHAL_sensors/, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) PHAL plugin reads the sensors of the device and publishes the readings on the OVOS messagebus. It can also send them to Home Assistant, over REST or MQTT, and write them to a log file.

The sensor groups are CPU, memory and disk, network, battery, fan, operating system, running programs, screen brightness, PulseAudio, Bluetooth, Wi-Fi scan and Raspberry Pi throttling. [Sensors](docs/sensors.md) lists each sensor.

## Install

PyPI holds only prereleases of this package, so the command allows prereleases.

```bash
uv pip install --prerelease=allow ovos-PHAL-sensors
```

Run the command in the Python environment of the OVOS PHAL service, then restart the service. The `ovos-sensors` command runs the plugin without the PHAL service ([Standalone](docs/standalone.md)).

Optional features need an extra:

| Extra | Feature | Package |
|---|---|---|
| `mqtt` | Home Assistant over MQTT | `ha-mqtt-discoverable` |
| `ha` | Home Assistant over REST | `requests` |
| `pulse` | PulseAudio sensors | `pulsectl` |
| `bluetooth` | Bluetooth sensors | `pybluez2` |
| `screen` | screen brightness | `screen-brightness-control` |
| `extras` | all the features above | all the packages above |

```bash
uv pip install --prerelease=allow "ovos-PHAL-sensors[mqtt]"
```

Install the extra before you set a Home Assistant output. If `mqtt_config` is set without the `mqtt` extra, the plugin publishes no readings.

PyPI has no `pybluez2` wheel for the Python versions that this plugin supports, so the installer builds it from source.

## Configuration

The plugin starts with its defaults. To change them, edit `mycroft.conf`:

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "name": "kitchen",
      "time_between_checks": 30,
      "network_sensors": false
    }
  }
}
```

| Key | Default | Effect |
|---|---|---|
| `name` | `"OVOSDevice"` | device name, part of the sensor ids |
| `time_between_checks` | `5` | seconds that the plugin waits after each cycle of readings |
| `network_sensors` | `true` | IP addresses, network traffic and Wi-Fi signal |
| `disable_bus` | `false` | `true` stops the messagebus output |
| `disable_ha` | `true` | `false` turns on the Home Assistant REST output |
| `mqtt_config` | `{}` | MQTT broker settings, which turn on the MQTT output |
| `disable_filelog` | `true` | `false` turns on the log file |

[Configuration](docs/configuration.md) lists all the keys.

With `network_sensors` on, the plugin gets the external IP address of the device from `https://api.ipify.org`.

## Example

This program prints each reading that the plugin publishes:

```python
from ovos_bus_client import MessageBusClient
from ovos_utils import wait_for_exit_signal


def show(message):
    print(message.data["sensor_id"], message.data["state"])


bus = MessageBusClient()
bus.on("ovos.phal.sensor", show)
bus.on("ovos.phal.binary_sensor", show)
bus.run_in_thread()
wait_for_exit_signal()
```

## Documentation

| Page | What you get there |
|---|---|
| [Configuration](docs/configuration.md) | each key, its default and its effect |
| [Sensors](docs/sensors.md) | each sensor, its id, how often the plugin reads it, and the limits |
| [Bus messages](docs/bus-messages.md) | the two message types and their fields |
| [Home Assistant](docs/home-assistant.md) | the REST output, the MQTT output, TLS and faults |
| [Standalone](docs/standalone.md) | the `ovos-sensors` command |
| [OVOS technical manual: PHAL](https://openvoiceos.github.io/beta-technical-manual/phal/) | the PHAL service that loads this plugin |

## Related projects

- [ovos-PHAL-plugin-homeassistant](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-homeassistant) (archived): if its configuration block is in `mycroft.conf`, this plugin can take the Home Assistant host and token from it.
- [ovos-PHAL](https://github.com/OpenVoiceOS/ovos-PHAL): the platform abstraction layer that runs this plugin.

## License

[Apache-2.0](LICENSE)
