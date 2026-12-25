# Sensors

<!-- agent-hint
covers: each sensor class, its id, its read rate, its value and the limits
source: ovos_PHAL_sensors/__init__.py, ovos_PHAL_sensors/device.py, ovos_PHAL_sensors/sensors/
generated: no
verify: python3 docs/check_examples.py
see: bus-messages.md, configuration.md
-->

This page lists the sensors of each group, so that you can find a reading and know what its value means.

## Read rate and ids

The plugin reads the sensors, waits `time_between_checks` seconds, and starts the next cycle. The column "Read" gives the rate:

- `once`: one time after the start.
- `15 min`: at most one time in 15 minutes.
- `each cycle`: in each cycle.

The full sensor id is `<name>_<group>_<id>`, in lower case. With the default `name`, the CPU temperature is `ovosdevice_cpu_temperature`. Some Bluetooth and Wi-Fi ids have a different form.

If a sensor fails three times in sequence, the plugin stops reading it until the next start. A sensor with the read rate `once` gets only one attempt.

## CPU (`cpu_sensors`)

Group `cpu`.

| Id | Class | Value | Read |
|---|---|---|---|
| `temperature` | `CPUTemperatureSensor` | °C from the `coretemp` or `cpu_thermal` driver, `0` with no such driver | each cycle |
| `usage_percent` | `CPUUsageSensor` | % of CPU use over one second | each cycle |
| `count` | `CPUCountSensor` | number of CPUs | once |
| `frequency` | `CPUFrequencySensor` | MHz, `0` when unknown | each cycle |
| `load_average_1` | `LoadAverage1Sensor` | load average, 1 minute | each cycle |
| `load_average_5` | `LoadAverage5Sensor` | load average, 5 minutes | each cycle |
| `load_average_15` | `LoadAverage15Sensor` | load average, 15 minutes | each cycle |

## Memory and disk (`memory_sensors`)

Group `memory`. The unit MB is 1024 × 1024 bytes. `disk_usage`, `disk_percent` and `disk_total` report the file system at `/`. `disk_read_bytes` and `disk_write_bytes` count all the disks.

| Id | Class | Value | Read |
|---|---|---|---|
| `total` | `MemoryTotalSensor` | memory size in MB | once |
| `usage_percent` | `MemoryUsageSensor` | % of memory in use | each cycle |
| `swap_percent` | `SwapUsageSensor` | % of swap in use | 15 min |
| `swap_total` | `SwapTotalSensor` | swap size in MB | once |
| `disk_usage` | `DiskUsageSensor` | disk space in use, MB | 15 min |
| `disk_percent` | `DiskPercentSensor` | % of disk space in use | 15 min |
| `disk_total` | `DiskTotalSensor` | disk size in MB | once |
| `disk_read_bytes` | `DiskReadBytesSensor` | MB read from the disks | each cycle |
| `disk_write_bytes` | `DiskWriteBytesSensor` | MB written to the disks | each cycle |

Limit: with `cpu_sensors` on, the plugin does not publish the memory `usage_percent`, because the CPU sensor has the same id ([issue 25](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/25)).

## Network (`network_sensors`)

Group `network`.

| Id | Class | Value | Read |
|---|---|---|---|
| `external_ip` | `ExternalIPSensor` | address that `https://api.ipify.org` returns, `0.0.0.0` when the request fails | 15 min |
| `local_ip` | `LocalIPSensor` | address of the local network interface, or `127.0.0.1` | 15 min |
| `bytes_sent` | `NetworkBytesSentSensor` | MB sent | each cycle |
| `bytes_recv` | `NetworkBytesRecvSensor` | MB received | each cycle |
| `wifi_signal` | `WifiSignalSensor` | signal level in dBm of the first interface in `/proc/net/wireless`, `0` with none | each cycle |

## Battery (`battery_sensors`)

Group `battery`. The plugin reads the first battery that it finds in `/sys/class/power_supply`. With no battery, the status is `unknown` and the other values are `0`.

| Id | Class | Value | Read |
|---|---|---|---|
| `percent` | `BatterySensor` | charge level in % | each cycle |
| `charge` | `BatteryChargeSensor` | charge in Ah | each cycle |
| `current` | `BatteryCurrentSensor` | A, negative during discharge | each cycle |
| `stored_energy` | `BatteryStoredEnergySensor` | kWh, from charge and voltage | each cycle |
| `power` | `BatteryPowerSensor` | W, negative during discharge | each cycle |
| `status` | `BatteryStatusSensor` | status text of the kernel | 15 min |
| `voltage` | `BatteryVoltageSensor` | V | each cycle |

## Fans (`fan_sensors`)

Group `fan`.

| Id | Class | Value | Read |
|---|---|---|---|
| `cpu_fan_percent` | `CpuFanSensor` | reading of the fan with the label `cpu_fan`, `0` with none | each cycle |
| `gpu_fan_percent` | `GpuFanSensor` | reading of the fan with the label `gpu_fan`, `0` with none | each cycle |

Limit: the unit of these sensors is `%`, but the value is the fan speed that `psutil` reads, in RPM ([issue 26](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/26)).

## Operating system (`os_sensors`)

Group `os`.

| Id | Class | Value | Read |
|---|---|---|---|
| `name` | `OSNameSensor` | Python `os.name` | once |
| `system` | `OSSystemSensor` | system name, for example `Linux` | once |
| `boot_time` | `BootTimeSensor` | boot time as Unix time, in text | once |
| `release` | `ReleaseSensor` | release of the operating system | once |
| `machine` | `MachineSensor` | machine type | once |
| `architecture` | `ArchitectureSensor` | `64bit` or `32bit` | once |
| `uptime` | `UptimeSensor` | seconds since boot | each cycle |
| `process_count` | `ProcessCountSensor` | number of processes | each cycle |

