"""
ServisAI sotuv boti (@Servisai_uz_bot) — premium emojilar bilan bezatilgan.

Nima qiladi:
1. Mijozga til tanlatadi (oʻzbekcha / ruscha), bosh menyu, katalog, narxlar, toʻlov usullari, savol-javob.
2. Buyurtma: xizmat -> tarif -> tasdiqlash -> telefon raqam -> buyurtma raqami.
   Buyurtma adminga keladi, admin tugma bilan holatini oʻzgartiradi, mijozga xabar boradi.
3. Mijoz yozgan har qanday xabar (matn, rasm, toʻlov cheki, ovoz) adminga boradi.
   Admin oʻsha xabarga "Reply" qilib javob yozsa, javob mijozga boradi.
4. Premium (custom) emojilar matnlarda va tugmalarning ikonkalarida.
   Telegram qoidasi (Bot API 9.4, 2026-fevral): bot egasida Telegram Premium boʻlsa, bot
   oʻzi yuborgan xabarlarda va tugmalarda custom emoji ishlata oladi.
   Agar Telegram rad etsa, bot oʻsha xabarni oddiy emojilar bilan yuboradi.

Admin buyruqlari: /sozlash, /emoji, /emoji_tozala, /emoji_test, /yangila, /buyurtmalar, /statistika, /id
"""

import asyncio
import hashlib
import html
import json
import logging
import os
import re
import time
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatType, ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReactionTypeEmoji,
    ReplyKeyboardMarkup,
)
from dotenv import load_dotenv

load_dotenv()


def env_bool(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.lstrip("-").isdigit()}
if OWNER_ID:
    ADMIN_IDS.add(OWNER_ID)
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0") or 0) or OWNER_ID   # buyurtmalar qayerga keladi
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/servisai24")
SITE_URL = os.getenv("SITE_URL", "https://servisai.uz")
TOLOV_UZ = os.getenv("TOLOV_UZ", "Click, Payme, Uzcard yoki Humo")
TOLOV_RU = os.getenv("TOLOV_RU", "Click, Payme, Uzcard или Humo")
UZ_NEW_ALPHABET = env_bool("UZ_NEW_ALPHABET", "true")   # sh→ş, ch→ç, oʻ→ö, gʻ→ğ
SET_PROFILE = env_bool("SET_PROFILE", "true")           # bot tavsifi va buyruqlar roʻyxatini oʻzi yozadi
LOGO_ON_START = env_bool("LOGO_ON_START", "true")
EMOJI_IDS_ENV = os.getenv("EMOJI_IDS", "").strip()      # Render uchun: capcut=5368...,canva=5371...

# Render (yoki boshqa server) uchun webhook rejimi. Kompyuterda bu boʻsh qoladi va bot polling bilan ishlaydi.
ON_RENDER = bool(os.getenv("RENDER"))
WEBHOOK_BASE = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
WEBHOOK_PATH = "/webhook"
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET") or hashlib.sha256(f"servisai:{BOT_TOKEN}".encode()).hexdigest()[:48]
PORT = int(os.getenv("PORT", "10000"))

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
PRODUCTS_FILE = BASE_DIR / "mahsulotlar.json"
LOGO_FILE = BASE_DIR / "logo.png"
EMOJI_FILE = DATA_DIR / "emoji.json"
USERS_FILE = DATA_DIR / "users.json"
ORDERS_FILE = DATA_DIR / "orders.json"
RELAY_FILE = DATA_DIR / "relay.json"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("sotuv")


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


# ---------- Premium emojilar ----------
# kalit, oddiy emoji (zaxira), /sozlash da koʻrinadigan nom
EMOJI_LIST = [
    ("logo", "✨", "ServisAI logosi (servisai.uz emojingiz)"),
    ("canva", "🎨", "Canva"),
    ("capcut", "🎬", "CapCut"),
    ("chatgpt", "🤖", "ChatGPT"),
    ("gemini", "💎", "Gemini"),
    ("heygen", "🧑‍💼", "HeyGen"),
    ("flow", "🌊", "Flow"),
    ("antigravity", "🪐", "Antigravity"),
    ("telegram", "✈️", "Telegram"),
    ("raqam", "📱", "Virtual raqam"),
    ("salom", "👋", "Salomlashish"),
    ("olov", "🔥", "Olov / aksiya"),
    ("katalog", "🛍", "Katalog"),
    ("narx", "💰", "Narx"),
    ("tolov", "💳", "Toʻlov"),
    ("savat", "🛒", "Buyurtma / savat"),
    ("tasdiq", "✅", "Tasdiq"),
    ("bekor", "❌", "Bekor qilish"),
    ("soat", "⏳", "Kutish / vaqt"),
    ("telefon", "📞", "Telefon"),
    ("savol", "❓", "Savol"),
    ("admin", "👨‍💻", "Admin"),
    ("kanal", "📢", "Kanal"),
    ("sayt", "🌐", "Sayt"),
    ("til", "🗣", "Til"),
    ("orqaga", "⬅️", "Orqaga"),
    ("uy", "🏠", "Bosh menyu"),
    ("pastga", "👇", "Pastga koʻrsatkich"),
    ("raketa", "🚀", "Raketa / bajarildi"),
    ("yulduz", "⭐", "Yulduz"),
    ("sovga", "🎁", "Sovgʻa"),
    ("lang_uz", "🇺🇿", "Oʻzbekcha"),
    ("lang_ru", "🇷🇺", "Русский"),
]
PLAIN = {k: p for k, p, _ in EMOJI_LIST}
EMOJI_NAMES = {k: n for k, _, n in EMOJI_LIST}

def parse_emoji_env(raw: str) -> dict:
    """EMOJI_IDS=capcut=5368324170671202286,canva=5371... -> {kalit: {"id", "alt"}}"""
    out = {}
    for part in raw.replace(";", ",").split(","):
        if "=" not in part:
            continue
        key, cid = (x.strip() for x in part.split("=", 1))
        if key and cid.isdigit():
            out[key] = {"id": cid, "alt": ""}
    return out


def emoji_env_line() -> str:
    return "EMOJI_IDS=" + ",".join(f"{k}={v['id']}" for k, v in emoji_ids.items())


