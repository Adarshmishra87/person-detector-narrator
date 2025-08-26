import cv2
import torch
from gtts import gTTS
import os
import sounddevice as sd
import numpy as np
import threading
import time
import requests
import subprocess
import uuid

from ultralytics import YOLO

model = torch.hub.load('ultralytics/yolov5', 'yolov5m')

last_alert_time = 0
ALERT_COOLDOWN = 10  # seconds between alerts

def narrate_scene(objects):
    if objects:
        description = f"आपके सामने {', '.join(objects)} हैं।"
    else:
        description = "कोई वस्तु नहीं दिख रही है।"

    filename = f"scene_{uuid.uuid4().hex}.mp3"
    tts = gTTS(text=description, lang='hi')
    tts.save(filename)

    subprocess.Popen(['start', '', filename], shell=True)
    threading.Timer(10, lambda: os.remove(filename)).start()

def send_alert():
    try:
        response = requests.get('https://ipinfo.io/json')
        data = response.json()
        location = data.get('loc', 'unknown')
    except Exception as e:
        location = "unknown"
        print(f"Failed to get location: {e}")

    alert_text = f"आपका वर्तमान स्थान: {location}। कृपया ध्यान रखें।"
    print(f"📡 Emergency alert sent! Location: {location}")

    filename = f"alert_{uuid.uuid4().hex}.mp3"
    tts = gTTS(text=alert_text, lang='hi')
    tts.save(filename)
    subprocess.Popen(['start', '', filename], shell=True)
    threading.Timer(10, lambda: os.remove(filename)).start()

def detect_loud_noise(threshold=30):
    def callback(indata, frames, time, status):
        global last_alert_time
        volume_norm = np.linalg.norm(indata) * 10
        if volume_norm > threshold:
            print("⚠️ तेज आवाज का पता चला!")
            now = time.time()
            if now - last_alert_time > ALERT_COOLDOWN:
                last_alert_time = now
                send_alert()

    with sd.InputStream(callback=callback):
        while True:
            sd.sleep(1000)
            
if __name__ == "__main__":
    # Clean up old audio files
    for f in os.listdir():
        if f.startswith("scene_") and f.endswith(".mp3"):
            try:
                os.remove(f)
            except:
                pass
        if f.startswith("alert_") and f.endswith(".mp3"):
            try:
                os.remove(f)
            except:
                pass

    video_thread = threading.Thread(target=start_video_analysis, daemon=True)
    audio_thread = threading.Thread(target=detect_loud_noise, daemon=True)

    video_thread.start()
    audio_thread.start()

    video_thread.join()
    audio_thread.join()

