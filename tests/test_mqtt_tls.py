"""MQTT over TLS, against a local TLS socket that speaks enough MQTT 3.1.1 to
accept a client. The certificates come from the ``openssl`` command."""
import socket
import ssl
import subprocess
import threading

import pytest

from ovos_PHAL_sensors.device import BaseDevice
from ovos_PHAL_sensors.loggers.ha_mqtt import MQTTUpdater
from ovos_PHAL_sensors.sensors.base import NumericSensor, Sensor

CONNACK_ACCEPTED = b"\x20\x02\x00\x00"


class Reading(NumericSensor):
    value = 42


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
    """Accepts one client and records every byte it sends after the handshake."""

    def __init__(self, certs, require_client_cert):
        super().__init__(daemon=True)
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(certs / "server.crt", certs / "server.key")
        if require_client_cert:
            self.context.load_verify_locations(certs / "ca.crt")
            self.context.verify_mode = ssl.CERT_REQUIRED
        self.socket = socket.create_server(("127.0.0.1", 0))
        self.socket.settimeout(10)
        self.port = self.socket.getsockname()[1]
        self.received = b""
        self.got_state = threading.Event()

    def run(self):
        raw, _ = self.socket.accept()
        raw.settimeout(10)
        with self.context.wrap_socket(raw, server_side=True) as conn:
            self.received = conn.recv(4096)
            conn.sendall(CONNACK_ACCEPTED)
            while data := conn.recv(4096):
                self.received += data
                if b"/state42" in self.received:
                    self.got_state.set()


@pytest.fixture
def no_loggers(monkeypatch):
    monkeypatch.setattr(Sensor, "loggers", [])
    monkeypatch.setattr(MQTTUpdater, "mqtt_settings", None)
    monkeypatch.setattr(MQTTUpdater, "device_info", None)


@pytest.mark.parametrize("client_cert", [
    False,
    pytest.param(True, marks=pytest.mark.xfail(
        strict=True, reason="OpenVoiceOS/ovos-PHAL-sensors#1")),
])
def test_tls_sends_credentials_and_readings(certs, no_loggers, client_cert):
    broker = TLSBroker(certs, require_client_cert=client_cert)
    broker.start()
    config = {"host": "127.0.0.1", "port": broker.port,
              "username": "ovos", "password": "secret",
              "use_tls": True, "tls_ca_cert": str(certs / "ca.crt")}
    if client_cert:
        config["tls_key"] = str(certs / "client.key")
        config["tls_certfile"] = str(certs / "client.crt")

    BaseDevice.bind("dev", None, None, disable_mqtt=False, mqtt_config=config)
    Reading("probe", "dev").sensor_update()

    assert broker.got_state.wait(10), broker.received
    # an MQTT CONNECT packet ends with the length-prefixed username and password
    assert b"\x00\x04ovos\x00\x06secret" in broker.received