## Running programs (`app_sensors`)

Group `os`. Each sensor is true when a process with one of the names runs.

| Id | Class | Process | Read |
|---|---|---|---|
| `systemd_running` | `SystemdSensor` | `systemd` | 15 min |
| `dbus_daemon_running` | `DBUSDaemonSensor` | `dbus-daemon` | 15 min |
| `kdeconnect_running` | `KDEConnectSensor` | `kdeconnectd` | 15 min |
| `pipewire_running` | `PipewireSensor` | `pipewire` | 15 min |
| `plasmashell_running` | `PlasmaShellSensor` | `plasmashell` | 15 min |
| `pulseaudio_running` | `PulseAudioSensor` | `pulseaudio` | 15 min |
| `firefox_running` | `FirefoxSensor` | `firefox` | 15 min |
| `spotify_running` | `SpotifySensor` | `spotify`, `rasspotify`, `librespot`, `spotifyd` | 15 min |
| `minidlnad_running` | `MiniDLNASensor` | `minidlnad` | 15 min |
| `upmpdcli_running` | `UPMPDCliSensor` | `upmpdcli` | 15 min |

## Screen (`screen_sensors`)

Group `screen`. Needs the `screen` extra.

| Id | Class | Value | Read |
|---|---|---|---|
| `brightness_percent` | `ScreenBrightnessSensor` | brightness of the first display in % | each cycle |

## PulseAudio (`pulseaudio_sensors`)

Group `pulseaudio`. Needs the `pulse` extra and a PulseAudio server.

| Id | Class | Value | Read |
|---|---|---|---|
| `hostname` | `PAHostnameSensor` | host name of the server | once |
| `version` | `PAVersionSensor` | version of the server | once |
| `channel_count` | `PAChannelCountSensor` | channel count of the server | once |
| `is_playing` | `PAPlaybackSensor` | true when a stream plays | 15 min |
| `bluez_active` | `PABluezActiveSensor` | true when a stream plays to a Bluetooth sink | 15 min |
| `bluez_connected` | `PABluezConnectedSensor` | true when a Bluetooth sink exists | 15 min |
| `now_playing` | `PANowPlayingSensor` | names of the streams that play | each cycle |
| `is_playing` | `PAAudioPlayingSensor` | true when a stream with a name plays | each cycle |
| `default_source` | `PADefaultSourceSensor` | default input | each cycle |
| `default_sink` | `PADefaultSinkSensor` | default output | each cycle |

The two Bluetooth checks look for sinks with the driver `module-bluez5-device.c`.

Limit: `PAPlaybackSensor` and `PAAudioPlayingSensor` have the same id, `is_playing`. After the first cycle, only `PAAudioPlayingSensor` publishes it ([issue 25](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/25)).

## Raspberry Pi throttling (`rpi_sensors`)

Group `cpu`. The plugin adds these sensors only when the `vcgencmd` command exists. They read `vcgencmd get_throttled`.

| Id | Class | Value | Read |
|---|---|---|---|
| `throttle_state` | `ThrottleStateSensor` | state text, see below | 15 min |
| `under_voltage` | `UnderVoltageSensor` | true when the "under-voltage occurred" bit is set | 15 min |
| `throttled` | `ThrottledSensor` | true when the "throttling occurred" bit is set | 15 min |

The values of `throttle_state`:

- `under-voltage`, `throttled`, `freq-capped`, `soft-temp-limit`: the condition is active.
- `under-voltage (occurred)`: no condition is active, but one of the four occurred. The text is the same for each of the four.
- `ok`: no condition is active and none occurred.
- `n/a`: the plugin cannot read the state.

## Bluetooth (`bluetooth_sensors`)

Group `bluetooth`. Needs the `bluetooth` extra. A thread scans for devices with a pause of 30 seconds between scans. With the `pulse` extra, it also reads the Bluetooth sinks of PulseAudio. In that case it needs a PulseAudio server: without one, the thread stops and the plugin publishes no Bluetooth sensors ([issue 29](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/29)). In an id, `<mac>` is the device address with `_` as separator.

| Id | Class | Value | Read |
|---|---|---|---|
| `<mac>` | `BluetoothDevicePresence` | true when the device was seen in the last 60 seconds | 15 min |
| `<mac>_name` | `BluetoothDeviceName` | device name | once |
| `<mac>_connected` | `BluetoothSpeakerConnected` | speaker connection state | each cycle |

The ids of `BluetoothDevicePresence` and `BluetoothDeviceName` start with `bluetooth_`, without the device `name`.

Limits:

- `BluetoothSpeakerConnected` reports false, also for a connected speaker ([issue 27](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/27)).
- The id of a speaker that PulseAudio reports holds the name of the scan thread, for example `thread1_`, before the address ([issue 28](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/28)).

## Wi-Fi scan (`wifi_sensors`)

This group is off by default. In each cycle, the plugin runs `iwlist scan` and makes two sensors for each access point. The `iwlist` command can need root for a full scan.

| Id | Class | Value | Read |
|---|---|---|---|
| `<mac>_signal_level` | `SignalLevelSensor` | signal level of the access point | each cycle |
| `essid` | `ESSIDSensor` | network name | 15 min |

The full id of `SignalLevelSensor` is `<name>_wifi_<name>_<mac>_signal_level`. The full id of `ESSIDSensor` is `wifi_<mac>_essid`.

Limits:

- All access points use the id `essid`, so the plugin publishes the network name of only one of them ([issue 25](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/25)).
- If the `iwlist` command does not exist, the plugin stops publishing all readings ([issue 29](https://github.com/OpenVoiceOS/ovos-PHAL-sensors/issues/29)).

---
[← Prev](configuration.md) · [Home](index.md) · [Next →](bus-messages.md)
