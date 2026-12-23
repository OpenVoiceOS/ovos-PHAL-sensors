"""MQTT over TLS, against a local TLS socket that speaks enough MQTT 3.1.1 to
accept a client. The certificates come from the ``openssl`` command."""
import socket
import ssl
import subprocess
import threading
import time

import pytest

from ovos_PHAL_sensors.device import BaseDevice
from ovos_PHAL_sensors.loggers import ha_mqtt
from ovos_PHAL_sensors.loggers.ha_mqtt import MQTTUpdater
from ovos_PHAL_sensors.sensors.base import BooleanSensor, NumericSensor, Sensor

CONNACK_ACCEPTED = b"\x20\x02\x00\x00"
CONNACK_NOT_AUTHORIZED = b"\x20\x02\x00\x05"


class Reading(NumericSensor):
    value = 42


class Switch(BooleanSensor):
    value = True


def _openssl(*args):
    subprocess.run(["openssl", *map(str, args)], check=True, capture_output=True)


@pytest.fixture(scope="module")
def certs(tmp_path_factory):
    path = tmp_path_factory.mktemp("certs")
    _openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", 2,
             "-subj", "/CN=test CA", "-keyout", path / "ca.key", "-out", path / "ca.crt",
             "-addext", "keyUsage=critical,keyCertSign")
    (path / "ext").write_text("subjectAltName=IP:127.0.0.1\n"
                              "authorityKeyIdentifier=keyid\n")
    for name in ("server", "client"):
        _openssl("req", "-newkey", "rsa:2048", "-nodes", "-subj", f"/CN={name}",
                 "-keyout", path / f"{name}.key", "-out", path / f"{name}.csr")
        _openssl("x509", "-req", "-days", 2, "-in", path / f"{name}.csr",
                 "-CA", path / "ca.crt", "-CAkey", path / "ca.key", "-CAcreateserial",
                 "-extfile", path / "ext", "-out", path / f"{name}.crt")
    return path


class TLSBroker(threading.Thread):
    """Records the bytes of each connection, one client at a time."""

    def __init__(self, certs, require_client_cert, answer=CONNACK_ACCEPTED):
        super().__init__(daemon=True)
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(certs / "server.crt", certs / "server.key")
        self.answer = answer
        if require_client_cert:
            self.context.load_verify_locations(certs / "ca.crt")
            self.context.verify_mode = ssl.CERT_REQUIRED
        else:
            # ha_mqtt_discoverable closes the connection without a read, and
            # bytes that it did not read make TCP discard the last packets
            self.context.num_tickets = 0
            self.answer = b""
        self.socket = socket.create_server(("127.0.0.1", 0))
        self.port = self.socket.getsockname()[1]
        self.connections = []
        self.client = None

    def run(self):
        while True:
            try:
                raw, _ = self.socket.accept()
            except OSError:  # the socket is closed
                return
            self.connections.append(b"")
            try:
                with self.context.wrap_socket(raw, server_side=True) as self.client:
                    self.connections[-1] += self.client.recv(4096)
                    if self.answer is None:
                        continue
                    self.client.sendall(self.answer)
                    while data := self.client.recv(4096):
                        self.connections[-1] += data
            except OSError:  # rejected certificate, or closed by the test
                pass

    def wait_for(self, data, connection=0):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if len(self.connections) > connection and data in self.connections[connection]:
                return
            time.sleep(0.01)
        pytest.fail(f"{data} not in {self.connections}")

    def drop_client(self):
        self.client.shutdown(socket.SHUT_RDWR)


@pytest.fixture
def start_broker(certs):
    brokers = []

    def start(*args, **kwargs):
        brokers.append(TLSBroker(certs, *args, **kwargs))
        brokers[-1].start()
        return brokers[-1]

    yield start
    for broker in brokers:
        broker.socket.close()


@pytest.fixture(autouse=True)
def clean_loggers(monkeypatch):
    monkeypatch.setattr(Sensor, "loggers", [])
    yield
    MQTTUpdater.shutdown()


def _bind(certs, port, client_cert, **overrides):
    config = {"host": "127.0.0.1", "port": port,
              "username": "ovos", "password": "secret", "client_name": "device1",
              "use_tls": True, "tls_ca_cert": str(certs / "ca.crt")}
    if client_cert:
        config["tls_key"] = str(certs / "client.key")
        config["tls_certfile"] = str(certs / "client.crt")
    BaseDevice.bind("dev", None, None, disable_mqtt=False,
                    mqtt_config=config | overrides)


