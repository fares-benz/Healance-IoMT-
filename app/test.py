import json
import paho.mqtt.publish as publish

payload = json.dumps({"value": 36.5})

publish.single(
    "test/mqtt",
    payload,
    hostname="broker.hivemq.com"
)

print("sent")