# kalit -> {"id": custom_emoji_id, "alt": "🎬"}. Avval .env/Render dagi EMOJI_IDS, ustidan data/emoji.json
# Public Telegram custom emoji defaults; owner configuration still takes precedence.
DEFAULT_EMOJI_IDS = {
    "logo": {"id": "5289763682614555005", "alt": "🤖"},
    "salom": {"id": "5289699438493739373", "alt": "👋"},
    "olov": {"id": "5289748096178238824", "alt": "🔥"},
    "katalog": {"id": "5289951205181665593", "alt": "📦"},
    "narx": {"id": "5289706559549518215", "alt": "🏷️"},
    "savat": {"id": "5289757631005638268", "alt": "📩"},
    "tasdiq": {"id": "5289995769762328650", "alt": "✅"},
    "soat": {"id": "5290024095071646060", "alt": "⏳"},
    "savol": {"id": "5289534967016109276", "alt": "🎧"},
    "admin": {"id": "5289852657157058422", "alt": "🔎"},
    "kanal": {"id": "5289809106188674926", "alt": "📢"},
    "raketa": {"id": "5289559886416361637", "alt": "🚀"},
    "yulduz": {"id": "5289620819117388885", "alt": "✨"},
    "gemini": {"id": "5289863025208111982", "alt": "💎"},
    "canva": {"id": "5256251637646787356", "alt": "🤖"},
    "capcut": {"id": "5375464961822695044", "alt": "🎬"},
    "chatgpt": {"id": "5255760585445901285", "alt": "🤖"},
    "heygen": {"id": "5190458330719461749", "alt": "🧑‍💻"},
    "flow": {"id": "5375309569905938163", "alt": "📹"},
    "antigravity": {"id": "5319139188744936824", "alt": "🛸"},
    "telegram": {"id": "5206615520945666304", "alt": "✈️"},
    "raqam": {"id": "5407025283456835913", "alt": "📱"},
    "tolov": {"id": "5213249540315971638", "alt": "👝"},
    "bekor": {"id": "5465665476971471368", "alt": "❌"},
    "telefon": {"id": "5467539229468793355", "alt": "📞"},
    "sayt": {"id": "5399898266265475100", "alt": "🌍"},
    "til": {"id": "5370765563226236970", "alt": "🗣"},
    "orqaga": {"id": "5963223853231509569", "alt": "⬅️"},
    "uy": {"id": "5465226866321268133", "alt": "🏠"},
    "pastga": {"id": "5470177992950946662", "alt": "👇"},
    "sovga": {"id": "5199749070830197566", "alt": "🎁"},
    "lang_uz": {"id": "5465199760782665460", "alt": "🇺🇿"},
    "lang_ru": {"id": "5467784510756104319", "alt": "🇷🇺"},
}
emoji_ids: dict[str, dict] = {**DEFAULT_EMOJI_IDS, **parse_emoji_env(EMOJI_IDS_ENV), **load_json(EMOJI_FILE, {})}
premium = {"on": True, "fails": 0}


def has_premium(key: str) -> bool:
    return premium["on"] and key in emoji_ids


def e(key: str) -> str:
    """Matn ichidagi emoji: premium boʻlsa <tg-emoji>, boʻlmasa oddiy."""
    plain = PLAIN.get(key, "▫️")
    if has_premium(key):
        item = emoji_ids[key]
        return f'<tg-emoji emoji-id="{item["id"]}">{item.get("alt") or plain}</tg-emoji>'
    return plain


# ---------- Yangi oʻzbek alifbosi (Jarvis bilan bir xil) ----------
_APOS = "ʻ'’`‘ʼ"
_FOREIGN = {"flash", "flow", "shorts", "push", "fresh", "shop", "english", "cash", "touch", "search", "tech"}


def _is_foreign(word: str) -> bool:
    w = word.lower()
    if w in _FOREIGN or any(ch.isdigit() for ch in word):
        return True
    if any(c.isupper() for c in word[1:]):            # ChatGPT, CapCut, HeyGen
        return True
    if "w" in w or re.search(r"c(?!h)", w) or "th" in w or "ph" in w:
        return True
    return False


def to_new_uz(text: str) -> str:
    def conv(m):
        word = m.group(0)
        if _is_foreign(word):
            return word
        word = re.sub(rf"o[{_APOS}]", "ö", word)
        word = re.sub(rf"O[{_APOS}]", "Ö", word)
        word = re.sub(rf"g[{_APOS}]", "ğ", word)
        word = re.sub(rf"G[{_APOS}]", "Ğ", word)
        word = word.replace("SH", "Ş").replace("Sh", "Ş").replace("sh", "ş")
        word = word.replace("CH", "Ç").replace("Ch", "Ç").replace("ch", "ç")
        return word
    parts = re.split(r"(\S*(?:https?://|www\.|\.uz|\.com|t\.me/|@)\S*)", text)
    return "".join(p if i % 2 else re.sub(rf"[A-Za-z{_APOS}]+", conv, p) for i, p in enumerate(parts))


def uz_fix(text: str, lang: str) -> str:
    """HTML teglarga tegmasdan, faqat matnni yangi alifboga oʻtkazadi."""
    if lang != "uz" or not UZ_NEW_ALPHABET:
        return text
    parts = re.split(r"(<[^>]+>)", text)
    return "".join(p if p.startswith("<") else to_new_uz(p) for p in parts)


