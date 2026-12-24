#!/usr/bin/env python3
"""Render a monthly calendar + Taipei weather PNG for Kindle 11 / Kindle 7.
Runs on a computer / GitHub Actions. Fetches weather from Open-Meteo (free, no key).
Layout: BIG today date + weekday + Taipei weather on TOP, smaller calendar grid
below, black on white, large type for e-ink.
Usage: python3 render.py [YYYY-MM] [output.png] [WxH]
"""
import calendar, json, sys, urllib.request
from datetime import date, datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont

W, H = 1236, 1648
LAT, LON = 25.03, 121.56  # Taipei
CITY = "Taipei"

WMO = {0:"晴",1:"多雲",2:"多雲",3:"陰",45:"霧",48:"霧",51:"毛毛雨",53:"毛毛雨",55:"毛毛雨",
       61:"雨",63:"雨",65:"大雨",71:"雪",73:"雪",75:"大雪",80:"陣雨",81:"陣雨",82:"大雨",95:"雷雨"}

WEEKDAY_CN = ["一","二","三","四","五","六","日"]

def fetch_weather():
    """Open-Meteo first (free, no key); wttr.in as fallback if rate-limited."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f"
           "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Asia%%2FTaipei&forecast_days=3" % (LAT, LON))
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            data = json.load(r)
        if data.get("error"):
            raise ValueError(data.get("reason", "Open-Meteo error"))
        return {"source": "open-meteo", "data": data}
    except Exception as e:
        print("open-meteo failed, trying wttr.in:", e)
        with urllib.request.urlopen("https://wttr.in/Taipei?format=j1", timeout=20) as r:
            return {"source": "wttr", "data": json.load(r)}

def font(sz, bold=False):
    p = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold
         else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    return ImageFont.truetype(p, max(10, int(round(sz))))

def main():
    global W, H
    # "Today" in Taipei time. The GitHub runner is UTC; at 07:00 Taipei it is
    # still the previous day in UTC, so date.today() would highlight yesterday.
    # Taipei has no DST, UTC+8 is always right.
    today = (datetime.now(timezone.utc) + timedelta(hours=8)).date()
    ym = sys.argv[1] if len(sys.argv) > 1 else today.strftime("%Y-%m")
    out = sys.argv[2] if len(sys.argv) > 2 else "kindle-calendar.png"
    year, month = map(int, ym.split("-"))
    size = sys.argv[3] if len(sys.argv) > 3 else None
    if size:
        W, H = map(int, size.lower().split("x"))
    s = W / 1072.0  # scale factor: Kindle 7 (1072x1448) is the base size
    try:
        w = fetch_weather()
        if w["source"] == "open-meteo":
            d = w["data"]; cur = d["current"]; daily = d["daily"]
            temp = cur["temperature_2m"]; cond = WMO.get(cur["weather_code"], "")
            hi, lo = daily["temperature_2m_max"][0], daily["temperature_2m_min"][0]
            rain = daily["precipitation_probability_max"][0]
            tmr_hi, tmr_lo = daily["temperature_2m_max"][1], daily["temperature_2m_min"][1]
            tmr_cond = WMO.get(daily["weather_code"][1], "")
        else:
            d = w["data"]; c = d["current_condition"][0]; days = d["weather"]
            temp = float(c["temp_C"]); cond = c["weatherDesc"][0]["value"]
            cond = {"Sunny": "晴", "Clear": "晴", "Partly cloudy": "多雲",
                    "Cloudy": "陰", "Overcast": "陰", "Patchy rain nearby": "局部陣雨",
                    "Light rain": "小雨", "Moderate rain": "雨"}.get(cond, cond)
            hi, lo = float(days[0]["maxtempC"]), float(days[0]["mintempC"])
            rain = int(days[0]["hourly"][4]["chanceofrain"])
            tmr_hi, tmr_lo = float(days[1]["maxtempC"]), float(days[1]["mintempC"])
            tmr_cond = {"Sunny": "晴", "Clear": "晴", "Partly cloudy": "多雲",
                        "Cloudy": "陰", "Overcast": "陰", "Patchy rain nearby": "局部陣雨",
                        "Light rain": "小雨", "Moderate rain": "雨"}.get(
                            days[1]["hourly"][4]["weatherDesc"][0]["value"], "")
        w_main = f"台北 {cond} {temp:.0f}°C"
        w_temp = f"最高 {hi:.0f}°C · 最低 {lo:.0f}°C"
        w_rain = f"降雨 {rain}% · 明天 {tmr_cond} {tmr_lo:.0f}~{tmr_hi:.0f}°C"
    except Exception as e:
        print("weather fetch failed:", e)
        w_main = "天氣資料暫時無法取得"; w_temp = ""; w_rain = ""
    marks = {1: "元旦"} if (year, month) == (2027, 1) else {}
    if (year, month) == (2027, 1):
        marks.update({14: "賴以晨生日", 15: "香港", 16: "回台北"})
    if (year, month) == (2026, 12):
        marks.update({22: "冬至", 25: "行憲紀念日"})
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month)
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W-1, H-1], outline=0, width=6)
    mx = 60 * s
    # ---- Top: big today date + weekday (spread out to fill the height) ----
    wd = WEEKDAY_CN[today.weekday()]
    date_text = f"{today.month}月{today.day}日"
    f_date = font(132 * s, True)
    d.text((mx, 40 * s), date_text, font=f_date, fill=0)
    dw = d.textlength(date_text, font=f_date)
    d.text((mx + dw + 24 * s, 66 * s), f"星期{wd}", font=font(70 * s, True), fill=0)
    # ---- Top: Taipei weather + temperature (two lines, bigger type) ----
    d.text((mx, 210 * s), w_main, font=font(88 * s, True), fill=0)
    if w_temp:
        d.text((mx, 320 * s), w_temp, font=font(52 * s, True), fill=0)
    if w_rain:
        d.text((mx, 382 * s), w_rain, font=font(52 * s, True), fill=0)
    d.line([40 * s, 466 * s, W - 40 * s, 466 * s], fill=0, width=4)
    # ---- Month title + weekday header ----
    title = f"{calendar.month_name[month]} {year}"
    d.text((mx, 484 * s), title, font=font(66 * s, True), fill=0)
    x0, y0 = 40 * s, 648 * s
    cw = (W - 80 * s) // 7
    for di, lab in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
        hf = font(40 * s, True)
        tw = d.textlength(lab, font=hf)
        d.text((x0 + di * cw + (cw - tw) / 2, 566 * s), lab, font=hf, fill=0)
    d.line([40 * s, 628 * s, W - 40 * s, 628 * s], fill=0, width=3)
    # ---- Smaller grid ----
    ch = min(140 * s, max(108 * s, (H - 110 * s - y0) // len(weeks)))
    def mark_font(text):
        # Long labels (e.g. 5-char 賴以晨生日 / 行憲紀念日) must fit inside the cell;
        # shrink only those, keep short labels at 26.
        avail = cw - 8 - 16 * s - 6
        return font(min(26 * s, max(17 * s, avail // max(1, len(text)))))
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            x = x0 + di * cw; y = y0 + wi * ch
            if day == today.day and month == today.month and year == today.year:
                d.rectangle([x, y, x + cw - 8, y + ch - 8], fill=0)
                d.text((x + 16 * s, y + 10 * s), str(day), font=font(54 * s, True), fill=255)
                if day in marks:
                    d.text((x + 16 * s, y + 76 * s), marks[day], font=mark_font(marks[day]), fill=255)
            else:
                d.rectangle([x, y, x + cw - 8, y + ch - 8], outline=0, width=2)
                if day:
                    d.text((x + 16 * s, y + 10 * s), str(day), font=font(54 * s, True), fill=0)
                    if day in marks:
                        d.text((x + 16 * s, y + 76 * s), marks[day], font=mark_font(marks[day]), fill=0)
    dev = "Kindle 11" if (W, H) == (1236, 1648) else f"Kindle 7" if (W, H) == (1072, 1448) else "Kindle"
    d.text((mx, H - 80 * s), f"{dev}  {W} x {H}  |  Monday start  |  Taipei weather",
           font=font(30 * s), fill=0)
    if size:
        tw, th = map(int, size.lower().split("x"))
        img = img.resize((tw, th), Image.LANCZOS)
    img.save(out)
    print("wrote", out, img.size, f"today={today} {w_main} | {w_temp} | {w_rain}")

if __name__ == "__main__":
    main()
