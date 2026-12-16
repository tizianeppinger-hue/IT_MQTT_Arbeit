import network
import time
import dht
from machine import Pin
from umqtt.simple import MQTTClient

SSID = "D1Uplink"
PASSWORT = "gx7Ab311c!#"
BROKER = "192.168.88.101"  # IP des MacBooks
TOPIC = b"schule/klima"

sensor = dht.DHT22(machine.Pin(2))

# Mit WLAN verbinden
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORT)
while not wlan.isconnected():
    time.sleep(1)
print("WLAN verbunden", wlan.ifconfig()[0])

# Mit MQTT-Broker verbinden
client = MQTTClient(b"esp-sensor", BROKER)
client.connect()
print("MQTT verbunden")

# Alle 10 Sekunden messen und senden
while True:
    try:
        sensor.measure()
    except OSError as e:
        print("Sensorfehler", e)
        time.sleep(10)
        continue

    temperatur = sensor.temperature()
    feuchte = sensor.humidity()
    text = "%.1f C %.0f %%" % (temperatur, feuchte)
    client.publish(TOPIC, text.encode(), retain=True)
    print(text)
    time.sleep(10)
