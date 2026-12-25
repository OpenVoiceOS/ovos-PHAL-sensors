# Home Assistant

<!-- agent-hint
covers: the REST output, the MQTT output, MQTT over TLS, faults and limits
source: ovos_PHAL_sensors/loggers/ha_http.py, ovos_PHAL_sensors/loggers/ha_mqtt.py, ovos_PHAL_sensors/device.py
generated: no
verify: python3 docs/check_examples.py
see: configuration.md
-->

This page shows how to send the readings to Home Assistant. There are two ways, REST and MQTT. Use one of them: with both, Home Assistant gets each reading two times.

![Screenshot of sensor readings from this plugin](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/assets/33701864/c13e694c-1b3d-4cb1-bae6-5c851560b135)

## MQTT

Install the `mqtt` extra, then give the broker in `mqtt_config`:

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "mqtt_config": {
        "host": "192.168.1.8",
        "port": 1883
      }
    }
  }
}
```

The plugin uses MQTT discovery, so Home Assistant adds the sensors to one device with the `name` of the plugin. The name of each entity is the class name, for example `CPUTemperatureSensor`. A Bluetooth entity has the device address or the device name instead.

The keys of `mqtt_config` are the MQTT settings of `ha-mqtt-discoverable`, which also gives the defaults:

| Key | Default | Content |
|---|---|---|
| `host` | `homeassistant` | name or address of the broker |
| `port` | `1883` | port of the broker |
| `username` | not set | user name |
| `password` | not set | password |
| `client_name` | not set | MQTT client id, see the limits below |
| `use_tls` | `false` | `true` encrypts the connection |
| `tls_ca_cert` | not set | certificate of the CA that signed the broker certificate |
| `tls_certfile` | not set | client certificate |
| `tls_key` | not set | client key, which also turns on TLS |
| `discovery_prefix` | `homeassistant` | root of the discovery topics |
| `state_prefix` | `hmd` | root of the state topics |

## MQTT over TLS

Set `use_tls` to `true` and use the TLS port of the broker:

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "mqtt_config": {
        "host": "broker.example.com",
        "port": 8883,
        "username": "ovos",
        "password": "...",
        "use_tls": true,
        "tls_ca_cert": "/etc/ssl/certs/my_ca.crt"
      }
    }
  }
}
```

- Without `use_tls` or `tls_key`, the password and the readings go over the network in plain text.
- If a public CA signed the broker certificate, leave out `tls_ca_cert`.
- For a broker that asks for a client certificate, set `tls_key` and `tls_certfile`. The plugin also sends `username` and `password` if you set them.
- The plugin always verifies the certificate of the broker. The certificate must list the `host` that you give.

Restart the plugin after you change the configuration or a certificate.

## REST

Install the `ha` extra. Then set `disable_ha` to `false`, and give the URL and a long-lived access token:

```json
{
  "PHAL": {
    "ovos-PHAL-sensors": {
      "disable_ha": false,
      "ha_host": "http://192.168.1.8:8123",
      "ha_token": "..."
    }
  }
}
```

If `ha_host` or `ha_token` is not set, the plugin takes the value from the configuration block of [ovos-PHAL-plugin-homeassistant](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-homeassistant), which is an archived plugin. That plugin does not have to be installed.

The plugin writes each reading to the state of one entity: `sensor.ovos_<sensor_id>`, or `binary_sensor.ovos_<sensor_id>` with the state `on` or `off`. [Bus messages](bus-messages.md) gives the form of `sensor_id`.

## Faults

If no sensors arrive, read the log of the plugin and the log of the broker or of Home Assistant.

| Log text | Cause |
|---|---|
| `CERTIFICATE_VERIFY_FAILED` | `tls_ca_cert` is wrong, or the certificate does not list `host` |
| `FileNotFoundError` | the path of a certificate or a key is wrong |
| `UNEXPECTED_EOF_WHILE_READING` | `port` is not the TLS port of the broker |
| `MQTT broker did not accept the connection: Not authorized` | the user name or the password is wrong |
| `MQTT broker did not accept the connection: Unspecified error` | the broker rejected the client certificate |

The plugin writes the last two lines only if you set both `tls_key` and `username`. In other setups, a wrong password gives no line in the plugin log ([issue 22](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/22)).

The REST output logs a failed request only at the debug level, and does not check the answer of Home Assistant.

## Limits

- With `client_name` set, readings can be lost ([issue 20](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/20)). Leave `client_name` out.
- If the MQTT broker is not reachable, the reading fails on the MQTT output and on the messagebus output ([issue 30](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/30)). After three failures in sequence, the plugin stops reading that sensor until the next start. A sensor with the read rate `once` gets only one attempt, so start the broker before the plugin.
- The broker keeps the readings with the read rates `once` and `15 min`. When the device is offline, renamed or removed, Home Assistant can show the last of these readings as current.
- With `wifi_sensors` on, all access points share one `SignalLevelSensor` entity on MQTT, because the MQTT topic comes from the class name ([issue 25](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/25)). Its value mixes the signal levels of the access points. Use the messagebus or REST output for this group.

---
[← Prev](bus-messages.md) · [Home](index.md) · [Next →](standalone.md)
