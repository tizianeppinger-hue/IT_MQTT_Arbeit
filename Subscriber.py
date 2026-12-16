import network
import time
from machine import Pin, I2C
from umqtt.simple import MQTTClient

SSID = "D1Uplink"
PASSWORT = "gx7Ab311c!#"
BROKER = "192.168.88.101"
TOPIC = b"schule/klima"



# Neue MQTT-Nachricht
def empfangen(topic, msg):
    global text
    text = msg.decode()
    print("Temperatur:", text)

# WLAN verbinden
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORT)

while not wlan.isconnected():
    time.sleep(1)

print("WLAN verbunden!")

# MQTT verbinden
client = MQTTClient(b"esp-display", BROKER)
client.set_callback(empfangen)
client.connect()
client.subscribe(TOPIC)

print("MQTT verbunden!")

# Temperatur auf Matrix anzeigen
while True:
    try:
        client.check_msg()
    except Exception as e:
        print("Fehler:", e)
        time.sleep(2)