# ---------- Matnlar (bemalol oʻzgartiring; [[kalit]] = premium emoji) ----------
TEXTS = {
    "uz": {
        "start_photo": "[[logo]] <b>ServisAI | AI obunalar</b>",
        "menu": (
            "[[salom]] Assalomu alaykum, <b>{name}</b>!\n\n"
            "[[logo]] <b>ServisAI | AI obunalar</b> botiga xush kelibsiz.\n\n"
            "[[olov]] ChatGPT, CapCut, Canva, Gemini, HeyGen va boshqa AI xizmatlarni shu yerda "
            "tez va qulay buyurtma qiling.\n\n"
            "[[pastga]] Kerakli boʻlimni tanlang:"
        ),
        "b_catalog": "Xizmatlar katalogi", "b_prices": "Narxlar roʻyxati", "b_pay": "Toʻlov usullari",
        "b_faq": "Savol-javob", "b_admin": "Adminga yozish", "b_channel": "Kanalimiz", "b_site": "Saytimiz",
        "b_lang": "Til / Язык", "b_back": "Orqaga", "b_home": "Bosh menyu", "b_confirm": "Tasdiqlash",
        "b_cancel": "Bekor qilish", "b_phone": "Raqamni yuborish", "b_skip": "Oʻtkazib yuborish",
        "r_catalog": "Katalog", "r_menu": "Menyu", "r_admin": "Adminga yozish",
        "catalog": "[[katalog]] <b>Xizmatlar katalogi</b>\n\nKerakli xizmatni tanlang [[pastga]]",
        "product": "{icon} <b>{name}</b>\n\n{desc}\n\n[[narx]] <b>Tariflar:</b>\n{plans}\n\n[[pastga]] Tarifni tanlang:",
        "plan_line": "▫️ {plan} — <b>{price}</b>",
        "ask_price": "narxini admin aytadi",
        "confirm": (
            "[[savat]] <b>Buyurtmangiz:</b>\n\n{icon} {name}\n[[soat]] Tarif: <b>{plan}</b>\n"
            "[[narx]] Narx: <b>{price}</b>\n\nTasdiqlaysizmi?"
        ),
        "ask_phone": (
            "[[telefon]] Siz bilan bogʻlanishimiz uchun telefon raqamingizni yuboring.\n\n"
            "Pastdagi «Raqamni yuborish» tugmasini bosing yoki oʻtkazib yuboring."
        ),
        "order_done": (
            "[[tasdiq]] <b>Buyurtma #{oid} qabul qilindi!</b>\n\n{icon} {name} — {plan}\n[[narx]] {price}\n\n"
            "[[tolov]] <b>Toʻlov:</b> {pay}\n\n"
            "[[soat]] Admin tez orada siz bilan bogʻlanadi. Toʻlov chekini shu chatga rasm qilib yuborishingiz mumkin."
        ),
        "cancelled": "[[bekor]] Buyurtma bekor qilindi.",
        "prices": "[[olov]] <b>NARXLAR — barcha xizmatlar bir joyda</b>\n\n{lines}\n\n[[savat]] Buyurtma berish uchun «Xizmatlar katalogi»ni oching.",
        "price_line": "{icon} <b>{name}</b> — {price}",
        "pay": (
            "[[tolov]] <b>Toʻlov usullari</b>\n\n{pay}\n\n"
            "[[tasdiq]] Buyurtma berganingizdan soʻng admin toʻlov maʼlumotini yuboradi. "
            "Toʻlov chekini shu chatga yuboring."
        ),
        "faq": (
            "[[savol]] <b>Savol-javob</b>\n\n"
            "<b>Qanday buyurtma beraman?</b>\n«Xizmatlar katalogi» → xizmat → tarif → «Tasdiqlash».\n\n"
            "<b>Qanday toʻlayman?</b>\n{pay}. Toʻlov maʼlumotini admin yuboradi.\n\n"
            "<b>Savolim bor boʻlsa-chi?</b>\nShu chatga yozing, admin shu yerda javob beradi.\n\n"
            "[[kanal]] Yangiliklar va aksiyalar: kanalimizda."
        ),
        "admin_prompt": "[[admin]] Savolingizni shu yerga yozing: matn, rasm yoki ovozli xabar. Admin shu chatda javob beradi.",
        "relayed": "[[tasdiq]] Xabaringiz adminga yuborildi. Javobni shu yerda olasiz.",
        "admin_reply": "[[admin]] <b>Admin javobi:</b>",
        "st_accepted": "[[tasdiq]] Buyurtma #{oid} qabul qilindi. Admin siz bilan bogʻlanadi.",
        "st_waiting": "[[tolov]] Buyurtma #{oid}: toʻlov kutilmoqda. Toʻlov chekini shu chatga yuboring.",
        "st_done": "[[raketa]] Buyurtma #{oid} bajarildi! Xaridingiz uchun rahmat [[yulduz]]",
        "st_cancel": "[[bekor]] Buyurtma #{oid} bekor qilindi. Savolingiz boʻlsa, shu yerga yozing.",
        "lang_set": "[[tasdiq]] Til: Oʻzbekcha",
        "som": "soʻm", "dan": "dan",
    },
    "ru": {
        "start_photo": "[[logo]] <b>ServisAI | AI подписки</b>",
        "menu": (
            "[[salom]] Здравствуйте, <b>{name}</b>!\n\n"
            "[[logo]] Добро пожаловать в <b>ServisAI | AI подписки</b>.\n\n"
            "[[olov]] Здесь можно быстро и удобно заказать ChatGPT, CapCut, Canva, Gemini, HeyGen "
            "и другие AI-сервисы.\n\n"
            "[[pastga]] Выберите раздел:"
        ),
        "b_catalog": "Каталог услуг", "b_prices": "Прайс-лист", "b_pay": "Способы оплаты",
        "b_faq": "Вопросы и ответы", "b_admin": "Написать админу", "b_channel": "Наш канал", "b_site": "Наш сайт",
        "b_lang": "Til / Язык", "b_back": "Назад", "b_home": "Главное меню", "b_confirm": "Подтвердить",
        "b_cancel": "Отменить", "b_phone": "Отправить номер", "b_skip": "Пропустить",
        "r_catalog": "Каталог", "r_menu": "Меню", "r_admin": "Написать админу",
        "catalog": "[[katalog]] <b>Каталог услуг</b>\n\nВыберите услугу [[pastga]]",
        "product": "{icon} <b>{name}</b>\n\n{desc}\n\n[[narx]] <b>Тарифы:</b>\n{plans}\n\n[[pastga]] Выберите тариф:",
        "plan_line": "▫️ {plan} — <b>{price}</b>",
        "ask_price": "цену сообщит админ",
        "confirm": (
            "[[savat]] <b>Ваш заказ:</b>\n\n{icon} {name}\n[[soat]] Тариф: <b>{plan}</b>\n"
            "[[narx]] Цена: <b>{price}</b>\n\nПодтверждаете?"
        ),
        "ask_phone": (
            "[[telefon]] Отправьте ваш номер телефона, чтобы мы могли с вами связаться.\n\n"
            "Нажмите «Отправить номер» внизу или пропустите."
        ),
        "order_done": (
            "[[tasdiq]] <b>Заказ #{oid} принят!</b>\n\n{icon} {name} — {plan}\n[[narx]] {price}\n\n"
            "[[tolov]] <b>Оплата:</b> {pay}\n\n"
            "[[soat]] Админ скоро свяжется с вами. Чек об оплате можно отправить сюда фотографией."
        ),
        "cancelled": "[[bekor]] Заказ отменён.",
        "prices": "[[olov]] <b>ЦЕНЫ — все сервисы в одном месте</b>\n\n{lines}\n\n[[savat]] Чтобы заказать, откройте «Каталог услуг».",
        "price_line": "{icon} <b>{name}</b> — {price}",
        "pay": (
            "[[tolov]] <b>Способы оплаты</b>\n\n{pay}\n\n"
            "[[tasdiq]] После заказа админ пришлёт реквизиты. Чек об оплате отправьте в этот чат."
        ),
        "faq": (
            "[[savol]] <b>Вопросы и ответы</b>\n\n"
            "<b>Как заказать?</b>\n«Каталог услуг» → услуга → тариф → «Подтвердить».\n\n"
            "<b>Как оплатить?</b>\n{pay}. Реквизиты пришлёт админ.\n\n"
            "<b>Есть вопрос?</b>\nНапишите в этот чат, админ ответит здесь.\n\n"
            "[[kanal]] Новости и акции: в нашем канале."
        ),
        "admin_prompt": "[[admin]] Напишите ваш вопрос сюда: текст, фото или голосовое. Админ ответит в этом чате.",
        "relayed": "[[tasdiq]] Сообщение отправлено админу. Ответ придёт сюда.",
        "admin_reply": "[[admin]] <b>Ответ админа:</b>",
        "st_accepted": "[[tasdiq]] Заказ #{oid} принят. Админ свяжется с вами.",
        "st_waiting": "[[tolov]] Заказ #{oid}: ожидается оплата. Отправьте чек в этот чат.",
        "st_done": "[[raketa]] Заказ #{oid} выполнен! Спасибо за покупку [[yulduz]]",
        "st_cancel": "[[bekor]] Заказ #{oid} отменён. Если есть вопросы, напишите сюда.",
        "lang_set": "[[tasdiq]] Язык: русский",
        "som": "сум", "dan": "от",
    },
}
LANG_PICK = "[[til]] Tilni tanlang / Выберите язык:"

_MARK = re.compile(r"\[\[(\w+)\]\]")


def esc(v) -> str:
    return html.escape(str(v), quote=False)


def tr(lang: str, key: str, **kw) -> str:
    """Tayyor HTML: oʻzgaruvchilar ekranlanadi, [[kalit]] -> emoji, oʻzbekcha boʻlsa yangi alifbo."""
    tpl = TEXTS.get(lang, TEXTS["uz"]).get(key, key)
    text = tpl.format(**kw) if kw else tpl
    text = _MARK.sub(lambda m: e(m.group(1)), text)
    return uz_fix(text, lang)


def label(lang: str, key: str) -> str:
    return uz_fix(TEXTS.get(lang, TEXTS["uz"]).get(key, key), lang)


def btn(text: str, ekey: str | None = None, cb: str | None = None, url: str | None = None, style: str | None = None):
    """Tugma: premium emoji boʻlsa ikonka sifatida, boʻlmasa matn boshida oddiy emoji."""
    icon = None
    if ekey:
        if has_premium(ekey):
            icon = emoji_ids[ekey]["id"]
        else:
            text = f"{PLAIN.get(ekey, '')} {text}".strip()
    return InlineKeyboardButton(text=text, callback_data=cb, url=url, icon_custom_emoji_id=icon, style=style)


def rbtn(text: str, ekey: str | None = None, **kw):
    icon = None
    if ekey:
        if has_premium(ekey):
            icon = emoji_ids[ekey]["id"]
        else:
            text = f"{PLAIN.get(ekey, '')} {text}".strip()
    return KeyboardButton(text=text, icon_custom_emoji_id=icon, **kw)


def ikb(rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[r for r in rows if r])


