# Standalone

<!-- agent-hint
covers: the ovos-sensors command
source: ovos_PHAL_sensors/__main__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: home-assistant.md, configuration.md
-->

The `ovos-sensors` command runs the plugin as its own program. Use it on a computer that sends sensors to Home Assistant and runs no OpenVoiceOS service.

```bash
uv pip install --prerelease=allow "ovos-PHAL-sensors[mqtt]"
ovos-sensors
```

The command reads the same configuration as the plugin: `PHAL`, `ovos-PHAL-sensors` in `mycroft.conf`. Set an output there, for example [MQTT](home-assistant.md#mqtt). The command has no options.

At the start, the command waits up to 5 seconds for the OVOS messagebus:

- If the messagebus answers, the command also publishes the readings on it.
- If the messagebus does not answer, the command runs with the other outputs only.

Set `standalone` or `disable_bus` to `true` to skip the connection.

Stop the command with Ctrl+C or with a `SIGTERM` signal.

Do not run the command on a device where the PHAL service already loads the plugin, or the device publishes each reading two times.

---
[← Prev](home-assistant.md) · [Home](index.md)
