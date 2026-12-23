# PHAL Sensors

Read hardware and OS sensors from an OVOS device — CPU, memory, disk, temperature,
fans, battery, network, running apps and more — and publish them.

**The OVOS messagebus is the always-on output.** With a plain install the plugin
emits every reading on the bus as `ovos.phal.sensor` / `ovos.phal.binary_sensor`,
with no extra dependencies. Any OVOS component can subscribe to those messages to
show device diagnostics.

Home Assistant (REST and MQTT) and a file log are **optional** integrations,
enabled in config and installed as extras. They are never required — importing or
running the plugin never pulls their dependencies.

Each sensor gets a unique identifier in the format `sensor.ovos_{name}_{sensor_id}`.

![imagem](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/assets/33701864/c13e694c-1b3d-4cb1-bae6-5c851560b135)

## Install

```bash
pip install ovos-PHAL-sensors
```

That is all the bus output needs. Optional integrations and hardware sensors pull
extra packages — install only the ones you use:

```bash
pip install ovos-PHAL-sensors[ha]          # Home Assistant REST logger (requests)
pip install ovos-PHAL-sensors[mqtt]        # Home Assistant MQTT discovery (ha-mqtt-discoverable)
pip install ovos-PHAL-sensors[pulse]       # PulseAudio sensors (pulsectl)
pip install ovos-PHAL-sensors[bluetooth]   # Bluetooth presence sensors (pybluez2)
pip install ovos-PHAL-sensors[screen]      # screen brightness (screen-brightness-control)
pip install ovos-PHAL-sensors[extras]      # everything above
```

A sensor whose extra is not installed is simply skipped; the bus output keeps working.

## Config

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "name": "my_phal_device",
      "time_between_checks": 15,
      "screen_sensors": true,
      "battery_sensors": true,
      "cpu_sensors": true,
      "memory_sensors": true,
      "network_sensors": true,
      "fan_sensors": true,
      "os_sensors": true,
      "apps_sensors": true,
      "pulseaudio_sensors": true,
      "bluetooth_sensors": true,
      "disable_bus": false,
      "disable_ha": false,
      "disable_filelog": true,
      "mqtt_config": {"host":  "192.168.1.8", "port": 1883},
      "ha_host": "http://192.168.1.8:8123",
      "ha_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiI2NGZmODYxY2M3ZDE0ZDZmODQ5..."
    }
  }
}
```

- `name`: the device name the sensors belong to
- `time_between_checks`: time to wait between sensor readings
- `disable_bus`: set to `true` to stop sending readings to the messagebus
- `disable_ha`: set to `true` to stop sending readings to Home Assistant
- `disable_filelog`: set to `true` to stop logging readings to a file
- `ha_host` (optional): the Home Assistant URL. Defaults to the host set in [ovos-PHAL-plugin-homeassistant](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-homeassistant), if configured there.
- `ha_token` (optional): the Home Assistant long-lived access token. Defaults to the token set in [ovos-PHAL-plugin-homeassistant](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-homeassistant), if configured there.
- `mqtt_config` (optional):
```
        host: str
        port: Optional[int] = 1883
        username: Optional[str] = None
        password: Optional[str] = None
        client_name: Optional[str] = None
        use_tls: Optional[bool] = False
        tls_key: Optional[str] = None
        tls_certfile: Optional[str] = None
        tls_ca_cert: Optional[str] = None

        discovery_prefix: str = "homeassistant"
        """The root of the topic tree where HA is listening for messages"""
        state_prefix: str = "hmd"
        """The root of the topic tree ha-mqtt-discovery publishes its state messages"""
