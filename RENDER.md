# Sotuv botini Render'ga qo'yish (bepul tarif)

Render'da bot **webhook** rejimida ishlaydi: Telegram xabar kelganda serverni o'zi uyg'otadi.
Kompyuterda esa avvalgidek `start.bat` bilan ishlaydi. Kod bitta, rejimni bot o'zi tanlaydi.

## 1. Kodni GitHub'ga yuklash
1. github.com → **New repository** → nomi `servisai-sotuv-bot` → **Private** → **Create repository**.
2. Ochilgan sahifada **uploading an existing file** havolasini bosing.
3. `sotuv_bot.zip` ichidagi fayllarni (zip'ning o'zini emas) shu oynaga tortib tashlang:
   `bot.py`, `mahsulotlar.json`, `logo.png`, `requirements.txt`, `render.yaml`, `.gitignore`, `.env.example`.
   **`.env` faylini yuklamang** — unda token bor.
4. **Commit changes** ni bosing.

## 2. Render'da Web Service ochish
1. Render → **My project** → **+ New** → **Web Service**.
2. **GitHub** ni ulang (birinchi marta Render ruxsat so'raydi) va `servisai-sotuv-bot` reponi tanlang.
3. Sozlamalar:
   - Name: `servisai-sotuv-bot`
   - Region: **Frankfurt** (Toshkentga eng yaqin)
   - Branch: `main`
   - Language: **Python 3**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python bot.py`
   - Instance Type: **Free**
4. **Environment Variables** bo'limiga o'zingiz yozing:
   - `BOT_TOKEN` — @BotFather bergan token
   - `OWNER_ID` — Telegram ID raqamingiz
5. **Deploy Web Service** ni bosing. 2–3 daqiqadan keyin **Logs** da
   `Webhook: https://servisai-sotuv-bot.onrender.com/webhook` qatori chiqsa, bot tayyor.
6. Telegram'da @Servisai_uz_bot ga `/start` yozing.

## 3. Premium emojilar Render'da saqlanib qolishi uchun
Bepul tarifda server har uyg'onganda diski tozalanadi. Shuning uchun:
1. Botga `/sozlash` yozing va emojilarni yuboring.
2. Oxirida bot `EMOJI_IDS=...` qatorini yuboradi (keyin ham `/emoji_env` bilan olish mumkin).
3. Render → servis → **Environment** → **Add Environment Variable**: Key `EMOJI_IDS`, Value — `=` dan keyingi qism. **Save** (servis qayta ishga tushadi).

## Bilish kerak
- 15 daqiqa xabar bo'lmasa, server uxlaydi. Uyg'ongandan keyingi birinchi javob **30–60 soniya** kechikadi, keyingilari darhol.
- Server uxlaganda `/buyurtmalar` va `/statistika` ro'yxati tozalanadi. Buyurtma xabarlari Telegram'da qoladi, ulardagi tugmalar va Reply ishlayveradi.
- Mijozga javob yozish uchun uning **💬 sarlavha xabariga** (ismi va 🆔 yozilgan) Reply qiling.
- Narxni o'zgartirish: GitHub'da `mahsulotlar.json` → qalam (Edit) → **Commit**. Render o'zi qayta yuklaydi.
- Render ishlab turganda kompyuterda `start.bat` ni ishga tushirmang: ikkalasi bir botni talashadi.