# ---------- Maʼlumotlar ----------
products: dict = {}
users: dict = load_json(USERS_FILE, {})
orders: list = load_json(ORDERS_FILE, [])
relay: dict = load_json(RELAY_FILE, {})     # "chat_id:msg_id" (admin tomonda) -> mijoz user_id
pending: dict[int, dict] = {}               # mijoz -> {"pid", "i"} telefon kutilayotgan buyurtma
setup = {"user": 0, "i": -1}                # /sozlash holati


def load_products():
    global products
    data = load_json(PRODUCTS_FILE, {})
    products = {k: v for k, v in data.items() if not k.startswith("_") and isinstance(v, dict)}
    log.info("Mahsulotlar: %d", len(products))


def is_admin(uid: int | None) -> bool:
    return bool(uid and uid in ADMIN_IDS)


def user_lang(uid: int) -> str:
    return users.get(str(uid), {}).get("lang", "uz")


def remember_user(m_or_cb, lang: str | None = None):
    u = m_or_cb.from_user
    rec = users.setdefault(str(u.id), {"first": int(time.time())})
    rec.update({"name": u.full_name, "username": u.username or ""})
    if lang:
        rec["lang"] = lang
    save_json(USERS_FILE, users)
    return rec


def price_text(lang: str, plan: dict) -> str:
    n = plan.get("narx")
    if n is None:
        return label(lang, "ask_price")
    s = f"{int(n):,}".replace(",", " ")
    som = TEXTS[lang]["som"]
    if plan.get("dan"):
        out = f"от {s} {som}" if lang == "ru" else f"{s} {som}{TEXTS['uz']['dan']}"
    else:
        out = f"{s} {som}"
    return uz_fix(out, lang)


def plan_name(lang: str, plan: dict) -> str:
    return uz_fix(plan.get(lang) or plan.get("uz") or "", lang)


def prod_name(lang: str, p: dict) -> str:
    return p.get(f"nom_{lang}") or p.get("nom") or ""


def prod_desc(lang: str, p: dict) -> str:
    return p.get(f"tavsif_{lang}") or p.get("tavsif_uz") or ""


# ---------- Koʻrinishlar: (matn, tugmalar) ----------

def v_lang():
    return _MARK.sub(lambda m: e(m.group(1)), LANG_PICK), ikb([[
        btn("Oʻzbekcha", "lang_uz", cb="lang:uz"),
        btn("Русский", "lang_ru", cb="lang:ru"),
    ]])


def v_menu(lang: str, name: str):
    return tr(lang, "menu", name=esc(name)), ikb([
        [btn(label(lang, "b_catalog"), "katalog", cb="cat", style="primary")],
        [btn(label(lang, "b_prices"), "narx", cb="prices"), btn(label(lang, "b_pay"), "tolov", cb="pay")],
        [btn(label(lang, "b_faq"), "savol", cb="faq"), btn(label(lang, "b_admin"), "admin", cb="admin")],
        [btn(label(lang, "b_channel"), "kanal", url=CHANNEL_URL), btn(label(lang, "b_site"), "sayt", url=SITE_URL)],
        [btn(label(lang, "b_lang"), "til", cb="langs")],
    ])


def v_catalog(lang: str):
    items = [btn(prod_name(lang, p), p.get("emoji", pid), cb=f"p:{pid}") for pid, p in products.items()]
    rows = [items[i:i + 2] for i in range(0, len(items), 2)]
    rows.append([btn(label(lang, "b_back"), "orqaga", cb="menu")])
    return tr(lang, "catalog"), ikb(rows)


def v_product(lang: str, pid: str):
    p = products[pid]
    plans = p.get("tariflar", [])
    lines = "\n".join(tr(lang, "plan_line", plan=esc(plan_name(lang, t)), price=esc(price_text(lang, t))) for t in plans)
    text = tr(lang, "product", icon=e(p.get("emoji", pid)), name=esc(prod_name(lang, p)), desc=esc(prod_desc(lang, p)), plans=lines)
    rows = [[btn(f"{plan_name(lang, t)} — {price_text(lang, t)}", "savat", cb=f"t:{pid}:{i}", style="success")]
            for i, t in enumerate(plans)]
    rows.append([btn(label(lang, "b_back"), "orqaga", cb="cat"), btn(label(lang, "b_home"), "uy", cb="menu")])
    return text, ikb(rows)


def v_confirm(lang: str, pid: str, i: int):
    p = products[pid]
    t = p["tariflar"][i]
    text = tr(lang, "confirm", icon=e(p.get("emoji", pid)), name=esc(prod_name(lang, p)),
              plan=esc(plan_name(lang, t)), price=esc(price_text(lang, t)))
    return text, ikb([
        [btn(label(lang, "b_confirm"), "tasdiq", cb=f"ok:{pid}:{i}", style="success"),
         btn(label(lang, "b_cancel"), "bekor", cb=f"p:{pid}", style="danger")],
    ])


def v_prices(lang: str):
    lines = []
    for pid, p in products.items():
        plans = p.get("tariflar", [])
        if not plans:
            continue
        if len(plans) == 1:
            pr = price_text(lang, plans[0])
        else:
            pr = ", ".join(f"{plan_name(lang, t)}: {price_text(lang, t)}" for t in plans if t.get("narx") is not None) \
                or price_text(lang, plans[0])
        lines.append(tr(lang, "price_line", icon=e(p.get("emoji", pid)), name=esc(prod_name(lang, p)), price=esc(pr)))
    return tr(lang, "prices", lines="\n".join(lines)), ikb([
        [btn(label(lang, "b_catalog"), "katalog", cb="cat", style="primary")],
        [btn(label(lang, "b_back"), "orqaga", cb="menu")],
    ])


def pay_text(lang: str) -> str:
    return TOLOV_RU if lang == "ru" else TOLOV_UZ


def v_simple(lang: str, key: str, **kw):
    return tr(lang, key, **kw), ikb([[btn(label(lang, "b_back"), "orqaga", cb="menu")]])


def reply_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(resize_keyboard=True, is_persistent=True, keyboard=[
        [rbtn(label(lang, "r_catalog"), "katalog"), rbtn(label(lang, "r_menu"), "uy")],
        [rbtn(label(lang, "r_admin"), "admin")],
    ])


def phone_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, keyboard=[
        [rbtn(label(lang, "b_phone"), "telefon", request_contact=True)],
        [rbtn(label(lang, "b_skip"), "orqaga")],
    ])


# ---------- Yuborish (premium rad etilsa oddiy emoji bilan qayta) ----------

def _rm(reply_markup):
    return reply_markup() if callable(reply_markup) else reply_markup


async def _deliver(bot: Bot, chat_id: int, text: str, kb, edit: Message | None, reply_markup):
    if edit is not None:
        try:
            return await edit.edit_text(text, reply_markup=kb, parse_mode=ParseMode.HTML)
        except TelegramBadRequest as err:
            s = str(err).lower()
            if "not modified" in s:
                return edit
            if "can't be edited" not in s and "no text" not in s and "not found" not in s:
                raise
    return await bot.send_message(chat_id, text, reply_markup=_rm(reply_markup) or kb, parse_mode=ParseMode.HTML)


async def with_fallback(send_once):
    """send_once() ni premium emoji bilan, Telegram rad etsa — oddiy emoji bilan chaqiradi."""
    used = premium["on"] and bool(emoji_ids)
    try:
        return await send_once()
    except TelegramBadRequest as err:
        if not used:
            raise
        premium["on"] = False
        try:
            msg = await send_once()
        finally:
            premium["on"] = True
        # oddiy emoji bilan oʻtdi — demak sabab premium emoji edi
        premium["fails"] += 1
        log.warning("Premium emoji rad etildi (%s). Xabar oddiy emoji bilan ketdi.", err)
        if premium["fails"] >= 3:
            premium["on"] = False
            log.warning("Premium emoji vaqtincha oʻchirildi. Qayta yoqish: /emoji_test")
        return msg


