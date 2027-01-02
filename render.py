#!/usr/bin/env python3
"""Render a monthly calendar PNG for Kindle 11 / Kindle 7.
Runs on a computer / GitHub Actions. Fetches weather from Open-Meteo (free, no key).
Kindle 11 (2026-12-25, Lin's choice): three-row layout — big today date on top,
this month's grid in the middle, next two months small at the bottom.
One Taipei weather line under the date (2027-01-03, Lin's request).
Kindle 7: BIG today date + weekday + Taipei weather on TOP, smaller calendar grid
below, black on white, large type for e-ink.
(2026-12-26: weather + temperature restored on K7 at Lin's request, after the
2026-12-25 simplification had removed them.)
Usage: python3 render.py [YYYY-MM] [output.png] [WxH]
"""
import calendar, json, os, sys, urllib.request
from datetime import date, datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont

W, H = 1236, 1648
LAT, LON = 25.03, 121.56  # Taipei
CITY = "Taipei"

WMO = {0:"晴",1:"多雲",2:"多雲",3:"陰",45:"霧",48:"霧",51:"毛毛雨",53:"毛毛雨",55:"毛毛雨",
       61:"雨",63:"雨",65:"大雨",71:"雪",73:"雪",75:"大雪",80:"陣雨",81:"陣雨",82:"大雨",95:"雷雨"}

WEEKDAY_CN = ["一","二","三","四","五","六","日"]

# ---- Lunar calendar (農民曆): lunar date + solar terms + lunar festivals ----
# lunardate.py is vendored next to this file (GPLv2, lunardate project) so the
# GitHub Actions render needs no extra pip install. If the import fails, the
# calendar still renders, just without lunar labels.
try:
    from lunardate import LunarDate
except Exception:
    LunarDate = None

# 24 solar terms, 2026-2030, computed astronomically (sxtwl). Lookup by (y, m, d).
JIEQI_RAW = """2026-01-05 小寒
2026-01-20 大寒
2026-02-04 立春
2026-02-18 雨水
2026-03-05 驚蟄
2026-03-20 春分
2026-04-05 清明
2026-04-20 穀雨
2026-05-05 立夏
2026-05-21 小滿
2026-06-05 芒種
2026-06-21 夏至
2026-07-07 小暑
2026-07-23 大暑
2026-08-07 立秋
2026-08-23 處暑
2026-09-07 白露
2026-09-23 秋分
2026-10-08 寒露
2026-10-23 霜降
2026-11-07 立冬
2026-11-22 小雪
2026-12-07 大雪
2026-12-22 冬至
2027-01-05 小寒
2027-01-20 大寒
2027-02-04 立春
2027-02-19 雨水
2027-03-06 驚蟄
2027-03-21 春分
2027-04-05 清明
2027-04-20 穀雨
2027-05-06 立夏
2027-05-21 小滿
2027-06-06 芒種
2027-06-21 夏至
2027-07-07 小暑
2027-07-23 大暑
2027-08-08 立秋
2027-08-23 處暑
2027-09-08 白露
2027-09-23 秋分
2027-10-08 寒露
2027-10-23 霜降
2027-11-07 立冬
2027-11-22 小雪
2027-12-07 大雪
2027-12-22 冬至
2028-01-06 小寒
2028-01-20 大寒
2028-02-04 立春
2028-02-19 雨水
2028-03-05 驚蟄
2028-03-20 春分
2028-04-04 清明
2028-04-19 穀雨
2028-05-05 立夏
2028-05-20 小滿
2028-06-05 芒種
2028-06-21 夏至
2028-07-06 小暑
2028-07-22 大暑
2028-08-07 立秋
2028-08-22 處暑
2028-09-07 白露
2028-09-22 秋分
2028-10-08 寒露
2028-10-23 霜降
2028-11-07 立冬
2028-11-22 小雪
2028-12-06 大雪
2028-12-21 冬至
2029-01-05 小寒
2029-01-20 大寒
2029-02-03 立春
2029-02-18 雨水
2029-03-05 驚蟄
2029-03-20 春分
2029-04-04 清明
2029-04-20 穀雨
2029-05-05 立夏
2029-05-21 小滿
2029-06-05 芒種
2029-06-21 夏至
2029-07-07 小暑
2029-07-22 大暑
2029-08-07 立秋
2029-08-23 處暑
2029-09-07 白露
2029-09-23 秋分
2029-10-08 寒露
2029-10-23 霜降
2029-11-07 立冬
2029-11-22 小雪
2029-12-07 大雪
2029-12-21 冬至
2030-01-05 小寒
2030-01-20 大寒
2030-02-04 立春
2030-02-18 雨水
2030-03-05 驚蟄
2030-03-20 春分
2030-04-05 清明
2030-04-20 穀雨
2030-05-05 立夏
2030-05-21 小滿
2030-06-05 芒種
2030-06-21 夏至
2030-07-07 小暑
2030-07-23 大暑
2030-08-07 立秋
2030-08-23 處暑
2030-09-07 白露
2030-09-23 秋分
2030-10-08 寒露
2030-10-23 霜降
2030-11-07 立冬
2030-11-22 小雪
2030-12-07 大雪
2030-12-22 冬至"""
JIEQI = {}
for _line in JIEQI_RAW.splitlines():
    _ds, _nm = _line.split()
    _y, _m, _d = map(int, _ds.split("-"))
    JIEQI[(_y, _m, _d)] = _nm

