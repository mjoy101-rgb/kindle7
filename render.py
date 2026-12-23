#!/usr/bin/env python3
"""Render a 1236x1648 static monthly calendar + Taipei weather PNG for Kindle 11.
Runs on a computer / GitHub Actions. Fetches weather from Open-Meteo (free, no key).
Layout: title on top, calendar grid in the middle, weather block BELOW the grid
(in the blank space above the footer line), black on white, large type for e-ink.
Usage: python3 render.py [YYYY-MM] [output.png] [WxH]
"""
import calendar, json, sys, urllib.request
from datetime import date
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
    return ImageFont.truetype(p, sz)

def main():
    global W, H
    today = date.today()
    ym = sys.argv[1] if len(sys.argv) > 1 else today.strftime("%Y-%m")
    out = sys.argv[2] if len(sys.argv) > 2 else "kindle-calendar.png"
    year, month = map(int, ym.split("-"))
    size = sys.argv[3] if len(sys.argv) > 3 else None
    if size:
        W, H = map(int, size.lower().split("x"))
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
        wd = WEEKDAY_CN[today.weekday()]
        weather_line = (f"今天 {today.month}/{today.day} 星期{wd} · {cond} {temp:.0f}°C  "
                        f"{lo:.0f}~{hi:.0f}°C  降雨 {rain}%")
        weather_line2 = f"明天 {tmr_lo:.0f}~{tmr_hi:.0f}°C  {tmr_cond}"
    except Exception as e:
        print("weather fetch failed:", e)
        weather_line = "天氣資料暫時無法取得"; weather_line2 = ""
    marks = {1: "元旦"} if (year, month) == (2027, 1) else {}
    if (year, month) == (2027, 1):
        marks.update({14: "賴以晨生日", 15: "香港", 16: "回台北"})
    if (year, month) == (2026, 12):
        marks.update({22: "冬至", 25: "行憲紀念日"})
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month)
    # Grid geometry: header at top, grid below it. Cell height adapts so the
    # grid always leaves >= ~200px between its bottom edge and the footer for
    # the weather block (6-week months on the smaller Kindle 7 need shorter cells).
    x0, y0 = 40, 285; cw = (W-80)//7
    ch = min(168, max(120, (H - 92 - 200 - y0) // len(weeks)))
    grid_end = y0 + len(weeks)*ch
    footer_y = H - 80
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W-1, H-1], outline=0, width=6)
    title = f"{calendar.month_name[month]} {year}"
    d.text((60, 40), title, font=font(96, True), fill=0)
    d.line([40, 185, W-40, 185], fill=0, width=4)
    for di, lab in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
        hf = font(46, True)
        tw = d.textlength(lab, font=hf)
        d.text((x0 + di*cw + (cw - tw)/2, 205), lab, font=hf, fill=0)
    d.line([40, 265, W-40, 265], fill=0, width=4)
    def mark_font(text):
        # Long labels (e.g. 5-char 賴以晨生日 / 行憲紀念日) must fit inside the cell;
        # shrink only those, keep short labels at 30.
        avail = cw - 8 - 18 - 6
        return font(min(30, max(18, avail // max(1, len(text)))))
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            x = x0 + di*cw; y = y0 + wi*ch
            if day == today.day and month == today.month and year == today.year:
                d.rectangle([x, y, x+cw-8, y+ch-8], fill=0)
                d.text((x+18, y+12), str(day), font=font(60, True), fill=255)
                if day in marks:
                    d.text((x+18, y+82), marks[day], font=mark_font(marks[day]), fill=255)
            else:
                d.rectangle([x, y, x+cw-8, y+ch-8], outline=0, width=2)
                if day:
                    d.text((x+18, y+12), str(day), font=font(60, True), fill=0)
                    if day in marks:
                        d.text((x+18, y+82), marks[day], font=mark_font(marks[day]), fill=0)
    # Weather block: in the blank space BELOW the grid, ABOVE the footer line.
    # Tier by how much room the month leaves; text auto-shrinks to fit the width.
    avail = footer_y - 12 - grid_end
    def fit_font(text, size, bold=True):
        f = font(size, bold)
        while size > 34 and d.textlength(text, font=f) > W - 120:
            size -= 2
            f = font(size, bold)
        return f
    if avail >= 320:        # roomy: divider + large lines (5-week months, Kindle 11)
        top = grid_end + (avail - 200) // 2
        d.line([60, top, W-60, top], fill=0, width=3)
        d.text((60, top+20), weather_line, font=fit_font(weather_line, 56, True), fill=0)
        if weather_line2:
            d.text((60, top+104), weather_line2, font=fit_font(weather_line2, 48), fill=0)
    elif avail >= 180:      # medium: divider + slightly smaller lines
        top = grid_end + (avail - 175) // 2
        d.line([60, top, W-60, top], fill=0, width=3)
        d.text((60, top+18), weather_line, font=fit_font(weather_line, 50, True), fill=0)
        if weather_line2:
            d.text((60, top+92), weather_line2, font=fit_font(weather_line2, 44), fill=0)
    else:                   # compact: no divider, tight lines
        off = max(8, (avail - 125) // 2)
        d.text((60, grid_end+off), weather_line, font=fit_font(weather_line, 46, True), fill=0)
        if weather_line2:
            d.text((60, grid_end+off+64), weather_line2, font=fit_font(weather_line2, 40), fill=0)
    dev = "Kindle 11" if (W, H) == (1236, 1648) else f"Kindle 7" if (W, H) == (1072, 1448) else "Kindle"
    d.text((60, footer_y), f"{dev}  {W} x {H}  |  Monday start  |  Taipei weather",
           font=font(32), fill=0)
    if size:
        tw, th = map(int, size.lower().split("x"))
        img = img.resize((tw, th), Image.LANCZOS)
    img.save(out)
    print("wrote", out, img.size, weather_line, "|", weather_line2)

if __name__ == "__main__":
    main()
