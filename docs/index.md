# ovos-PHAL-sensors documentation

<!-- agent-hint
covers: the reading order of the documentation pages
source: ovos_PHAL_sensors/
generated: no
verify: python3 docs/check_examples.py
see: ../readme.md
-->

This plugin publishes the sensor readings of an OpenVoiceOS device, so that other programs can use them.

To install it, see the [README](../readme.md#install).

| Page | What you get there |
|---|---|
| [Configuration](configuration.md) | each key, its default and its effect |
| [Sensors](sensors.md) | each sensor, its id, how often the plugin reads it, and the limits |
| [Bus messages](bus-messages.md) | the two message types and their fields |
| [Home Assistant](home-assistant.md) | the REST output, the MQTT output, TLS and faults |
| [Standalone](standalone.md) | the `ovos-sensors` command |
