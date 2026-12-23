# Kindle 天氣月曆 v2：Kindle 11 用 KPM scriptlet，Kindle 7 用 KUAL

翔格的兩台 Kindle，每天一張 1236×1648（Kindle 11）／1072×1448（Kindle 7）
的靜態月曆，上面有台北今天的天氣、溫度、明天的溫度範圍。
電子墨水只在換圖時用電，畫好之後不用電也會一直顯示。

## 為什麼有 v2：上一版的 KUAL 選單在 Kindle 11 上不能用

上一版把更新程式做成 KUAL 選單（`extensions/weather-calendar/menu.json`），
那是舊越獄的做法。Kindle 11 是 5.19.2，用 SpringBreak + KPM 的新做法，
KUAL 在這種新越獄上已經過時、跑不起來。正確的做法是 scriptlet：
一個 `.sh` 檔放進 Kindle 的 `documents/`，它會出現在書庫裡像一本書，
點一下就執行。

- **Kindle 11（5.19.2，SpringBreak + KPM，KOReader kindlehf）**：用
  `kindle-11/documents/更新天氣月曆.sh`，不用 KUAL。
- **Kindle 7（5.16.2.1.1，WinterBreak2，KOReader kindlepw2）**：舊做法還能用，
  用 `kindle-7/extensions/weather-calendar/`，照上一版從 KUAL 選單跑。

## 檔案

- `render.py` — 在電腦 / GitHub Actions 上跑，畫月曆圖。用法：
  `python3 render.py 2026-12 kindle-11-calendar-2026-12.png 1236x1648`
  天氣用 Open-Meteo 台北（免費、不用 key），抓不到自動換 wttr.in。
- `kindle-11/documents/更新天氣月曆.sh` — Kindle 11 的 scriptlet，點一下就更新。
- `kindle-7/extensions/weather-calendar/` — Kindle 7 的 KUAL 版（menu.json + bin/update.sh）。
- `.github/workflows/render.yml` — 每天 07:00 台北時間自動畫當月＋下個月、
  兩台尺寸的圖，發佈到 GitHub Pages。
- `kindle-11-calendar-2026-12.png` / `kindle-11-calendar-2027-01.png`、
  `kindle-7-calendar-2026-12.png` / `kindle-7-calendar-2027-01.png` —
  2026-12-22 實測畫好的圖。1 月那張有標賴以晨生日 1/14、香港 1/15、回台北 1/16；
  12 月那張有標冬至 12/22、行憲日 12/25。

## 安裝步驟

### 先把圖推上 GitHub（兩台共用）

1. 把這個資料夾推上 GitHub，倉庫名稱 `kindle7`，
   在 Settings > Pages 開啟 GitHub Pages（branch: main）。
2. 把 `kindle-11/documents/更新天氣月曆.sh` 和
   `kindle-7/extensions/weather-calendar/bin/update.sh` 裡的
   `mjoy101-rgb` 改成你的 GitHub 帳號：
   `https://mjoy101-rgb.github.io/kindle7`

### Kindle 11

1. 先裝好 KOReader：搜尋列打 `;kpm update`，再打 `;kpm install koreader`。
2. 用 USB 把 `kindle-11/documents/更新天氣月曆.sh`
   複製到 Kindle 的 `documents/` 資料夾。
3. 書庫裡會出現一本叫「更新天氣月曆」的書，點一下就跑。
   成功後 log 在 `/mnt/us/weather-calendar.log`。
4. 之後每天早上點一次就好，點完畫面就是今天的月曆。

### Kindle 7

1. 用 USB 把 `kindle-7/extensions/weather-calendar/` 整個資料夾
   複製到 Kindle 的 `extensions/` 裡。
2. 在 Kindle 上開 KUAL > 更新天氣月曆，先手動跑一次測試。

## 注意事項（誠實說）

- 畫圖和天氣抓取已在本機實測，Kindle 上的部分還沒在你的兩台上真的跑過。
  第一次請先手動跑一次，看 log，下載失敗會保留昨天的圖，不會白屏。
- v2 是**手動點一次**，不是全自動 07:00：喚醒鬧鐘只能叫醒機器，
  沒東西會自動重跑 scriptlet，所以每天早上點一下書庫裡那本「更新天氣月曆」。
  上一版寫的自動喚醒，在 KPM 這套上是做不到的，v2 把那段拿掉了。
- Kindle 內建的 BusyBox `wget` 不支援 HTTPS，scriptlet 會先試 `curl`，
  比較新的韌體有支援 HTTPS 的 curl；如果下載失敗，改用 KOReader 的下載
  或在區網內架一個 http 伺服器。
- 越獄有風險，改機前請先確認韌體版本適用（kindlemodding.org 的越獄精靈），
  並且先備份。
- 萬一自動版跑不起來，備案就是手機傳送：每天早上做好圖傳給你，
  你用 Send to Kindle 傳過去，一樣能用。
