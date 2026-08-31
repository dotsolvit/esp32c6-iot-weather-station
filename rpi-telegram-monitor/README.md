\# Raspberry Pi Telegram Monitor



This Python script is designed to run on a Raspberry Pi (or any other Linux server). It connects to the local Mosquitto MQTT broker, analyzes packets from the weather station for losses against the boot counter, and sends average weather data to Telegram once an hour.



Цей Python-скрипт призначений для запуску на Raspberry Pi (або будь-якому іншому Linux-сервері). Він підключається до локального MQTT-брокера Mosquitto, аналізує пакети від метеостанції на наявність втрат за лічильником boot та раз на годину надсилає середні метеодані у Telegram.





\---





\## Installation / Встановлення:



1. Create .env with bot tokens / Створити .env з токенами бота:



MQTT\_BROKER=localhost

MQTT\_TOPIC=home/weather/metrics

TG\_TOKEN=YOUR\_TOKEN

TG\_CHAT\_ID=YOUR\_CHAT\_ID



2\. Install the libraries / Встановіть бібліотеки: 



pip install paho-mqtt requests python-dotenv.

