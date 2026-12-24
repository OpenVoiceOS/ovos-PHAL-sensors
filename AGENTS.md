# AGENTS.md: ovos-PHAL-sensors

A PHAL plugin that reads the sensors of the device and publishes them on the OVOS messagebus, to Home Assistant (REST or MQTT) and to a log file.

## Map

| Path | Content |
|---|---|
| `ovos_PHAL_sensors/__init__.py` | `PHALSensors` (the plugin) and `OVOSDevice` (the sensor list and the group flags) |
| `ovos_PHAL_sensors/device.py` | `BaseDevice`: sets up the outputs and reads the sensors |
| `ovos_PHAL_sensors/__main__.py` | the `ovos-sensors` command |
| `ovos_PHAL_sensors/sensors/` | one module for each sensor group; `extra/` holds PulseAudio, Bluetooth, screen and Wi-Fi |
| `ovos_PHAL_sensors/loggers/` | the outputs: messagebus, log file, Home Assistant REST, MQTT |
| `ovos_PHAL_sensors/version.py` | written by the release workflow, never by hand |
| `pyproject.toml` | metadata, extras, the `opm.phal` entry point and the console script |
| `tests/` | the test suite |
| `docs/` | user documentation, with `check_examples.py` |

The README file is `readme.md`, and `pyproject.toml` names it.

## Setup and tests

`.github/workflows/build-tests.yml` builds the wheel, installs it with the `mqtt` extra and runs `pytest tests -v`. `.github/workflows/lint.yml` runs ruff. The local form:

```bash
uv venv .venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[mqtt]" pytest "ruff==0.15.22"
HOME=$(mktemp -d) .venv/bin/pytest tests -v
.venv/bin/ruff check .
python3 docs/check_examples.py
```

Keep the temporary `HOME`. The test suite deletes `~/.local/state/sensors` ([issue 23](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/23)). `tests/test_mqtt_tls.py` needs the `openssl` command.

The ruff version is the one that the shared workflow in `OpenVoiceOS/gh-automations` pins.

`.github/workflows/home_assistant.yml` runs `tests/home_assistant` against a Home Assistant container. Without `TESTBED_HA`, pytest skips these tests. To run them, start the [ha-testbed](https://github.com/OpenVoiceOS/ha-testbed) container and run `TESTBED_HA=http://127.0.0.1:8123 .venv/bin/pytest tests/home_assistant`.

## Rules that tests enforce

- The package imports without the optional packages (`test_import_smoke.py`).
- An import creates no log directory, and the file logger does not propagate to the root logger (`test_file_logger_lazy.py`).
- The bus message has the fields `state`, `sensor_id`, `device_name`, `name` and `attributes` (`test_bus_contract.py`).
- A group flag that is off removes the sensors of the group (`test_config_gating.py`).
- A sensor that fails three times in sequence is not read again (`test_self_disable.py`).
- The battery and external IP sensors report a default value when the hardware or the network is missing (`test_headless_safety.py`).
- Memory, disk and network sizes are in MB (`test_memory_units.py`, `test_new_sensors.py`).
- MQTT over TLS verifies the broker and sends the user name and password (`test_mqtt_tls.py`).
- `PHALSensors.shutdown()` stops the Bluetooth thread (`test_shutdown.py`).
- `ovos-sensors` runs without a messagebus (`test_standalone.py`).

## Other checks

The workflows also check the licenses of the dependencies, known vulnerabilities, the repository files and the detection of the plugin by `ovos-plugin-manager`.

A pull request targets `dev`. A merge to `dev` runs the workflow that publishes a prerelease, except when the pull request changes only documentation pages and images.

When you change a sensor, a configuration key, an extra or a bus field, change `docs/` and run `python3 docs/check_examples.py`.
