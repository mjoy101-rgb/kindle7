#!/bin/sh
# Kindle 11 (jailbroken) daily weather-calendar updater.
# Runs on the Kindle: WiFi on -> download today's PNG -> draw with eips -> WiFi off -> sleep until tomorrow 07:00.
# IMAGE_URL: the PNG published by render.py (GitHub Pages). Edit this one line.
IMAGE_URL="https://mjoy101-rgb.github.io/kindle7/kindle-7-calendar.png"
PNG="/tmp/weather-calendar.png"
LOG="/mnt/us/weather-calendar.log"
echo "$(date '+%Y-%m-%d %H:%M') update start" >> "$LOG"
# 1. WiFi on (Kindle framework command)
lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null
sleep 8
# 2. Download. Kindle's BusyBox wget cannot do HTTPS; curl on newer firmware can.
#    Try curl first, fall back to wget (works if the URL is plain http).
curl -s -L --max-time 30 -o "$PNG" "$IMAGE_URL" 2>>"$LOG" || \
  wget -q -T 30 -O "$PNG" "$IMAGE_URL" 2>>"$LOG"
if [ ! -s "$PNG" ]; then
  echo "$(date '+%Y-%m-%d %H:%M') download failed, keeping yesterday image" >> "$LOG"
else
  # 3. Stop the framework screensaver from overwriting the screen, draw the image
  lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null
  eips -c
  eips -f -g "$PNG"
  echo "$(date '+%Y-%m-%d %H:%M') drew $PNG" >> "$LOG"
fi
# 4. WiFi off, schedule wake-up tomorrow 07:00, suspend.
lipc-set-prop com.lab126.cmd wirelessEnable 0 2>/dev/null
NEXT=$(date -d "tomorrow 07:00" +%s 2>/dev/null || echo "")
if [ -n "$NEXT" ]; then
  echo "$NEXT" > /sys/class/rtc/rtc0/wakealarm 2>/dev/null
fi
lipc-set-prop com.lab126.powerd preventScreenSaver 0 2>/dev/null
echo mem > /sys/power/state 2>/dev/null