async def show(bot: Bot, chat_id: int, build, edit: Message | None = None, reply_markup=None):
    """build() -> (matn, tugmalar). edit berilsa, oʻsha xabarni tahrirlaydi.
    reply_markup — tayyor klaviatura yoki uni yasaydigan funksiya."""
    async def once():
        text, kb = build()
        return await _deliver(bot, chat_id, text, kb, edit, reply_markup)
    return await with_fallback(once)


async def say(bot: Bot, chat_id: int, lang: str, key: str, reply_markup=None, **kw):
    return await show(bot, chat_id, lambda: (tr(lang, key, **kw), None), reply_markup=reply_markup)


# ---------- Mijoz tomoni ----------
router = Router()


@router.message(CommandStart(), F.chat.type == ChatType.PRIVATE)
async def cmd_start(message: Message, bot: Bot):
    rec = remember_user(message)
    if "lang" not in rec:
        await show(bot, message.chat.id, v_lang)
        return
    await send_home(bot, message.chat.id, rec["lang"], message.from_user.first_name, photo=True)


async def send_home(bot: Bot, chat_id: int, lang: str, name: str, photo: bool = False):
    if photo and LOGO_ON_START and LOGO_FILE.exists():
        try:
            await with_fallback(lambda: bot.send_photo(
                chat_id, FSInputFile(LOGO_FILE), caption=tr(lang, "start_photo"),
                parse_mode=ParseMode.HTML, reply_markup=reply_kb(lang)))
        except TelegramBadRequest as err:
            log.warning("Logo yuborilmadi: %s", err)
    await show(bot, chat_id, lambda: v_menu(lang, name))


@router.message(Command("menu", "menyu"), F.chat.type == ChatType.PRIVATE)
async def cmd_menu(message: Message, bot: Bot):
    remember_user(message)
    await show(bot, message.chat.id, lambda: v_menu(user_lang(message.from_user.id), message.from_user.first_name))


@router.message(Command("katalog"), F.chat.type == ChatType.PRIVATE)
async def cmd_catalog(message: Message, bot: Bot):
    remember_user(message)
    await show(bot, message.chat.id, lambda: v_catalog(user_lang(message.from_user.id)))


@router.message(Command("narxlar"), F.chat.type == ChatType.PRIVATE)
async def cmd_prices(message: Message, bot: Bot):
    remember_user(message)
    await show(bot, message.chat.id, lambda: v_prices(user_lang(message.from_user.id)))


@router.message(Command("tolov"), F.chat.type == ChatType.PRIVATE)
async def cmd_pay(message: Message, bot: Bot):
    lang = user_lang(message.from_user.id)
    await show(bot, message.chat.id, lambda: v_simple(lang, "pay", pay=esc(pay_text(lang))))


@router.message(Command("til"), F.chat.type == ChatType.PRIVATE)
async def cmd_lang(message: Message, bot: Bot):
    await show(bot, message.chat.id, v_lang)


@router.message(Command("admin"), F.chat.type == ChatType.PRIVATE)
async def cmd_admin_prompt(message: Message, bot: Bot):
    lang = user_lang(message.from_user.id)
    await show(bot, message.chat.id, lambda: v_simple(lang, "admin_prompt"))


@router.message(Command("id"))
async def cmd_id(message: Message):
    await message.answer(f"ID: <code>{message.from_user.id}</code>\nChat ID: <code>{message.chat.id}</code>",
                         parse_mode=ParseMode.HTML)


@router.callback_query(F.data.startswith("lang:"))
async def cb_lang(cb: CallbackQuery, bot: Bot):
    lang = cb.data.split(":", 1)[1]
    first_time = "lang" not in users.get(str(cb.from_user.id), {})
    remember_user(cb, lang)
    await cb.answer()
    if first_time:
        try:
            await cb.message.delete()
        except TelegramBadRequest:
            pass
        await send_home(bot, cb.message.chat.id, lang, cb.from_user.first_name, photo=True)
    else:
        await say(bot, cb.message.chat.id, lang, "lang_set", reply_markup=lambda: reply_kb(lang))
        await show(bot, cb.message.chat.id, lambda: v_menu(lang, cb.from_user.first_name), edit=cb.message)


@router.callback_query(F.data.in_({"menu", "cat", "prices", "pay", "faq", "admin", "langs"}))
async def cb_nav(cb: CallbackQuery, bot: Bot):
    lang = user_lang(cb.from_user.id)
    builders = {
        "menu": lambda: v_menu(lang, cb.from_user.first_name),
        "cat": lambda: v_catalog(lang),
        "prices": lambda: v_prices(lang),
        "pay": lambda: v_simple(lang, "pay", pay=esc(pay_text(lang))),
        "faq": lambda: v_simple(lang, "faq", pay=esc(pay_text(lang))),
        "admin": lambda: v_simple(lang, "admin_prompt"),
        "langs": v_lang,
    }
    await cb.answer()
    await show(bot, cb.message.chat.id, builders[cb.data], edit=cb.message)


@router.callback_query(F.data.startswith("p:"))
async def cb_product(cb: CallbackQuery, bot: Bot):
    pid = cb.data[2:]
    lang = user_lang(cb.from_user.id)
    await cb.answer()
    if pid not in products:
        await show(bot, cb.message.chat.id, lambda: v_catalog(lang), edit=cb.message)
        return
    await show(bot, cb.message.chat.id, lambda: v_product(lang, pid), edit=cb.message)


def _parse_plan(data: str):
    _, pid, i = data.split(":")
    i = int(i)
    if pid not in products or not (0 <= i < len(products[pid].get("tariflar", []))):
        return None
    return pid, i


@router.callback_query(F.data.startswith("t:"))
async def cb_plan(cb: CallbackQuery, bot: Bot):
    lang = user_lang(cb.from_user.id)
    got = _parse_plan(cb.data)
    await cb.answer()
    if not got:
        await show(bot, cb.message.chat.id, lambda: v_catalog(lang), edit=cb.message)
        return
    await show(bot, cb.message.chat.id, lambda: v_confirm(lang, *got), edit=cb.message)


@router.callback_query(F.data.startswith("ok:"))
async def cb_confirm(cb: CallbackQuery, bot: Bot):
    lang = user_lang(cb.from_user.id)
    got = _parse_plan(cb.data)
    await cb.answer()
    if not got:
        await show(bot, cb.message.chat.id, lambda: v_catalog(lang), edit=cb.message)
        return
    pending[cb.from_user.id] = {"pid": got[0], "i": got[1]}
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    await say(bot, cb.message.chat.id, lang, "ask_phone", reply_markup=lambda: phone_kb(lang))


