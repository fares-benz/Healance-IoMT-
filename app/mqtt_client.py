import paho.mqtt.client as mqtt
from app.supabase_client import supabase_client
import json
PORT = 1883
TOPIC = "test/mqtt"


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Connected to MQTT broker")
        client.subscribe(TOPIC)
        print(f"📡 Subscribed to topic: {TOPIC}")
    else:
        print("❌ Connection failed with code:", rc)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())

        value = data.get("value")

        print("📡 MQTT RECEIVED:", value)

        res = supabase_client.table("sensor_data").insert({
            "topic": msg.topic,
            "value": value
        }).execute()

        print("💾 Saved to Supabase ✔")

    except Exception as e:
        print("❌ Error:", e)

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.enable_logger()

BROKER = "broker.hivemq.com"
PORT = 1883

client.connect(BROKER, PORT, 60)
print("🚀 MQTT client running...")

client.loop_forever()