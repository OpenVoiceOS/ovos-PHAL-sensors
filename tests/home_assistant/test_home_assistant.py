"""The ``ovos-sensors`` program, an MQTT broker and Home Assistant. Only the battery is fake."""
import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

import pytest

if not os.environ.get("TESTBED_HA"):
    pytest.skip("set TESTBED_HA to run the tests against a Home Assistant testbed", allow_module_level=True)

HA = os.environ["TESTBED_HA"]
CONTROL = os.environ.get("TESTBED_CONTROL", "http://127.0.0.1:8099")
MQTT_PORT = int(os.environ.get("TESTBED_MQTT_PORT", 1883))

PROGRAM = """
import json, sys
from ovos_PHAL_sensors.sensors import battery
from ovos_PHAL_sensors.__main__ import standalone_launch
battery.get_battery_info = lambda: [json.load(open(sys.argv[1]))]
standalone_launch()
"""
BATTERY = {"capacity": 73, "voltage": 11.4, "current": 1.5, "power": 17.1, "charge": 3.2, "status": "Discharging"}


def http(url, body=None, token=None):
    headers = {"Content-Type": "application/json"} | ({"Authorization": f"Bearer {token}"} if token else {})
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=10) as reply:
        return reply.read().decode()


def eventually(read, expected, seconds=20):
    end = time.monotonic() + seconds
    while (value := read()) != expected and time.monotonic() < end:
        time.sleep(0.2)
    assert value == expected


class Sensors:
    """One run of the program, under a device name that Home Assistant does not know."""

    def __init__(self, path):
        self.path = path
        self.name = f"e2e{uuid.uuid4().hex[:8]}"
        self.token = json.loads(http(CONTROL + "/token"))["token"]
        self.process = None
        config = {"standalone": True, "name": self.name, "time_between_checks": 1,
                  "mqtt_config": {"host": "127.0.0.1", "port": MQTT_PORT},
                  "network_sensors": False, "fan_sensors": False, "app_sensors": False,
                  "pulseaudio_sensors": False, "bluetooth_sensors": False, "screen_sensors": False,
                  "rpi_sensors": False}
        (path / "mycroft").mkdir()
        (path / "mycroft" / "mycroft.conf").write_text(json.dumps({"PHAL": {"ovos-PHAL-sensors": config}}))
        self.set_battery()

    def set_battery(self, **changes):
        new = self.path / "battery.new"
        new.write_text(json.dumps(BATTERY | changes))
        new.replace(self.path / "battery.json")

    def start(self):
        env = os.environ | {"HOME": str(self.path), "XDG_CONFIG_HOME": str(self.path),
                            "XDG_DATA_HOME": str(self.path), "XDG_CACHE_HOME": str(self.path),
                            "XDG_STATE_HOME": str(self.path)}
        with open(self.path / "program.log", "a") as log:
            self.process = subprocess.Popen([sys.executable, "-c", PROGRAM, str(self.path / "battery.json")],
                                            env=env, stdout=log, stderr=log)
        # this reading is the last but a few of a cycle, and it repeats in each one
        eventually(lambda: self.state("batteryvoltagesensor"), "11.4", 60)

    def stop(self):
        self.process.send_signal(signal.SIGINT)
        try:
            self.process.wait(20)
        finally:
            self.process.kill()

    def entity(self, sensor):
        try:
            return json.loads(http(f"{HA}/api/states/sensor.{self.name}_{sensor}", token=self.token))
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            return {"state": None, "attributes": {}}

    def state(self, sensor):
        return self.entity(sensor)["state"]

    def device(self, sensor, attribute):
        template = f"{{{{ device_attr('sensor.{self.name}_{sensor}', '{attribute}') }}}}"
        return http(f"{HA}/api/template", {"template": template}, self.token)


@pytest.fixture
def sensors(tmp_path):
    sensors = Sensors(tmp_path)
    yield sensors
    if sensors.process:
        sensors.stop()


def fixed_readings():
    """Readings that do not change while the computer runs, read without the program."""
    with open("/proc/meminfo") as meminfo:
        memory_kb = int(meminfo.readline().split()[1])
    return {"memorytotalsensor": str(round(memory_kb / 1024, 3)),
            "cpucountsensor": str(os.sysconf("SC_NPROCESSORS_ONLN")),
            "ossystemsensor": os.uname().sysname,
            "releasesensor": os.uname().release,
            "machinesensor": os.uname().machine}


@pytest.mark.parametrize("sensor, state, unit, device_class, label", [
    ("batterysensor", "73", "%", "battery", "BatterySensor"),
    ("batteryvoltagesensor", "11.4", "V", "voltage", "BatteryVoltageSensor"),
    ("batterycurrentsensor", "-1.5", "A", "current", "BatteryCurrentSensor"),
    ("batterypowersensor", "-17.1", "W", "power", "BatteryPowerSensor"),
    ("batterychargesensor", "3.2", "Ah", None, "BatteryChargeSensor"),
    # 3.2 Ah at 11.4 V is 0.03648 kWh
    ("batterystoredenergysensor", "0.036", "kWh", "energy_storage", "BatteryStoredEnergySensor"),
])
def test_a_battery_reading(sensors, sensor, state, unit, device_class, label):
    sensors.start()
    eventually(lambda: sensors.state(sensor), state)
    attributes = sensors.entity(sensor)["attributes"]
    assert attributes["unit_of_measurement"] == unit
    assert attributes.get("device_class") == device_class
    assert attributes["friendly_name"] == f"{sensors.name} {label}"
    assert sensors.device(sensor, "name") == sensors.name
    assert sensors.device(sensor, "manufacturer") == "OpenVoiceOS"
    assert sensors.device(sensor, "model") == "ovos_PHAL_sensors"


def test_a_new_battery_level_shows_in_home_assistant(sensors):
    sensors.start()
    eventually(lambda: sensors.state("batterysensor"), "73")
    sensors.set_battery(capacity=41)
    eventually(lambda: sensors.state("batterysensor"), "41")


def test_the_fixed_readings_show_after_a_restart(sensors):
    sensors.start()
    sensors.stop()
    sensors.start()
    for sensor, state in fixed_readings().items():
        eventually(lambda: sensors.state(sensor), state)


@pytest.mark.xfail(strict=True, reason="the first state is not retained and is lost before Home Assistant subscribes")
def test_the_fixed_readings_show_on_the_first_start(sensors):
    sensors.start()
    for sensor, state in fixed_readings().items():
        eventually(lambda: sensors.state(sensor), state, 5)


@pytest.mark.xfail(strict=True, reason="the status has device class battery, so Home Assistant refuses its text")
def test_the_battery_status(sensors):
    sensors.start()
    sensors.stop()
    sensors.start()
    eventually(lambda: sensors.state("batterystatussensor"), "Discharging", 5)