@pytest.mark.parametrize("client_cert", [False, True])
@pytest.mark.parametrize("sensor, state", [
    (Reading("probe", "dev"), b"/state42"),
    (Switch("probe", "dev"), b"/stateon"),
])
def test_tls_sends_credentials_and_readings(certs, start_broker, client_cert, sensor, state):
    broker = start_broker(require_client_cert=client_cert)
    _bind(certs, broker.port, client_cert)
    sensor.sensor_update()

    broker.wait_for(state)
    # an MQTT CONNECT packet ends with these length-prefixed strings
    assert b"\x00\x07device1\x00\x04ovos\x00\x06secret" in broker.connections[0]


@pytest.mark.parametrize("client_cert", [False, True])
def test_untrusted_broker_gets_no_credentials(certs, start_broker, client_cert):
    broker = start_broker(require_client_cert=client_cert)
    _bind(certs, broker.port, client_cert, tls_ca_cert=None)  # not a public CA

    with pytest.raises(ssl.SSLCertVerificationError):
        Reading("probe", "dev").sensor_update()
    assert b"".join(broker.connections) == b""


def test_client_cert_connection_is_shared_and_closed(certs, start_broker):
    broker = start_broker(require_client_cert=True)
    _bind(certs, broker.port, client_cert=True)
    Reading("probe", "dev").sensor_update()
    Switch("probe", "dev").sensor_update()
    broker.wait_for(b"/state42")
    broker.wait_for(b"/stateon")

    MQTTUpdater.shutdown()
    broker.wait_for(b"\xe0\x00")  # MQTT DISCONNECT
    assert len(broker.connections) == 1


def test_client_cert_connection_opens_again_after_a_loss(certs, start_broker):
    broker = start_broker(require_client_cert=True)
    _bind(certs, broker.port, client_cert=True)
    Reading("probe", "dev").sensor_update()
    broker.wait_for(b"/state42")

    broker.drop_client()
    deadline = time.monotonic() + 10
    while MQTTUpdater._client.is_connected():
        assert time.monotonic() < deadline
        time.sleep(0.01)
    Reading("probe", "dev").sensor_update()
    broker.wait_for(b"/state42", connection=1)


@pytest.mark.parametrize("answer, reason", [
    (CONNACK_NOT_AUTHORIZED, "Not authorized"),
    (None, "Unspecified error"),  # closes the connection, as for a bad certificate
])
def test_refusal_is_logged_once_and_not_raised(certs, start_broker, monkeypatch, answer, reason):
    errors = []
    monkeypatch.setattr(ha_mqtt.LOG, "error", errors.append)
    broker = start_broker(require_client_cert=True, answer=answer)
    _bind(certs, broker.port, client_cert=True)
    for _ in range(2):
        MQTTUpdater._retry_at = 0
        Reading("probe", "dev").sensor_update()
    assert len(broker.connections) == 2
    assert errors == [f"MQTT broker did not accept the connection: {reason}"]


def test_failed_attempt_is_shared_by_the_next_readings(certs, monkeypatch):
    attempts = []

    def connect(mqtt):
        attempts.append(mqtt)
        raise ConnectionRefusedError("from the plugin")

    monkeypatch.setattr(MQTTUpdater, "_connect", connect)
    _bind(certs, 1, client_cert=True)
    for _ in range(3):
        with pytest.raises(ConnectionRefusedError, match="from the plugin"):
            Reading("probe", "dev").sensor_update()
    assert len(attempts) == 1

    MQTTUpdater._retry_at = 0
    with pytest.raises(ConnectionRefusedError, match="from the plugin"):
        Reading("probe", "dev").sensor_update()
    assert len(attempts) == 2


def test_unreadable_key_does_not_stop_the_startup(certs):
    """The error belongs to the reading, so the other loggers still start."""
    _bind(certs, 1, client_cert=True, tls_key="/nope.key")
    with pytest.raises(FileNotFoundError):
        Reading("probe", "dev").sensor_update()


@pytest.mark.parametrize("tls, warns", [
    ({"tls_ca_cert": "ca.crt"}, True),
    ({"tls_ca_cert": "ca.crt", "use_tls": True}, False),
    ({"tls_ca_cert": "ca.crt", "tls_key": "client.key"}, False),
    ({}, False),
])
def test_warns_when_ca_is_set_but_tls_is_off(monkeypatch, tls, warns):
    warnings = []
    monkeypatch.setattr(ha_mqtt.LOG, "warning", warnings.append)
    BaseDevice.bind("dev", None, None, disable_mqtt=False,
                    mqtt_config={"host": "127.0.0.1", **tls})
    assert bool(warnings) is warns
