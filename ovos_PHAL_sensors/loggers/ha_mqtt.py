import platform
from threading import Event, Lock
from time import monotonic

from ovos_utils.log import LOG

from ovos_PHAL_sensors.loggers.base import SensorLogger
from ovos_PHAL_sensors.sensors.base import _norm

# ``ha_mqtt_discoverable`` (and its paho-mqtt dependency) is an OPTIONAL extra,
# pulled only by ``pip install ovos-PHAL-sensors[mqtt]``. It is imported lazily
# inside the methods below so that merely importing this module — which happens
# whenever the plugin loads — never requires it. The native OVOS bus logger is
# the always-on path and has no such dependency.


class MQTTUpdater(SensorLogger):
    # Configure the required parameters for the MQTT broker
    mqtt_settings = None
    device_info = None

    # connection for a broker that asks for a client certificate and a password
    _client = None
    _client_lock = Lock()
    _connect_error = None
    _retry_at = 0
    _failure_logged = False

    @classmethod
    def bind_device(cls, name, mqtt_settings):
        from ha_mqtt_discoverable import DeviceInfo

        if mqtt_settings.tls_ca_cert and not (mqtt_settings.use_tls or mqtt_settings.tls_key):
            LOG.warning("mqtt_config sets tls_ca_cert but not use_tls: "
                        "the MQTT connection is not encrypted")

        cls.shutdown()
        cls._connect_error = None
        cls._retry_at = 0
        cls._failure_logged = False
        cls.mqtt_settings = mqtt_settings
        cls.device_info = DeviceInfo(name=name,
                                     identifiers=[_norm(name)],
                                     sw_version=platform.release(),
                                     model="ovos_PHAL_sensors",
                                     hw_version=platform.machine(),
                                     manufacturer="OpenVoiceOS")

    @classmethod
    def shutdown(cls):
        with cls._client_lock:
            cls._disconnect()

    @classmethod
    def _disconnect(cls):
        if cls._client is not None:
            cls._client.disconnect()
            cls._client.loop_stop()
            cls._client = None

    @classmethod
    def _get_mqtt_settings(cls):
        """Return the MQTT settings for one reading.

        ha_mqtt_discoverable drops the username and password when a client
        certificate is set. For that case only, the settings carry a client
        that sends both. It is opened by the first reading, and again by the
        first reading after the connection is lost."""
        mqtt = cls.mqtt_settings
        if mqtt.client or not (mqtt.tls_key and mqtt.username):
            return mqtt
        with cls._client_lock:
            connected = cls._client is not None and cls._client.is_connected()
            if not connected and monotonic() >= cls._retry_at:
                cls._disconnect()
                cls._connect_error = None
                try:
                    cls._client = cls._connect(mqtt)
                except OSError as err:
                    cls._connect_error = err
                if cls._client is None or not cls._client.is_connected():
                    # the readings that wait for the lock share this result
                    cls._retry_at = monotonic() + 5
            if cls._connect_error:
                raise cls._connect_error.with_traceback(None)
            return mqtt.model_copy(update={"client": cls._client})

    @classmethod
    def _connect(cls, mqtt):
        """Return a client that has the answer of the broker.

        A broker that does not accept the client is logged, not raised, so it
        does not stop the readings of the other loggers."""
        from paho.mqtt.client import CallbackAPIVersion, Client

        answers = []
        answered = Event()

        def on_answer(client, userdata, flags, reason_code, properties):
            answers.append(reason_code)
            answered.set()

        client = Client(CallbackAPIVersion.VERSION2, client_id=mqtt.client_name,
                        reconnect_on_failure=False)
        client.on_connect = on_answer
        # TLS 1.3 reports a rejected client certificate as a disconnection
        client.on_disconnect = on_answer
        client.tls_set(ca_certs=mqtt.tls_ca_cert, certfile=mqtt.tls_certfile,
                       keyfile=mqtt.tls_key)
        client.username_pw_set(mqtt.username, mqtt.password)
        # a short keepalive finds a connection that died without a message
        client.connect(mqtt.host, mqtt.port, keepalive=10)
        client.loop_start()
        answered.wait(5)
        if answers and not answers[0].is_failure:
            cls._failure_logged = False
        elif not cls._failure_logged:
            cls._failure_logged = True
            LOG.error("MQTT broker did not accept the connection: "
                      f"{answers[0] if answers else 'no answer'}")
        return client

    @classmethod
    def binary_sensor_update(cls, sensor):
        from ha_mqtt_discoverable import Settings
        from ha_mqtt_discoverable.sensors import BinarySensor, BinarySensorInfo

        sensor_info = BinarySensorInfo(**cls._get_kwargs(sensor))
        settings = Settings(mqtt=cls._get_mqtt_settings(), entity=sensor_info)
        s = BinarySensor(settings, retain=cls._is_rare(sensor))
        # Publish an MQTT message HA picks up via discovery.
        if sensor.value:
            s.on()
        else:
            s.off()

    @classmethod
    def sensor_update(cls, sensor):
        from ha_mqtt_discoverable import Settings
        from ha_mqtt_discoverable.sensors import Sensor, SensorInfo

        sensor_info = SensorInfo(**cls._get_kwargs(sensor))
        settings = Settings(mqtt=cls._get_mqtt_settings(), entity=sensor_info)
        s = Sensor(settings, retain=cls._is_rare(sensor))
        s.set_state(sensor.value)

    @staticmethod
    def _is_rare(sensor):
        """Home Assistant subscribes only after the first reading of an entity is sent. The broker
        keeps a reading that does not soon come again."""
        return sensor._once or sensor._slow

    @classmethod
    def _get_kwargs(cls, sensor):
        unique_id = f"mqtt_{_norm(sensor.device_name)}_{_norm(sensor.unique_id)}"

        kwargs = dict(name=sensor.attrs.get("friendly_name", sensor.unique_id),
                      unique_id=unique_id,
                      object_id=unique_id,
                      enabled_by_default=True,
                      force_update=True,
                      icon=sensor.attrs.get("icon"),
                      unit_of_measurement=sensor.attrs.get("unit_of_measurement"),
                      device_class=sensor.attrs.get("device_class"),
                      qos=1)
        if cls.device_info:
            kwargs["device"] = cls.device_info
        return kwargs
