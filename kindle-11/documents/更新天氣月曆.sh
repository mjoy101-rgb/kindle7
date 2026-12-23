#!/bin/sh
# Name: 更新天氣月曆
# DontUseFBInk
# Kindle 11 (5.19.2, SpringBreak + KPM) 天氣月曆 scriptlet。
# 用法：用 USB 把這個檔案放進 Kindle 的 documents/ 資料夾，
# 它會出現在書庫裡像一本書，點一下就跑：開 WiFi -> 下載今天的月曆圖
# -> 用 eips 畫到螢幕上 -> 關 WiFi。每天早上點一次就好。
#
# 先改下面這一行 IMAGE_BASE，改成你自己的 GitHub Pages 網址
# （把 render.py 推上 GitHub、開 Pages 之後才有）：
#   https://mjoy101-rgb.github.io/kindle7
# 檔案名稱是 kindle-11-calendar-YYYY-MM.png，例如
# kindle-11-calendar-2026-12.png；抓不到當月檔就改抓 kindle-calendar.png。
IMAGE_BASE="https://mjoy101-rgb.github.io/kindle7"
YM="$(date '+%Y-%m')"
PNG="/tmp/weather-calendar.png"
LOG="/mnt/us/weather-calendar.log"
echo "$(date '+%Y-%m-%d %H:%M') update start" >> "$LOG"
# 1. WiFi on
lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null
sleep 8
# 2. Download this month's calendar; fall back to the plain alias.
# Kindle 的 BusyBox wget 不支援 HTTPS，curl 在較新的韌體可以，先試 curl 再試 wget。
curl -s -L --max-time 30 -o "$PNG" "$IMAGE_BASE/kindle-11-calendar-$YM.png" 2>>"$LOG" || \
  wget -q -T 30 -O "$PNG" "$IMAGE_BASE/kindle-11-calendar-$YM.png" 2>>"$LOG"
if [ ! -s "$PNG" ]; then
  curl -s -L --max-time 30 -o "$PNG" "$IMAGE_BASE/kindle-calendar.png" 2>>"$LOG" || \
    wget -q -T 30 -O "$PNG" "$IMAGE_BASE/kindle-calendar.png" 2>>"$LOG"
fi
if [ ! -s "$PNG" ]; then
  echo "$(date '+%Y-%m-%d %H:%M') download failed, keeping yesterday image" >> "$LOG"
else
  # 3. 擋住系統 screensaver 蓋掉畫面，畫圖
  lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null
  eips -c
  eips -f -g "$PNG"
  echo "$(date '+%Y-%m-%d %H:%M') drew $PNG ($YM)" >> "$LOG"
fi
# 4. WiFi off. 不自動睡覺、不設喚醒鬧鐘：喚醒後沒東西會自動重跑這個檔案，
# 所以每天早上手動點一次書庫裡的「更新天氣月曆」就好，點完就可以放著。
lipc-set-prop com.lab126.cmd wirelessEnable 0 2>/dev/null
lipc-set-prop com.lab126.powerd preventScreenSaver 0 2>/dev/null