def new_order_id() -> int:
    if not ON_RENDER:
        return 1000 + len(orders) + 1
    # Render bepul tarifida disk har qayta ishga tushganda tozalanadi: raqam vaqtdan olinadi, takrorlanmaydi
    oid = (int(time.time()) // 10) % 900000 + 100000
    used = {o["id"] for o in orders}
    while oid in used:
        oid += 1
    return oid


async def finish_order(message: Message, bot: Bot, phone: str):
    uid = message.from_user.id
    lang = user_lang(uid)
    pend = pending.pop(uid, None)
    if not pend or pend["pid"] not in products:
        return
    p = products[pend["pid"]]
    t = p["tariflar"][pend["i"]]
    oid = new_order_id()
    order = {
        "id": oid, "user": uid, "name": message.from_user.full_name, "username": message.from_user.username or "",
        "phone": phone, "pid": pend["pid"], "product": p["nom"], "plan": t.get("uz"), "price": t.get("narx"),
        "dan": bool(t.get("dan")), "lang": lang, "status": "yangi", "time": int(time.time()),
    }
    orders.append(order)
    save_json(ORDERS_FILE, orders)
    await say(bot, message.chat.id, lang, "order_done", reply_markup=lambda: reply_kb(lang), oid=oid,
              icon=e(p.get("emoji", pend["pid"])), name=esc(prod_name(lang, p)), plan=esc(plan_name(lang, t)),
              price=esc(price_text(lang, t)), pay=esc(pay_text(lang)))
    await notify_admin_order(bot, order)


@router.message(F.chat.type == ChatType.PRIVATE, F.contact)
async def on_contact(message: Message, bot: Bot):
    if message.from_user.id in pending:
        await finish_order(message, bot, message.contact.phone_number)
    else:
        await relay_to_admin(message, bot)


def _plain_words(text: str) -> str:
    return re.sub(r"[^\w\s]", "", text or "").strip().lower()


def _is_label(text: str, key: str) -> bool:
    w = _plain_words(text)
    return any(w == _plain_words(label(lang, key)) or w == _plain_words(TEXTS[lang][key]) for lang in TEXTS)


# ---------- Admin tomoni ----------

STATUS = {
    "qabul": ("✅ Qabul qilindi", "st_accepted"),
    "tolov": ("💳 Toʻlov kutilmoqda", "st_waiting"),
    "bajarildi": ("🚀 Bajarildi", "st_done"),
    "bekor": ("❌ Bekor qilindi", "st_cancel"),
}


def order_admin_text(o: dict) -> str:
    plan = {"uz": o.get("plan"), "narx": o.get("price"), "dan": o.get("dan")}
    who = esc(o["name"]) + (f" (@{esc(o['username'])})" if o.get("username") else "")
    st = STATUS.get(o["status"], ("🆕 Yangi", ""))[0]
    return (
        f"{e('savat')} <b>Buyurtma #{o['id']}</b> — {st}\n\n"
        f"{e(o.get('pid', ''))} {esc(o['product'])} — {esc(o.get('plan') or '')}\n"
        f"{e('narx')} {esc(price_text('uz', plan))}\n"
        f"{e('admin')} {who}\n"
        f"{e('telefon')} {esc(o.get('phone') or '—')}\n"
        f"🆔 <code>{o['user']}</code> · til: {o.get('lang', 'uz')}\n\n"
        "Mijozga yozish uchun shu xabarga Reply qiling."
    )


def order_admin_kb(o: dict):
    return ikb([
        [btn("Qabul", "tasdiq", cb=f"s:{o['id']}:qabul"), btn("Toʻlov kutilmoqda", "tolov", cb=f"s:{o['id']}:tolov")],
        [btn("Bajarildi", "raketa", cb=f"s:{o['id']}:bajarildi", style="success"),
         btn("Bekor", "bekor", cb=f"s:{o['id']}:bekor", style="danger")],
    ])


def remember_relay(msg: Message | None, user_id: int):
    if msg:
        relay[f"{msg.chat.id}:{msg.message_id}"] = user_id
        if len(relay) > 5000:
            for k in list(relay)[:1000]:
                relay.pop(k, None)
        save_json(RELAY_FILE, relay)


async def notify_admin_order(bot: Bot, o: dict):
    if not ADMIN_CHAT_ID:
        log.warning("ADMIN_CHAT_ID/OWNER_ID yoʻq — buyurtma #%s faqat orders.json da", o["id"])
        return
    try:
        msg = await show(bot, ADMIN_CHAT_ID, lambda: (order_admin_text(o), order_admin_kb(o)))
        remember_relay(msg, o["user"])
    except Exception as err:
        log.warning("Adminga buyurtma yuborilmadi: %s", err)


@router.callback_query(F.data.startswith("s:"))
async def cb_status(cb: CallbackQuery, bot: Bot):
    if not is_admin(cb.from_user.id):
        await cb.answer("Faqat admin uchun", show_alert=True)
        return
    _, oid, st = cb.data.split(":")
    o = next((x for x in orders if str(x["id"]) == oid), None)
    if st not in STATUS:
        await cb.answer("Nomaʼlum holat", show_alert=True)
        return
    if not o:
        # server qayta ishga tushgan (Render): maʼlumot admin xabarining oʻzidan olinadi
        await status_from_message(cb, bot, oid, st)
        return
    if o["status"] == st:
        await cb.answer("Holat oʻzgarmadi")
        return
    o["status"] = st
    save_json(ORDERS_FILE, orders)
    await cb.answer(STATUS[st][0])
    await show(bot, cb.message.chat.id, lambda: (order_admin_text(o), order_admin_kb(o)), edit=cb.message)
    try:
        await say(bot, o["user"], o.get("lang", "uz"), STATUS[st][1], oid=o["id"])
    except (TelegramForbiddenError, TelegramBadRequest) as err:
        await bot.send_message(cb.message.chat.id, f"Mijozga xabar bormadi: {err}")


_UID_RE = re.compile(r"🆔\s*(\d+)")
_LANG_RE = re.compile(r"til:\s*(uz|ru)")


async def status_from_message(cb: CallbackQuery, bot: Bot, oid: str, st: str):
    src = cb.message.text or cb.message.caption or ""
    m = _UID_RE.search(src)
    if not m:
        await cb.answer("Buyurtma topilmadi", show_alert=True)
        return
    uid = int(m.group(1))
    lm = _LANG_RE.search(src)
    lang = lm.group(1) if lm else user_lang(uid)
    await cb.answer(STATUS[st][0])
    body = cb.message.html_text
    first, _, rest = body.partition("\n")
    first = re.sub(r"—.*$", f"— {STATUS[st][0]}", first)
    fake = {"id": int(oid)}
    try:
        await show(bot, cb.message.chat.id, lambda: (first + "\n" + rest, order_admin_kb(fake)), edit=cb.message)
    except TelegramBadRequest as err:
        log.warning("Admin xabari yangilanmadi: %s", err)
    try:
        await say(bot, uid, lang, STATUS[st][1], oid=oid)
    except (TelegramForbiddenError, TelegramBadRequest) as err:
        await bot.send_message(cb.message.chat.id, f"Mijozga xabar bormadi: {err}")


def _admin_chat_ok(message: Message) -> bool:
    return is_admin(message.from_user.id) and (message.chat.type == ChatType.PRIVATE or message.chat.id == ADMIN_CHAT_ID)


@router.message(Command("sozlash"), F.func(_admin_chat_ok))
async def cmd_setup(message: Message):
    setup.update(user=message.from_user.id, i=0)
    await ask_setup(message)


async def ask_setup(message: Message):
    i = setup["i"]
    if i >= len(EMOJI_LIST):
        setup.update(user=0, i=-1)
        await message.answer(f"Tayyor! Saqlangan premium emojilar: {len(emoji_ids)}. Koʻrish: /emoji_test")
        await send_emoji_env(message)
        return
    key, plain, name = EMOJI_LIST[i]
    have = " (hozir bor, almashtirish mumkin)" if key in emoji_ids else ""
    await message.answer(
        f"{i + 1}/{len(EMOJI_LIST)}. <b>{esc(name)}</b> uchun premium emojini yuboring{have}.\n"
        f"Oddiy varianti: {plain}\n\n/skip — oʻtkazib yuborish, /stop — tugatish",
        parse_mode=ParseMode.HTML,
    )


def custom_emojis_with_words(message: Message) -> list[tuple[str, str, str]]:
    """Xabardagi har bir premium emoji uchun: (oldidagi soʻz, id, emoji)."""
    text = message.text or message.caption or ""
    ents = message.entities or message.caption_entities or []
    raw = text.encode("utf-16-le")
    out, prev_end = [], 0
    for ent in ents:
        if ent.type != "custom_emoji":
            continue
        before = raw[prev_end * 2: ent.offset * 2].decode("utf-16-le", "ignore")
        alt = raw[ent.offset * 2: (ent.offset + ent.length) * 2].decode("utf-16-le", "ignore")
        words = re.findall(r"[A-Za-z_]+", before)
        out.append((words[-1].lower() if words else "", ent.custom_emoji_id, alt))
        prev_end = ent.offset + ent.length
    return out


def save_emoji(key: str, cid: str, alt: str):
    emoji_ids[key] = {"id": cid, "alt": alt}
    save_json(EMOJI_FILE, emoji_ids)


@router.message(Command("skip", "stop"), F.func(lambda m: setup["user"] and m.from_user.id == setup["user"]))
async def cmd_setup_ctrl(message: Message):
    if message.text.startswith("/stop"):
        setup["i"] = len(EMOJI_LIST)
    else:
        setup["i"] += 1
    await ask_setup(message)


@router.message(F.func(lambda m: setup["user"] and m.from_user and m.from_user.id == setup["user"]
                       and not (m.text or "").startswith("/")
                       and any(x.type == "custom_emoji" for x in (m.entities or []))))
async def on_setup_emoji(message: Message):
    found = custom_emojis_with_words(message)
    key = EMOJI_LIST[setup["i"]][0]
    _, cid, alt = found[0]
    save_emoji(key, cid, alt)
    premium.update(on=True, fails=0)
    await message.answer(f"Saqlandi: {EMOJI_NAMES[key]}")
    setup["i"] += 1
    await ask_setup(message)


@router.message(Command("emoji"), F.func(_admin_chat_ok))
async def cmd_emoji(message: Message, bot: Bot):
    found = custom_emojis_with_words(message)
    keys = set(PLAIN) | set(products)
    saved, unknown = [], []
    for word, cid, alt in found:
        if word in keys:
            save_emoji(word, cid, alt)
            saved.append(word)
        else:
            unknown.append(word or "?")
    if found:
        premium.update(on=True, fails=0)
        txt = f"Saqlandi: {', '.join(saved) or '—'}"
        if unknown:
            txt += f"\nNomaʼlum kalit: {', '.join(unknown)}. Kalitlar roʻyxati: /emoji"
        await message.answer(txt)
        return
    rows = [f"{e(k)} <code>{k}</code> — {esc(n)}{'' if k in emoji_ids else ' (oddiy)'}" for k, _, n in EMOJI_LIST]
    head = (f"Premium emojilar: {len(emoji_ids)}/{len(EMOJI_LIST)}. Holat: {'yoqilgan' if premium['on'] else 'oʻchirilgan'}\n"
            "Bittalab qoʻyish: <code>/emoji capcut</code> va yoniga premium emoji. Bir xabarda bir nechta ham boʻladi.\n"
            "Hammasini ketma-ket: /sozlash\n\n")
    await show(bot, message.chat.id, lambda: (head + "\n".join(rows), None))


async def send_emoji_env(message: Message):
    if not emoji_ids:
        return
    await message.answer(
        "Server (Render) qayta ishga tushganda emojilar yoʻqolmasligi uchun quyidagi qatorni "
        "Render → Environment ga qoʻshing (Key: EMOJI_IDS, Value: = dan keyingi qism). "
        "Kompyuterda boʻlsa, .env fayliga qoʻshing:\n\n"
        f"<code>{esc(emoji_env_line())}</code>",
        parse_mode=ParseMode.HTML,
    )


@router.message(Command("emoji_env"), F.func(_admin_chat_ok))
async def cmd_emoji_env(message: Message):
    if not emoji_ids:
        await message.answer("Hali premium emoji saqlanmagan. /sozlash bilan boshlang.")
        return
    await send_emoji_env(message)


@router.message(Command("emoji_tozala"), F.func(_admin_chat_ok))
async def cmd_emoji_clear(message: Message):
    emoji_ids.clear()
    save_json(EMOJI_FILE, emoji_ids)
    await message.answer("Premium emojilar oʻchirildi. Bot oddiy emojilar bilan ishlaydi.")


@router.message(Command("emoji_test"), F.func(_admin_chat_ok))
async def cmd_emoji_test(message: Message, bot: Bot):
    premium.update(on=True, fails=0)
    if not emoji_ids:
        await message.answer("Hali premium emoji saqlanmagan. /sozlash bilan boshlang.")
        return
    text = "Test: " + " ".join(e(k) for k in emoji_ids)
    kb = ikb([[btn("Ikonka testi", k, cb="menu") for k in list(emoji_ids)[:3]]])
    try:
        await bot.send_message(message.chat.id, text, reply_markup=kb, parse_mode=ParseMode.HTML)
        await message.answer("Premium emojilar ishlayapti ✅")
    except TelegramBadRequest as err:
        premium["on"] = False
        await message.answer(
            "Telegram premium emojini rad etdi: " + str(err) + "\n\n"
            "Bot egasining (BotFather'da botni ochgan akkaunt) Telegram Premium obunasi faolmi, tekshiring. "
            "Hozircha bot oddiy emojilar bilan ishlaydi."
        )


@router.message(Command("yangila"), F.func(_admin_chat_ok))
async def cmd_reload(message: Message):
    load_products()
    await message.answer(f"mahsulotlar.json qayta oʻqildi: {len(products)} ta xizmat.")


@router.message(Command("buyurtmalar"), F.func(_admin_chat_ok))
async def cmd_orders(message: Message, bot: Bot):
    if not orders:
        await message.answer("Hali buyurtma yoʻq.")
        return
    for o in orders[-10:]:
        msg = await show(bot, message.chat.id, lambda o=o: (order_admin_text(o), order_admin_kb(o)))
        remember_relay(msg, o["user"])


@router.message(Command("statistika"), F.func(_admin_chat_ok))
async def cmd_stats(message: Message):
    by = {}
    for o in orders:
        by[o["status"]] = by.get(o["status"], 0) + 1
    await message.answer(
        f"Foydalanuvchilar: {len(users)}\nBuyurtmalar: {len(orders)}\n"
        + "\n".join(f"  {k}: {v}" for k, v in by.items())
    )


# Admin mijoz xabariga Reply qilsa — javob mijozga
@router.message(F.reply_to_message, F.func(_admin_chat_ok))
async def on_admin_reply(message: Message, bot: Bot):
    key = f"{message.chat.id}:{message.reply_to_message.message_id}"
    uid = relay.get(key)
    if not uid:   # server qayta ishga tushgan boʻlsa — ID xabar matnidan olinadi
        m = _UID_RE.search(message.reply_to_message.text or message.reply_to_message.caption or "")
        uid = int(m.group(1)) if m else 0
    if not uid:
        await message.reply("Bu xabar kimdan ekanini topa olmadim. Mijozning 💬 sarlavha xabariga (ismi va 🆔 yozilgan) Reply qiling.")
        return
    lang = user_lang(uid)
    try:
        await say(bot, uid, lang, "admin_reply")
        await bot.copy_message(uid, message.chat.id, message.message_id)
        try:
            await message.react([ReactionTypeEmoji(emoji="👍")])
        except TelegramBadRequest:
            pass
    except (TelegramForbiddenError, TelegramBadRequest) as err:
        await message.reply(f"Yuborilmadi: {err}")


# ---------- Mijozning qolgan xabarlari ----------

@router.message(F.chat.type == ChatType.PRIVATE)
async def on_private(message: Message, bot: Bot):
    uid = message.from_user.id
    remember_user(message)
    lang = user_lang(uid)
    text = message.text or ""
    if uid in pending and _is_label(text, "b_skip"):
        await finish_order(message, bot, "")
        return
    if _is_label(text, "r_menu"):
        await show(bot, message.chat.id, lambda: v_menu(lang, message.from_user.first_name))
        return
    if _is_label(text, "r_catalog"):
        await show(bot, message.chat.id, lambda: v_catalog(lang))
        return
    if _is_label(text, "r_admin"):
        await show(bot, message.chat.id, lambda: v_simple(lang, "admin_prompt"))
        return
    if text.startswith("/"):
        await show(bot, message.chat.id, lambda: v_menu(lang, message.from_user.first_name))
        return
    if is_admin(uid):
        await message.answer("Siz adminsiz. Mijozga javob berish uchun uning xabariga Reply qiling. Buyruqlar: /emoji /sozlash /buyurtmalar")
        return
    await relay_to_admin(message, bot)


async def relay_to_admin(message: Message, bot: Bot):
    uid = message.from_user.id
    lang = user_lang(uid)
    if not ADMIN_CHAT_ID:
        return
    last = next((o for o in reversed(orders) if o["user"] == uid and o["status"] not in ("bajarildi", "bekor")), None)
    who = esc(message.from_user.full_name) + (f" (@{esc(message.from_user.username)})" if message.from_user.username else "")
    head = f"💬 <b>{who}</b> · 🆔 <code>{uid}</code> · {lang}"
    if last:
        head += f"\nOchiq buyurtma: #{last['id']} {esc(last['product'])} ({esc(last.get('plan') or '')})"
    head += "\nJavob berish: Reply"
    try:
        h = await bot.send_message(ADMIN_CHAT_ID, head, parse_mode=ParseMode.HTML)
        c = await bot.copy_message(ADMIN_CHAT_ID, message.chat.id, message.message_id, reply_to_message_id=h.message_id)
        remember_relay(h, uid)
        relay[f"{ADMIN_CHAT_ID}:{c.message_id}"] = uid
        save_json(RELAY_FILE, relay)
        await say(bot, message.chat.id, lang, "relayed")
    except Exception as err:
        log.warning("Adminga yuborilmadi: %s", err)


# ---------- Ishga tushirish ----------

async def set_profile(bot: Bot):
    cmds = {
        "uz": [("start", "Boshlash"), ("katalog", "Xizmatlar katalogi"), ("narxlar", "Narxlar"),
               ("tolov", "Toʻlov usullari"), ("admin", "Adminga yozish"), ("til", "Til / Язык")],
        "ru": [("start", "Начать"), ("katalog", "Каталог услуг"), ("narxlar", "Цены"),
               ("tolov", "Способы оплаты"), ("admin", "Написать админу"), ("til", "Til / Язык")],
    }
    about = {
        "uz": "ChatGPT, CapCut, Canva, Gemini va boshqa AI obunalarni tez va qulay xarid qiling. servisai.uz",
        "ru": "Быстро и удобно покупайте подписки ChatGPT, CapCut, Canva, Gemini и других AI. servisai.uz",
    }
    desc = {
        "uz": ("ServisAI | AI obunalar\n\nChatGPT Plus, CapCut PRO, Canva PRO, Gemini Pro, HeyGen, Flow Ultra, "
               "Telegram Premium va boshqa xizmatlar.\n\nToʻlov: Click, Payme, Uzcard, Humo.\n"
               "Kanal: t.me/servisai24 · Sayt: servisai.uz\n\n«Start» ni bosing."),
        "ru": ("ServisAI | AI подписки\n\nChatGPT Plus, CapCut PRO, Canva PRO, Gemini Pro, HeyGen, Flow Ultra, "
               "Telegram Premium и другие сервисы.\n\nОплата: Click, Payme, Uzcard, Humo.\n"
               "Канал: t.me/servisai24 · Сайт: servisai.uz\n\nНажмите «Start»."),
    }
    try:
        cur = await bot.get_my_short_description()
        if cur.short_description == uz_fix(about["uz"], "uz"):
            log.info("Bot profili oʻzgarmagan, qayta yozilmadi")
            return
        for lang, code in (("uz", None), ("ru", "ru")):
            await bot.set_my_commands([BotCommand(command=c, description=uz_fix(d, lang)) for c, d in cmds[lang]],
                                      scope=BotCommandScopeDefault(), language_code=code)
            await bot.set_my_short_description(uz_fix(about[lang], lang), language_code=code)
            await bot.set_my_description(uz_fix(desc[lang], lang), language_code=code)
        admin_cmds = [BotCommand(command=c, description=uz_fix(d, "uz")) for c, d in cmds["uz"]] + [
            BotCommand(command="sozlash", description="Premium emojilarni sozlash"),
            BotCommand(command="emoji", description="Premium emojilar roʻyxati"),
            BotCommand(command="emoji_test", description="Premium emojini tekshirish"),
            BotCommand(command="emoji_env", description="Emojilarni Render/.env uchun qator"),
            BotCommand(command="buyurtmalar", description="Oxirgi 10 buyurtma"),
            BotCommand(command="statistika", description="Statistika"),
            BotCommand(command="yangila", description="mahsulotlar.json ni qayta oʻqish"),
        ]
        for aid in ADMIN_IDS:
            try:
                await bot.set_my_commands(admin_cmds, scope=BotCommandScopeChat(chat_id=aid))
            except TelegramBadRequest:
                pass   # admin botga hali /start bosmagan
        log.info("Bot profili (tavsif, buyruqlar) yangilandi")
    except Exception as err:
        log.warning("Bot profilini yangilab boʻlmadi: %s", err)


async def on_startup(bot: Bot, dispatcher: Dispatcher):
    me = await bot.get_me()
    log.info("Bot: @%s", me.username)
    if SET_PROFILE:
        await set_profile(bot)
    if WEBHOOK_BASE:
        await bot.set_webhook(f"{WEBHOOK_BASE}{WEBHOOK_PATH}", secret_token=WEBHOOK_SECRET,
                              allowed_updates=dispatcher.resolve_used_update_types())
        log.info("Webhook: %s%s", WEBHOOK_BASE, WEBHOOK_PATH)
    else:
        await bot.delete_webhook(drop_pending_updates=False)   # polling uchun webhook olib tashlanadi


def build() -> tuple[Bot, Dispatcher]:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN yoʻq. Kompyuterda: .env fayliga yozing. Render'da: Environment boʻlimiga qoʻshing.")
    if not OWNER_ID:
        log.warning("OWNER_ID yoʻq: buyurtmalar adminga bormaydi. Botga /id yozib ID ni bilib oling.")
    load_products()
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    dp.startup.register(on_startup)
    return bot, dp


def run_webhook():
    from aiohttp import web
    from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

    bot, dp = build()
    app = web.Application()

    async def health(_request):
        return web.Response(text="ServisAI sotuv boti ishlayapti")

    app.router.add_get("/", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=WEBHOOK_SECRET).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    log.info("Webhook rejimi, port %s", PORT)
    web.run_app(app, host="0.0.0.0", port=PORT)


async def run_polling():
    bot, dp = build()
    log.info("Polling rejimi (kompyuter)")
    await dp.start_polling(bot)


if __name__ == "__main__":
    if WEBHOOK_BASE:
        run_webhook()
    else:
        asyncio.run(run_polling())
