import time
import threading
import random
import argparse
import paho.mqtt.client as mqtt

UID = "test_esp8266"
TOPIC_OUT = f"home/app/out/{UID}"
TOPIC_IN  = f"home/app/in/{UID}"

# Stored configuration simulating ESP8266 settings
config = {
    "ssid": "MyWiFi",
    "dhcp": "1",
    "ip": "192.168.1.100",
    "gw": "192.168.1.1",
    "mqtt_en": "1",
    # Broker will be overwritten by arguments
    "broker": ""
}

def build_config_schema():
    # Build ESUI v3 form packet (Mode F)
    parts = [
        "#ESUI:3:F:1",
        "Device Configuration",
        
        "#GRP:Network",
        f"ssid|T|req|max=32|hint=WiFi network name::{config['ssid']}",
        "pass|P|max=64|hint=Leave blank to keep current::",
        "channel|S|opt=1,2,3,4,5,6,7,8,9,10,11,12,13::6",
        f"dhcp|B|hint=Automatic IP::{config['dhcp']}",
        f"ip|T|dep=dhcp:eq:0|hint=Static IP::{config['ip']}",
        f"gw|T|dep=dhcp:eq:0|hint=Gateway::{config['gw']}",
        "#ENDGRP",
        
        "#GRP:MQTT",
        f"mqtt_en|B|hint=Enable MQTT::{config['mqtt_en']}",
        f"broker|T|dep=mqtt_en:eq:1::{config['broker']}",
        "#ENDGRP",
        
        "save|U::Save & Apply",
        "#END"
    ]
    return "$".join(parts) + "$"

def build_sensor_schema():
    # Build ESUI v3 view packet (Mode V)
    parts = [
        "#ESUI:3:V:2",
        "Live Dashboard",
        "#GRP:Environment",
        "temp|L|ro|unit=C::24.0",
        "hum|W|ro|min=0|max=100|unit=%::50",
        "#ENDGRP",
        "#GRP:System",
        "rssi|L|ro|unit=dBm::-65",
        "uptime|L|ro::0m",
        "#ENDGRP",
        "#END"
    ]
    return "$".join(parts) + "$"

def on_connect(client, userdata, flags, rc, *args):
    if rc == 0 or rc == mqtt.MQTT_ERR_SUCCESS:
        print(f"Connected to {userdata['broker']}, subscribing to {TOPIC_IN}")
        client.subscribe(TOPIC_IN)
        
        # Publish schemas retained on connect
        print("Publishing config schema...")
        client.publish(TOPIC_OUT, build_config_schema(), retain=True)
        time.sleep(0.5)
        print("Publishing sensor schema...")
        client.publish(TOPIC_OUT, build_sensor_schema(), retain=True)
    else:
        print(f"Failed to connect, rc={rc}")

def on_message(client, userdata, msg):
    payload = msg.payload.decode('utf-8')
    print(f"\n[RCV] {msg.topic}: {payload}")
    
    # Parse incoming submits from browser
    if payload.startswith("#SUBMIT:1$"):
        segments = payload.split('$')
        for seg in segments:
            if '=' in seg and not seg.startswith('#'):
                k, v = seg.split('=', 1)
                config[k] = v
        
        # Send #OK response (ESUI rules)
        resp = "#OK:Settings saved! Rebooting device simulator...$"
        client.publish(TOPIC_OUT, resp)
        print(f"[SND] {TOPIC_OUT}: {resp}")
        print("Internal config updated ->", config)
        
        # Simulate device reloading options
        time.sleep(1)
        client.publish(TOPIC_OUT, build_config_schema(), retain=True)

def sensor_loop(client):
    start_time = time.time()
    while True:
        time.sleep(7)
        
        # Only publish and print if connected
        if not client.is_connected():
            continue
            
        # Randomise mock sensor values
        t = round(20 + random.random() * 10, 1)
        h = int(40 + random.random() * 40)
        rssi = int(-80 + random.random() * 30)
        
        elapsed = int(time.time() - start_time)
        mins = elapsed // 60
        secs = elapsed % 60
        up_str = f"{mins}m {secs}s"
        
        # ESUI Update packet for Page 2
        update_pkt = f"#UPDATE:2$temp={t}$hum={h}$rssi={rssi}$uptime={up_str}$#END$"
        print(f"[SND] {TOPIC_OUT}: {update_pkt}")
        client.publish(TOPIC_OUT, update_pkt)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Virtual ESP8266 ESUI Simulator")
    parser.add_argument("--broker", type=str, default="150.230.238.138", help="MQTT broker address")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--user", type=str, default="admin", help="admin")
    parser.add_argument("--password", type=str, default="admin", help="admin")
    args = parser.parse_args()
    
    config['broker'] = args.broker

    print(f"Starting Virtual ESP8266 Device '{UID}'")
    
    # Attempt to use CallbackAPIVersion for paho-mqtt 2.0+, gracefully fallback to 1.x
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=UID + "_sim")
    except AttributeError:
        client = mqtt.Client(client_id=UID + "_sim")
    
    if args.user:
        client.username_pw_set(args.user, args.password)
        
    client.user_data_set({'broker': args.broker})    
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(args.broker, args.port, 60)
    except Exception as e:
        print(f"Connection failed: {e}")
        exit(1)
    
    # Start simulating sensor data loop in background
    t = threading.Thread(target=sensor_loop, args=(client,), daemon=True)
    t.start()
    
    # Start MQTT network loop (handles reconnects automatically)
    client.loop_forever()
