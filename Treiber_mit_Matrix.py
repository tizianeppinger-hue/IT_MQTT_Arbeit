import network
import time
from machine import Pin
from umqtt.simple import MQTTClient
import tm1640  # Treiber als tm1640.py auf den ESP kopieren

SSID = "D1Uplink"
PASSWORT = "gx7Ab311c!#"
BROKER = "192.168.88.101"
TOPIC = b"schule/klima"

# Kommt so lange keine Nachricht, gilt der Abruf als fehlgeschlagen.
# Muss größer sein als das Sendeintervall des Sensor-ESP.
TIMEOUT_S = 30

# ---------------- Matrixdisplay ----------------
# Pins ggf. anpassen:
#   ESP32 D1 mini + Matrix-Shield:  CLK = GPIO18 (D5), DIN = GPIO23 (D7)
#   ESP8266 D1 mini:                CLK = GPIO14 (D5), DIN = GPIO13 (D7)
display = tm1640.TM1640(clk=Pin(18), dio=Pin(23), brightness=3)

# Falls das Symbol falsch herum erscheint, hier umstellen:
SPIEGELN = False   # seitenverkehrt
UMDREHEN = False   # auf dem Kopf
DREHEN_90 = False  # um 90° gedreht

HAKEN = [
    0b00000000,
    0b00000001,
    0b00000011,
    0b10000110,
    0b11001100,
    0b01111000,
    0b00110000,
    0b00000000,
]

KREUZ = [
    0b10000001,
    0b11000011,
    0b01100110,
    0b00111100,
    0b00111100,
    0b01100110,
    0b11000011,
    0b10000001,
]

LEER = [0] * 8


def _bits_umkehren(b):
    r = 0
    for i in range(8):
        r = (r << 1) | ((b >> i) & 1)
    return r


def _transponieren(zeilen):
    return [sum(((zeilen[r] >> (7 - c)) & 1) << (7 - r) for r in range(8))
            for c in range(8)]


def zeige(symbol):
    zeilen = list(symbol)
    if DREHEN_90:
        zeilen = _transponieren(zeilen)
    if SPIEGELN:
        zeilen = [_bits_umkehren(z) for z in zeilen]
    if UMDREHEN:
        zeilen = zeilen[::-1]
    display.write(zeilen)


status = None  # aktuell angezeigtes Symbol


def setze_status(symbol):
    # Nur neu schreiben, wenn sich etwas ändert
    global status
    if symbol is not status:
        zeige(symbol)
        status = symbol


# ---------------- MQTT ----------------
text = ""
neue_daten = False


# Neue MQTT-Nachricht
def empfangen(topic, msg):
    global text, neue_daten
    text = msg.decode()
    neue_daten = True
    print("Temperatur:", text)


wlan = network.WLAN(network.STA_IF)
wlan.active(True)


def verbinden():
    """Verbindet WLAN und MQTT; zeigt X, solange es nicht klappt."""
    while True:
        try:
            if not wlan.isconnected():
                wlan.connect(SSID, PASSWORT)
                start = time.ticks_ms()
                while not wlan.isconnected():
                    if time.ticks_diff(time.ticks_ms(), start) > 15000:
                        raise OSError("WLAN-Timeout")
                    time.sleep(1)
                print("WLAN verbunden!")

            c = MQTTClient(b"esp-display", BROKER)
            c.set_callback(empfangen)
            c.connect()
            c.subscribe(TOPIC)
            print("MQTT verbunden!")
            return c
        except Exception as e:
            print("Verbindung fehlgeschlagen:", e)
            setze_status(KREUZ)
            time.sleep(5)


setze_status(LEER)
client = verbinden()
letzter_empfang = time.ticks_ms()

# Haken bei empfangenen Daten, X bei Fehler oder Timeout
while True:
    try:
        client.check_msg()

        if neue_daten:
            neue_daten = False
            letzter_empfang = time.ticks_ms()
            setze_status(HAKEN)
        elif time.ticks_diff(time.ticks_ms(), letzter_empfang) > TIMEOUT_S * 1000:
            setze_status(KREUZ)

    except Exception as e:
        print("Fehler:", e)
        setze_status(KREUZ)
        try:
            client.disconnect()
        except Exception:
            pass
        time.sleep(2)
        client = verbinden()
        letzter_empfang = time.ticks_ms()

    time.sleep_ms(100)
