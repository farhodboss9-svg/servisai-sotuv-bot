# ServisAI sotuv boti (@Servisai_uz_bot) — o'rnatish

## Nima bor
- Til tanlash (o'zbekcha / ruscha), logotip va bosh menyu.
- Xizmatlar katalogi → tarif → tasdiqlash → telefon raqam → buyurtma raqami (#1001, #1002 ...).
- Narxlar ro'yxati, to'lov usullari, savol-javob, kanal va sayt tugmalari.
- Buyurtma sizga keladi, tugmalar bilan holatini o'zgartirasiz (Qabul / To'lov kutilmoqda / Bajarildi / Bekor), mijozga xabar o'zi boradi.
- Mijoz yozgan har qanday xabar (matn, chek rasmi, ovoz) sizga keladi. O'sha xabarga **Reply** qilib yozsangiz, javob mijozga boradi.
- Premium emojilar: matnlarda va tugmalarning ikonkasida. Tugmalar rangli (ko'k, yashil, qizil).

## 1. O'rnatish (bir marta)
1. `sotuv_bot.zip` ni oching, masalan `D:\ServisAI-SotuvBot` papkasiga.
2. `start.bat` ni ikki marta bosing. Birinchi marta `.env` fayli Bloknotda ochiladi:
   - `BOT_TOKEN=` — @BotFather bergan token;
   - `OWNER_ID=` — sizning Telegram ID (Jarvis'dagi bilan bir xil).
   Saqlang va Bloknotni yoping. Bot kutubxonalarni o'rnatadi va ishga tushadi.
3. Telegram'da @Servisai_uz_bot ga `/start` yozing.

Python kompyuteringizda bor (Jarvis ishlayapti). Kerakli versiya: 3.10 yoki yangiroq.

## 2. Premium emojilarni ulash (bir marta, 5 daqiqa)
Botga **o'z akkauntingizdan** (Premium bor akkaunt) yozing:
- `/sozlash` — bot ketma-ket so'raydi: ServisAI logosi, Canva, CapCut, ChatGPT, Gemini ... Har biriga emoji panelingizdan premium emojini yuborasiz. Keraksizini `/skip`, tugatish `/stop`.
- Yoki bittalab: `/emoji capcut` va yoniga premium emoji. Bir xabarda bir nechta: `/emoji capcut 🎬 canva 🎨 chatgpt 🤖`.
- `/emoji` — ro'yxat va kalit nomlari, `/emoji_test` — ishlayotganini tekshirish.

Premium emoji qo'yilmagan joyda bot oddiy emoji ishlatadi, shuning uchun bot sozlashdan oldin ham ishlaydi.

**Telegram qoidasi:** 2026-yil fevraldan (Bot API 9.4) bot premium emojini xabarlarda va tugma ikonkalarida ishlata oladi, agar **bot egasining** (@BotFather'da botni ochgan akkaunt) Telegram Premium obunasi faol bo'lsa. Premium tugasa, bot o'zi oddiy emojilarga o'tadi.

## 3. Narxlarni o'zgartirish
`mahsulotlar.json` ni Bloknotda oching, `narx` ni o'zgartiring (so'mda, `null` = "narxini admin aytadi", `"dan": true` = "...dan"). Saqlang va botga `/yangila` yozing.

## 4. Admin buyruqlari
`/buyurtmalar` — oxirgi 10 ta, `/statistika`, `/sozlash`, `/emoji`, `/emoji_test`, `/yangila`, `/id`.

## 5. Kompyuter yoqilganda o'zi ishga tushsin (ixtiyoriy)
`Win + R` → `shell:startup` → ochilgan papkaga `start.bat` ning yorlig'ini (Ярлык) qo'ying.

## Eslatma
- Render (bepul server) ga qo'yish: RENDER.md ga qarang.
- Jarvis va bu bot alohida ishlaydi, ikkalasi bir vaqtda yoqilishi mumkin.
- Bot `data` papkasida buyurtma va mijozlar ro'yxatini saqlaydi. Uni o'chirmang.
- Bot ishga tushganda o'z tavsifini (About) va buyruqlar menyusini yozadi. Xohlamasangiz `.env` da `SET_PROFILE=false`.