LUNAR_MONTHS = ["正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "冬月", "腊月"]
LUNAR_DAYS = ["初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
              "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
              "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十"]
LUNAR_FESTIVALS = {(1, 1): "春節", (1, 15): "元宵", (5, 5): "端午", (7, 7): "七夕",
                   (8, 15): "中秋", (9, 9): "重陽"}

def _lunar(y, m, d):
    if LunarDate is None:
        return None
    try:
        return LunarDate.from_solar_date(y, m, d)
    except Exception:
        return None

def plain_lunar(y, m, d):
    """Plain lunar date text: month name on day 1, otherwise the day (初一..三十)."""
    ld = _lunar(y, m, d)
    if ld is None:
        return ""
    if ld.day == 1:
        return ("閏" if ld.isLeapMonth else "") + LUNAR_MONTHS[ld.month - 1]
    return LUNAR_DAYS[ld.day - 1]

def lunar_label(y, m, d):
    """農民曆 label for a Gregorian date: festival / solar term / lunar date."""
    ld = _lunar(y, m, d)
    if ld is None:
        return ""
    if (ld.month, ld.day) in LUNAR_FESTIVALS:
        return LUNAR_FESTIVALS[(ld.month, ld.day)]
    if (y, m, d) in JIEQI:
        return JIEQI[(y, m, d)]
    nd = date(y, m, d) + timedelta(days=1)
    nld = _lunar(nd.year, nd.month, nd.day)
    if nld is not None and (nld.month, nld.day) == (1, 1):
        return "除夕"
    return plain_lunar(y, m, d)

# 宜/忌已取消（2026-12-25，Lin 的要求）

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

MARKS = {(2026, 12): {22: "冬至", 25: "行憲紀念日"},
         (2027, 1): {1: "元旦", 14: "賴以晨生日", 15: "香港", 16: "回台北"},
         (2027, 2): {5: "除夕", 6: "春節"}}

def weather_line_3row(today):
    """Single-line Taipei weather for the K11 three-row layout, e.g.
    "台北 多雲 24°C · 最高 26°C · 最低 20°C · 降雨 3%".
    Reuses fetch_weather(); the daily forecast is indexed by the rendered
    date (today), exactly like the K7 weather code, so a 23:00 pre-render
    (KINDLE_TODAY=tomorrow) shows tomorrow's high/low/rain."""
    try:
        w = fetch_weather()
        if w["source"] == "open-meteo":
            d = w["data"]; cur = d["current"]; daily = d["daily"]
            temp = cur["temperature_2m"]; cond = WMO.get(cur["weather_code"], "")
            _times = daily.get("time", [])
            _i = _times.index(today.isoformat()) if today.isoformat() in _times else 0
            hi, lo = daily["temperature_2m_max"][_i], daily["temperature_2m_min"][_i]
            rain = daily["precipitation_probability_max"][_i]
        else:
            d = w["data"]; c = d["current_condition"][0]; days = d["weather"]
            temp = float(c["temp_C"]); cond = c["weatherDesc"][0]["value"]
            cond = {"Sunny": "晴", "Clear": "晴", "Partly cloudy": "多雲",
                    "Cloudy": "陰", "Overcast": "陰", "Patchy rain nearby": "局部陣雨",
                    "Light rain": "小雨", "Moderate rain": "雨"}.get(cond, cond)
            _i = next((k for k, _dd in enumerate(days)
                       if _dd.get("date") == today.isoformat()), 0)
            hi, lo = float(days[_i]["maxtempC"]), float(days[_i]["mintempC"])
            rain = int(days[_i]["hourly"][4]["chanceofrain"])
        return f"台北 {cond} {temp:.0f}°C · 最高 {hi:.0f}°C · 最低 {lo:.0f}°C · 降雨 {rain}%"
    except Exception as e:
        print("weather fetch failed (3-row):", e)
        return "天氣資料暫時無法取得"

def render_3row(year, month, out, W, H, today):
    """Kindle 11 three-row layout (from 2026-12-25, Lin's choice).
    Row 1: today's date + one Taipei weather line under it (from 2027-01-03).
    Row 2: this month's grid. Row 3: next two months, small, side by side."""
    s = W / 1236.0
    cal = calendar.Calendar(firstweekday=6)  # Sunday start
    nxt = [(year + (month + i - 1) // 12, (month + i - 1) % 12 + 1) for i in (1, 2)]
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=0, width=6)
    mx = 40 * s
    # ---- Row 1: today's date only ----
    date_text = f"{today.month}月{today.day}日"
    f_date = font(150 * s, True)
    d.text((mx, 50 * s), date_text, font=f_date, fill=0)
    dw = d.textlength(date_text, font=f_date)
    d.text((mx + dw + 30 * s, 95 * s), f"星期{WEEKDAY_CN[today.weekday()]}",
           font=font(72 * s, True), fill=0)
    # ---- Row 1: one Taipei weather line under the date (2027-01-03) ----
    # Date ink ends ~y+1.33*150; the line sits between it and the divider.
    w_line = weather_line_3row(today)
    w_fs = 46 * s
    while w_fs > 30 * s and d.textlength(w_line, font=font(w_fs)) > W - 2 * mx:
        w_fs -= 2 * s
    d.text((mx, 244 * s), w_line, font=font(w_fs, True), fill=0)
    d.line([mx, 315 * s, W - mx, 315 * s], fill=0, width=4)
    # ---- Row 2: this month ----
    d.text((mx, 335 * s), f"{calendar.month_name[month]} {year}",
           font=font(66 * s, True), fill=0)
    x0 = mx
    cw = (W - 2 * mx) // 7
    for di, lab in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]):
        hf = font(40 * s, True)
        tw = d.textlength(lab, font=hf)
        d.text((x0 + di * cw + (cw - tw) / 2, 420 * s), lab, font=hf, fill=0)
    d.line([mx, 470 * s, W - mx, 470 * s], fill=0, width=3)
    weeks = cal.monthdayscalendar(year, month)
    y0 = 485 * s
    ch = (1080 * s - y0) // len(weeks)
    marks = MARKS.get((year, month), {})
    # Noto CJK ink spans [y + 0.33*fs, y + 1.33*fs] (measured), so positions are
    # computed from the cell bottom up to keep every line inside the cell rect.
    day_fs = max(10, int(round(min(54 * s, ch * 0.40))))
    lunar_fs = max(10, int(round(min(24 * s, ch * 0.18))))
    mark_cap = max(10, int(round(min(26 * s, ch * 0.20))))
    mark_y = ch - 10 - 1.33 * mark_cap
    lunar_y = mark_y + 0.33 * mark_cap - 3 - 1.33 * lunar_fs
    day_y = 6 * s
    def mark_font(text):
        avail = cw - 8 - 16 * s - 6
        return font(min(mark_cap, max(15 * s, avail // max(1, len(text)))))
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            x = x0 + di * cw
            y = y0 + wi * ch
            is_today = (day == today.day and month == today.month and year == today.year)
            if is_today:
                d.rectangle([x, y, x + cw - 8, y + ch - 8], fill=0)
                d.text((x + 16 * s, y + day_y), str(day), font=font(day_fs, True), fill=255)
                lab = lunar_label(year, month, day)
                if day in marks and marks[day] == lab:
                    lab = plain_lunar(year, month, day)
                if lab:
                    d.text((x + 16 * s, y + lunar_y), lab, font=font(lunar_fs), fill=255)
                if day in marks:
                    d.text((x + 16 * s, y + mark_y), marks[day], font=mark_font(marks[day]), fill=255)
            else:
                d.rectangle([x, y, x + cw - 8, y + ch - 8], outline=0, width=2)
                if day:
                    d.text((x + 16 * s, y + day_y), str(day), font=font(day_fs, True), fill=0)
                    lab = lunar_label(year, month, day)
                    if day in marks and marks[day] == lab:
                        lab = plain_lunar(year, month, day)
                    if lab:
                        d.text((x + 16 * s, y + lunar_y), lab, font=font(lunar_fs), fill=0)
                    if day in marks:
                        d.text((x + 16 * s, y + mark_y), marks[day], font=mark_font(marks[day]), fill=0)
    d.line([mx, 1100 * s, W - mx, 1100 * s], fill=0, width=4)
    # ---- Row 3: next two months, small, side by side ----
    gap = 40 * s
    mw = (W - 2 * mx - gap) // 2
    mcw = mw // 7
    y0m = 1200 * s
    chm = (H - 90 * s - y0m) // 6
    for mi, (ny, nm) in enumerate(nxt):
        x0m = mx + mi * (mw + gap)
        d.text((x0m, 1120 * s), f"{calendar.month_name[nm]} {ny}",
               font=font(38 * s, True), fill=0)
        for di, lab in enumerate(["日", "一", "二", "三", "四", "五", "六"]):
            hf = font(22 * s, True)
            tw = d.textlength(lab, font=hf)
            d.text((x0m + di * mcw + (mcw - tw) / 2, 1170 * s), lab, font=hf, fill=0)
        for wi, week in enumerate(cal.monthdayscalendar(ny, nm)):
            for di, day in enumerate(week):
                if not day:
                    continue
                x = x0m + di * mcw
                y = y0m + wi * chm
                d.text((x + 6 * s, y + 6 * s), str(day), font=font(30 * s, True), fill=0)
    d.text((mx, H - 56 * s), f"Kindle 11  {W} x {H}  |  Sunday start  |  三排月曆",
           font=font(30 * s), fill=0)
    img.save(out)
    print("wrote", out, img.size, f"today={today} (3-row) {w_line}")

def main():
    global W, H
    # "Today" in Taipei time. The GitHub runner is UTC; at 07:00 Taipei it is
    # still the previous day in UTC, so date.today() would highlight yesterday.
    # Taipei has no DST, UTC+8 is always right.
    today = (datetime.now(timezone.utc) + timedelta(hours=8)).date()
    # Pre-midnight render (Lin, 2026-12-27): the new day's calendar must be
    # live from 24:00, but GitHub's scheduled runs land ~30 min late, so a
    # 23:00 run renders tomorrow. KINDLE_TODAY=YYYY-MM-DD overrides "today".
    _override = os.environ.get("KINDLE_TODAY")
    if _override:
        today = date.fromisoformat(_override)
    ym = sys.argv[1] if len(sys.argv) > 1 else today.strftime("%Y-%m")
    out = sys.argv[2] if len(sys.argv) > 2 else "kindle-calendar.png"
    year, month = map(int, ym.split("-"))
    size = sys.argv[3] if len(sys.argv) > 3 else None
    if size:
        W, H = map(int, size.lower().split("x"))
    s = W / 1072.0  # scale factor: Kindle 7 (1072x1448) is the base size
    # Kindle 11 (1236x1648) gets a proportional scale-up so the bigger screen
    # is actually used: bigger type, tighter margins, taller grid cells.
    # Kindle 7 keeps the old layout exactly (k11 is False -> old values).
    k11 = (W, H) == (1236, 1648)
    if k11:
        # Kindle 11 uses the three-row layout (2026-12-25, Lin's choice);
        # render_3row fetches Taipei weather itself for the row-1 line.
        # Kindle 7 keeps the old weather layout below.
        render_3row(year, month, out, W, H, today)
        return
    try:
        w = fetch_weather()
        if w["source"] == "open-meteo":
            d = w["data"]; cur = d["current"]; daily = d["daily"]
            temp = cur["temperature_2m"]; cond = WMO.get(cur["weather_code"], "")
            # Index the daily forecast by the rendered date, not by position:
            # a 23:00 pre-render shows tomorrow, so [0] would be yesterday's
            # numbers. Falls back to [0] if the date is not in the forecast.
            _times = daily.get("time", [])
            _i = _times.index(today.isoformat()) if today.isoformat() in _times else 0
            _j = min(_i + 1, len(_times) - 1)
            hi, lo = daily["temperature_2m_max"][_i], daily["temperature_2m_min"][_i]
            rain = daily["precipitation_probability_max"][_i]
            tmr_hi, tmr_lo = daily["temperature_2m_max"][_j], daily["temperature_2m_min"][_j]
            tmr_cond = WMO.get(daily["weather_code"][_j], "")
        else:
            d = w["data"]; c = d["current_condition"][0]; days = d["weather"]
            temp = float(c["temp_C"]); cond = c["weatherDesc"][0]["value"]
            cond = {"Sunny": "晴", "Clear": "晴", "Partly cloudy": "多雲",
                    "Cloudy": "陰", "Overcast": "陰", "Patchy rain nearby": "局部陣雨",
                    "Light rain": "小雨", "Moderate rain": "雨"}.get(cond, cond)
            _i = next((k for k, _dd in enumerate(days)
                       if _dd.get("date") == today.isoformat()), 0)
            _j = min(_i + 1, len(days) - 1)
            hi, lo = float(days[_i]["maxtempC"]), float(days[_i]["mintempC"])
            rain = int(days[_i]["hourly"][4]["chanceofrain"])
            tmr_hi, tmr_lo = float(days[_j]["maxtempC"]), float(days[_j]["mintempC"])
            tmr_cond = {"Sunny": "晴", "Clear": "晴", "Partly cloudy": "多雲",
                        "Cloudy": "陰", "Overcast": "陰", "Patchy rain nearby": "局部陣雨",
                        "Light rain": "小雨", "Moderate rain": "雨"}.get(
                            days[_j]["hourly"][4]["weatherDesc"][0]["value"], "")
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
    cal = calendar.Calendar(firstweekday=6)  # Sunday start (2026-12-25)
    weeks = cal.monthdayscalendar(year, month)
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W-1, H-1], outline=0, width=6)
    mx = (40 if k11 else 60) * s
    # ---- Top: big today date + weekday (spread out to fill the height) ----
    wd = WEEKDAY_CN[today.weekday()]
    date_text = f"{today.month}月{today.day}日"
    f_date = font((138 if k11 else 124) * s, True)
    d.text((mx, (10 if k11 else 40) * s), date_text, font=f_date, fill=0)
    dw = d.textlength(date_text, font=f_date)
    d.text((mx + dw + 24 * s, (40 if k11 else 62) * s), f"星期{wd}", font=font((72 if k11 else 64) * s, True), fill=0)
    # ---- Top: Taipei weather + temperature (two lines, bigger type) ----
    d.text((mx, (172 if k11 else 200) * s), w_main, font=font((92 if k11 else 82) * s, True), fill=0)
    if w_temp:
        d.text((mx, (277 if k11 else 300) * s), w_temp, font=font((54 if k11 else 48) * s, True), fill=0)
    if w_rain:
        d.text((mx, (332 if k11 else 352) * s), w_rain, font=font((54 if k11 else 48) * s, True), fill=0)
    d.line([(26 if k11 else 40) * s, (398 if k11 else 414) * s, W - (26 if k11 else 40) * s, (398 if k11 else 414) * s], fill=0, width=4)
    # ---- Month title + weekday header ----
    title = f"{calendar.month_name[month]} {year}"
    d.text((mx, (401 if k11 else 432) * s), title, font=font((74 if k11 else 66) * s, True), fill=0)
    x0, y0 = (26 if k11 else 40) * s, (568 if k11 else 588) * s
    cw = (W - (52 if k11 else 80) * s) // 7
    for di, lab in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]):
        hf = font((44 if k11 else 40) * s, True)
        tw = d.textlength(lab, font=hf)
        d.text((x0 + di * cw + (cw - tw) / 2, (491 if k11 else 514) * s), lab, font=hf, fill=0)
    d.line([(26 if k11 else 40) * s, (552 if k11 else 570) * s, W - (26 if k11 else 40) * s, (552 if k11 else 570) * s], fill=0, width=3)
    # ---- Smaller grid ----
    ch = min((165 if k11 else 140) * s, max(108 * s, (H - (77 if k11 else 110) * s - y0) // len(weeks)))
    def mark_font(text):
        # Long labels (e.g. 5-char 賴以晨生日 / 行憲紀念日) must fit inside the cell;
        # shrink only those, keep short labels at 26.
        avail = cw - 8 - 16 * s - 6
        return font(min(26 * s, max(17 * s, avail // max(1, len(text)))))
    # Lunar label sits under the day number; the event mark sits below it.
    # Positions depend on cell height (6-week months get shorter cells).
    tall = ch >= 128 * s
    lunar_fs = ((26 if k11 else 24) if tall else (24 if k11 else 22)) * s
    lunar_y = ((72 if k11 else 64) if tall else (66 if k11 else 56)) * s
    mark_y = ((100 if k11 else 96) if tall else (88 if k11 else 80)) * s
    mark_cap = ((26 if k11 else 26) if tall else (24 if k11 else 22)) * s
    def mark_font2(text):
        avail = cw - 8 - 16 * s - 6
        return font(min(mark_cap, max(17 * s, avail // max(1, len(text)))))
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            x = x0 + di * cw; y = y0 + wi * ch
            if day == today.day and month == today.month and year == today.year:
                d.rectangle([x, y, x + cw - 8, y + ch - 8], fill=0)
                d.text((x + 16 * s, y + 10 * s), str(day), font=font((56 if k11 else 54) * s, True), fill=255)
                lab = lunar_label(year, month, day)
                if day in marks and marks[day] == lab:
                    lab = plain_lunar(year, month, day)
                if lab:
                    d.text((x + 16 * s, y + lunar_y), lab, font=font(lunar_fs), fill=255)
                if day in marks:
                    d.text((x + 16 * s, y + mark_y), marks[day], font=mark_font2(marks[day]), fill=255)
            else:
                d.rectangle([x, y, x + cw - 8, y + ch - 8], outline=0, width=2)
                if day:
                    d.text((x + 16 * s, y + 10 * s), str(day), font=font((56 if k11 else 54) * s, True), fill=0)
                    lab = lunar_label(year, month, day)
                    if day in marks and marks[day] == lab:
                        lab = plain_lunar(year, month, day)
                    if lab:
                        d.text((x + 16 * s, y + lunar_y), lab, font=font(lunar_fs), fill=0)
                    if day in marks:
                        d.text((x + 16 * s, y + mark_y), marks[day], font=mark_font2(marks[day]), fill=0)
    dev = "Kindle 11" if (W, H) == (1236, 1648) else f"Kindle 7" if (W, H) == (1072, 1448) else "Kindle"
    d.text((mx, H - (56 if k11 else 80) * s), f"{dev}  {W} x {H}  |  Sunday start  |  Taipei weather  |  農曆",
           font=font((33 if k11 else 30) * s), fill=0)
    if size:
        tw, th = map(int, size.lower().split("x"))
        img = img.resize((tw, th), Image.LANCZOS)
    img.save(out)
    print("wrote", out, img.size, f"today={today} {w_main} | {w_temp} | {w_rain}")

if __name__ == "__main__":
    main()