```

The broker keeps the readings that are sent once or every 15 minutes. When the device is offline,
renamed or removed, Home Assistant can show the last of these readings as current.

### MQTT over TLS

Set `use_tls` to `true` and use the TLS port of the broker:

```json
"mqtt_config": {
  "host": "broker.example.com",
  "port": 8883,
  "username": "ovos",
  "password": "...",
  "use_tls": true,
  "tls_ca_cert": "/etc/ssl/certs/my_ca.crt"
}
```

- `use_tls`: encrypts the connection. Without `use_tls` or `tls_key`, the password and the
  readings go over the network in plain text.
- `tls_ca_cert`: the certificate of the CA (certificate authority) that signed the broker
  certificate. Leave it out if a public CA signed it.
- `tls_key` and `tls_certfile`: the client key and certificate, for a broker that asks
  for a client certificate. Set both, for example `"tls_key": "/etc/ssl/private/device.key"`
  and `"tls_certfile": "/etc/ssl/certs/device.crt"`. `tls_key` also turns on TLS. The
  plugin sends the `username` and `password` too, if you set them.

The certificate of the broker is always verified. `host` must be a name or an IP address
that the certificate lists.

If no sensors arrive, read the log of the plugin and the log of the broker:

- `CERTIFICATE_VERIFY_FAILED`: `tls_ca_cert` is wrong, or the certificate does not list `host`.
- `FileNotFoundError`: the path of a certificate or a key is wrong.
- `UNEXPECTED_EOF_WHILE_READING`: `port` is not the TLS port of the broker.
- `MQTT broker did not accept the connection: Not authorized`: the username or the password
  is wrong.
- `MQTT broker did not accept the connection: Unspecified error`: the broker rejected the
  client certificate.

The plugin writes the last two lines only if you set both `tls_key` and `username`. In
other setups, only the broker log shows a wrong password or a missing client certificate.

Restart the plugin after you change the config or a certificate.

## Bus API (always on)

Every reading is emitted on the OVOS messagebus. This is the default, dependency-free
output and the one other OVOS components should consume. Numeric and string readings
go out as `ovos.phal.sensor`; on/off readings as `ovos.phal.binary_sensor`:

````python
Message("ovos.phal.sensor",
         {"state": sensor.value,           # the reading (number / string)
          "sensor_id": f"{name}_{unique_id}",  # stable id, e.g. "mydevice_cpu_temperature"
          "device_name": name,             # the configured device name
          "name": unique_id,               # the sensor's own id, e.g. "temperature"
          "attributes": sensor.attrs})     # unit_of_measurement, icon, device_class, ...

Message("ovos.phal.binary_sensor",
         {"state": sensor.value,           # bool
          "sensor_id": f"{name}_{unique_id}",
          "device_name": name,
          "name": unique_id,
          "attributes": sensor.attrs})
````

Readings are **pushed** on the configured `time_between_checks` cadence — there is no
request/response topic. A consumer subscribes to both topics and keeps the latest
value per `sensor_id`. Set `disable_bus: true` only if you want to turn this off.

## Optional integrations

Beyond the always-on bus output, readings can also be forwarded to:

- **Home Assistant (REST)** — enable with `disable_ha: false` and set `ha_host`/`ha_token`. Needs the `[ha]` extra.
- **Home Assistant (MQTT discovery)** — enable by setting `mqtt_config`. Needs the `[mqtt]` extra. Use this *or* the REST logger, not both.
- **File log** — enable with `disable_filelog: false`; writes to `~/.local/state/sensors/readings.log`.

All three are off by default and their dependencies load only when enabled.

## Standalone (without OVOS)

The `ovos-sensors` command runs the collector as a plain daemon. If an OVOS
messagebus is reachable it connects and also emits `ovos.phal.sensor`; if not,
it runs **without OVOS at all** and just pushes to the integrations you enabled
(Home Assistant / MQTT). So you can point it at an MQTT broker on any Linux box:

```bash
pip install ovos-PHAL-sensors[mqtt]
ovos-sensors        # no OVOS needed — publishes sensors to MQTT/HA
```

Set `standalone: true` (or `disable_bus: true`) in the config to skip the bus
entirely and start immediately in HA/MQTT-only mode.

To run the tests against Home Assistant, start the [ha-testbed](https://github.com/OpenVoiceOS/ha-testbed) container and run `TESTBED_HA=http://127.0.0.1:8123 pytest tests/home_assistant`.

## Sensors

PulseAudio
```
PAHostnameSensor
PAVersionSensor
PAChannelCountSensor
PAPlaybackSensor
PABluezActiveSensor
PABluezConnectedSensor
PANowPlayingSensor
PADefaultSourceSensor
PADefaultSinkSensor
PAAudioPlayingSensor
```

OS Info
```
OSNameSensor
OSSystemSensor
BootTimeSensor
ReleaseSensor
MachineSensor
ArchitectureSensor
UptimeSensor
ProcessCountSensor
```

Running Applications
```
SystemdSensor
DBUSDaemonSensor
KDEConnectSensor
PipewireSensor
PlasmaShellSensor
PulseAudioSensor
FirefoxSensor
SpotifySensor
MiniDLNASensor
UPMPDCliSensor
```

Memory Usage
```
MemoryTotalSensor
MemoryUsageSensor
SwapUsageSensor
SwapTotalSensor
DiskUsageSensor
DiskPercentSensor
DiskTotalSensor
DiskReadBytesSensor
DiskWriteBytesSensor
```

CPU Usage
```
CPUTemperatureSensor
CPUUsageSensor
CPUCountSensor
CPUFrequencySensor
LoadAverage1Sensor
LoadAverage5Sensor
LoadAverage15Sensor
```

Raspberry Pi throttling (only when `vcgencmd` is present)
```
ThrottleStateSensor
UnderVoltageSensor
ThrottledSensor
```

Network Sensors
```
LocalIPSensor
ExternalIPSensor
NetworkBytesSentSensor
NetworkBytesRecvSensor
WifiSignalSensor
```

Screen Sensors
```
ScreenBrightnessSensor
```

Battery Sensors
```
BatterySensor
BatteryChargeSensor
BatteryCurrentSensor
BatteryStoredEnergySensor
BatteryPowerSensor
BatteryStatusSensor
BatteryVoltageSensor
```

Fan Sensors
```
CpuFanSensor
GpuFanSensor
```

BluetoothSensors
```
BluetoothDevicePresence
BluetoothDeviceName
BluetoothSpeakerConnected
```

## Related projects

- [ovos-PHAL-plugin-homeassistant](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-homeassistant): the Home Assistant integration this plugin can report readings to
- [OVOS-PHAL](https://github.com/OpenVoiceOS/ovos-PHAL): the platform abstraction layer this plugin runs under

## License

Apache-2.0
