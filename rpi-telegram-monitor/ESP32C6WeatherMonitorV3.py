import os
import json
import time
import requests
import paho.mqtt.client as mqtt
from threading import Thread
from dotenv import load_dotenv

# Завантажуємо змінні з файлу .env
load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "home/weather/metrics")
TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")

# --- ГЛОБАЛЬНІ ЗМІННІ АНАЛІЗУ ---
last_boot_id = None

# Списки для збереження годинних метрик
hourly_temp = []
hourly_press = []
hourly_hum = []
hourly_bat_p = []  # Зберігаємо відсотки батареї
hourly_lost_packets = 0

def send_telegram_message(text):
    """Надсилання сповіщень у Telegram"""
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Помилка Telegram API: {e}")

def stats_reporter():
    """Фоновий потік для генерації погодинних звітів"""
    global hourly_temp, hourly_press, hourly_hum, hourly_bat_p, hourly_lost_packets
    
    HOUR_IN_SECONDS = 3600  # Для тестування можна змінити на 60
    
    while True:
        time.sleep(HOUR_IN_SECONDS)
        
        # Якщо за годину не прийшло жодного пакета
        if not hourly_temp:
            report = "📉 *Погодинний звіт:* За останню годину не було отримано жодного пакета від метеостанції!"
            send_telegram_message(report)
            print(report)
            continue
            
        # Рахуємо середні значення
        avg_temp = sum(hourly_temp) / len(hourly_temp)
        avg_press = sum(hourly_press) / len(hourly_press)
        avg_hum = sum(hourly_hum) / len(hourly_hum)
        avg_bat_p = sum(hourly_bat_p) / len(hourly_bat_p)
        
        # Базовий текст звіту
        report = (
            f"📊 *Звіт метеостанції за годину:*\n"
            f"🌡 Temp (AHT): {avg_temp:.2f} °C\n"
            f"💧 Вологість: {avg_hum:.1f} %\n"
            f"🧭 Тиск (BMP): {avg_press:.1f} мм рт.ст.\n"
            f"🔋 Батарея: {avg_bat_p:.0f} %"
        )
        
        # Динамічно додаємо рядок про втрати ТІЛЬКИ якщо вони є
        if hourly_lost_packets > 0:
            report += f"\n❌ Загублено пакетів за годину: {hourly_lost_packets} шт."
        
        send_telegram_message(report)
        print(report)
        
        # Очищаємо контейнери на наступну годину
        hourly_temp.clear()
        hourly_press.clear()
        hourly_hum.clear()
        hourly_bat_p.clear()
        hourly_lost_packets = 0

def on_connect(client, userdata, flags, rc, properties=None):
    print(f"Підключено до Mosquitto з кодом: {rc}")
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    global last_boot_id, hourly_lost_packets
    
    try:
        payload = msg.payload.decode("utf-8")
        data = json.loads(payload)
        
        current_boot = data.get("boot")
        if current_boot is None:
            return
            
        # Аналіз втрати пакетів
        if last_boot_id is not None:
            expected_boot = last_boot_id + 1
            if current_boot > expected_boot:
                diff = current_boot - expected_boot
                hourly_lost_packets += diff
                print(f"[УВАГА] Виявлено втрату {diff} пакет(ів)!")

        last_boot_id = current_boot
        
        # Накопичуємо дані за годину (використовуємо bat_p)
        if "temp_aht" in data: hourly_temp.append(data["temp_aht"])
        if "pressure" in data: hourly_press.append(data["pressure"])
        if "humidity" in data: hourly_hum.append(data["humidity"])
        if "bat_p" in data: hourly_bat_p.append(data["bat_p"])
        
        print(f"[ОК] Отримано пакет boot={current_boot}")
              
    except Exception as e:
        print(f"Помилка парсингу: {e}")

def main():
    if not TG_TOKEN or not TG_CHAT_ID:
        print("ПОМИЛКА: Перевірте наявність TG_TOKEN та TG_CHAT_ID у файлі .env!")
        return
    
    # Запуск фонового потоку погодинних звітів
    Thread(target=stats_reporter, daemon=True).start()

    # Ініціалізація MQTT
    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    print("Підключення до MQTT брокера...")
    client.connect(MQTT_BROKER, 1883, 60)
    
    send_telegram_message("🚀 Метео-аналізатор v2.1 запущено (звіти активовані)!")

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nМоніторинг зупинено.")

if __name__ == "__main__":
    main()
