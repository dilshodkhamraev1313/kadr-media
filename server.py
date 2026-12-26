#!/usr/bin/env python3
# ============================================================
#  Kadr Media Dashboard — Backend (Python standart kutubxona)
#  Hech qanday o'rnatish shart emas. Ishga tushirish:
#      python3 server.py
#  Keyin brauzerda oching:  http://localhost:3000
# ============================================================

import json
import html
import os
import sqlite3
import datetime
import threading
import re
import time
import urllib.request
import hashlib
import hmac
import secrets
import base64
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
DB_PATH = os.path.join(BASE_DIR, "kadr-media.db")
PORT = int(os.environ.get("PORT", 3000))

# Internetda (Render) DATABASE_URL beriladi → Postgres (Neon) ishlatiladi.
# Mahalliy kompyuterda esa SQLite fayli ishlatiladi (hech narsa o'rnatish shart emas).
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
IS_PG = DATABASE_URL.startswith("postgres")

# Telegram bildirishnoma (ixtiyoriy) — Render env'da TELEGRAM_BOT_TOKEN va
# TELEGRAM_CHAT_ID o'rnatilsa ishlaydi. O'rnatilmasa, jim turadi.
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
# Botga shaxsiy yozganda "CEO" deb aniqlanadigan yagona Telegram username —
# aniq shu kishidan kelgan xabar CEO'ning shaxsiy chat_id'ini yozib qo'yadi
# (aks holda istalgan begona botga yozib, o'zini "CEO" o'rniga qo'yib olishi
# mumkin edi).
CEO_TELEGRAM_USERNAME = "dilshodkhamraev"
# AI moliyachi — rasmdan (chek/karta skrini) summani o'qish. Kalit bo'lmasa jim (sanoq+math ishlaydi).
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
OPENAI_VISION_MODEL = os.environ.get("OPENAI_VISION_MODEL", "gpt-4o-mini").strip()
OPENAI_TRANSCRIBE_MODEL = "whisper-1"
CRM_TOPIC_ID = os.environ.get("CRM_TOPIC_ID", "8674").strip()  # Telegram "LID" topic

# Toshkent vaqti — O'zbekiston UTC+5, yozgi vaqt yo'q.
UZ_TZ = datetime.timezone(datetime.timedelta(hours=5))

STAGES = ["ssenariy", "syomka", "montaj", "tasdiq", "joylash"]
STATUSES = ["kutilmoqda", "jarayonda", "tayyor"]
STAGE_LABEL = {
    "ssenariy": "Ssenariy", "syomka": "Syomka", "montaj": "Montaj",
    "tasdiq": "Tasdiq", "joylash": "Joylash",
}

# Video turlari. Rahbar montaj biriktirayotganda turini tanlaydi.
VIDEO_TYPES = {
    "reels":     "Reels",
    "podcast":   "Podcast",
    "youtube":   "YouTube video",
    "ai_video":  "AI video",
    "ai_karusel": "AI karusel post",
    "claude_reels": "Claude reels montaj",
    "claude_podcast": "Claude podcast montaj",
    "oblojka":   "Obloshka",
}
# Muhammadyusuf (AI kreator) uchun belgilangan narxli turlar (lavozimga bog'liq emas).
# Lavozim (rank) ballari va 60 talik oylik hajm bonusiga HISOBLANMAYDI —
# aks holda arzon obloshkalar AI video narxini oshirib yuborardi.
FIXED_PRICE_VTYPES = {"claude_reels": 10000, "claude_podcast": 50000, "oblojka": 5000}
_NO_RANK_SQL = "('claude_reels','claude_podcast','oblojka')"
# Video darajalari va narxlari (so'm). Har daraja bitta turga tegishli.
# Qabul qilishda shu turga mos darajalardan biri tanlanadi — pul avtomatik hisoblanadi.
TIERS = {
    # Reels
    "oddiy":    {"label": "Oddiy Reels",     "price": 25000,  "type": "reels"},
    "standart": {"label": "Standart Reels",  "price": 35000,  "type": "reels"},
    "premium":  {"label": "Premium Reels",   "price": 50000,  "type": "reels"},
    # Podcast
    "podcast":  {"label": "Podcast",         "price": 200000, "type": "podcast"},
    # YouTube
    "yt_oddiy": {"label": "YouTube (oddiy)", "price": 25000,  "type": "youtube"},
    "yt_full":  {"label": "YouTube (to'liq)","price": 50000,  "type": "youtube"},
}

# Kadr Studio — syomka xonalari. To'lov har mijoz bilan alohida kelishilib,
# qo'lda kiritiladi (belgilangan soatlik narx yo'q).
STUDIO_ROOMS = {
    "white": {"label": "1-xona · White", "color": "#0A84FF"},
    "black": {"label": "2-xona · Black", "color": "#1C1C1E"},
}
# Kadr Studio: bron KIRITA oladiganlar (Dilshod + Gulmira). KO'RISH — barcha loyiha
# rahbarlari va CEO. Pul hisoboti faqat CEO'da.
STUDIO_EDIT_USERS = ("Dilshod Khamraev", "Gulmira")

# Taymlaps — Kadr Jarvis OS (mini PC, Frigate kamera) shu tokendan foydalanib
# tugagan bronlar ro'yxatini so'raydi va tayyor bo'lganini belgilaydi. Maxfiy
# kalit (parol o'rnida) — GEOFENCE_TOKENS bilan bir xil naqsh.
STUDIO_TIMELAPSE_TOKEN = "y30Lxb841om3YvQYehn5S0XzjuxSrUN2"

# Syomka turlari va OPERATORGA to'lanadigan pul (mijoz to'lovidan ALOHIDA).
# Bu Kadr Studio bronlarida ham, Kadr Media loyiha syomkalarida ham ishlatiladi.
SHOOT_TYPES = {"reels": "Reels", "podcast": "Podcast", "youtube": "YouTube video", "vebinar": "Vebinar", "tadbir": "Tadbir", "kadr_media": "Kadr Media (ichki)"}
OPERATOR_PAY = {"reels": 50000, "podcast": 100000, "youtube": 50000, "vebinar": 100000, "tadbir": 80000, "kadr_media": 50000}
# Vebinar operator puli 2026-11-02'dan 200 000 → 100 000 (CEO qarori). Shu sanadan oldingi
# (o'tgan) bron/syomkalar eski summada qoladi; undan keyingi barcha bronlar yangi stavkada.
VEBINAR_RATE_CHANGE_DATE = "2026-11-02"
# Operator syomka puli — SHAXSGA bog'liq override (shogird = past stavka).
# Bu yerda yo'q operator OPERATOR_PAY (to'liq stavka) oladi.
# Umid 2026-09-02'dan boshlab Samandar bilan bir xil (to'liq) stavkaga o'tkazildi
# (bu yerdan olib tashlandi) — eski (2026-09-02'dan oldingi) bron/syomkalar
# eski (yarim) stavkada qoladi, faqat yangilari to'liq stavkada hisoblanadi.
OPERATOR_RATES = {
    "Shodiya": {"reels": 25000, "podcast": 50000, "youtube": 25000, "vebinar": 100000, "tadbir": 40000, "kadr_media": 25000},  # zaxira operator (yarim)
}
# Studiodan TASHQARI (ofis/ko'cha) syomka — har video uchun operator puli.
# Video soni syomkadan keyin loyiha rahbari tomonidan kiritiladi.
EXTERNAL_VIDEO_PAY = 20000          # to'liq operator (Said)
EXTERNAL_VIDEO_PAY_TRAINEE = 10000  # shogird operator (OPERATOR_RATES da bo'lgan — Umid)

# ============================================================
#  OMBOR — rol qo'llanmalari (skelet). CEO/rahbar to'ldiradi.
#  [...] — to'ldiriladigan joy. Yangi xodim login qilsa — o'z roli qo'llanmasi ochiladi.
# ============================================================
DEFAULT_PLAYBOOKS = {
    "montajchi": {
        "title": "🎬 Montajchi qo'llanmasi",
        "sections": [
            {"h": "Vazifang", "b": "Sizga biriktirilgan videolarni sifatli va o'z vaqtida montaj qilish. [Bu yerga qo'shimcha yozing]"},
            {"h": "Ish jarayoni (qadamlar)", "b": "1) «Bugun» bo'limida sizga biriktirilgan videoni ko'ring.\n2) Material/Drive linkni oching.\n3) Montaj qiling.\n4) «✓ Montaj qildim» tugmasini bosing.\n5) Said sifat nazoratidan o'tkazadi — qaytarsa, izohga qarab tuzating."},
            {"h": "Sifat standartlari", "b": "• Format/o'lcham: [masalan reels 9:16, ...]\n• Subtitr: [o'zbekcha, shrift, joylashuvi]\n• Intro/outro: [brend elementlari]\n• Ovoz/musiqa: [balans, litsenziya]\n• [Boshqa standartlar]"},
            {"h": "Muddat qoidasi (muhim!)", "b": "• Reels: o'z vaqtida topshiring — KECHIKSA pul hisoblanmaydi.\n• Podkast/YouTube: kechiksa YARIM pul.\n• Muddat «Bugun»da 🔴 bilan ko'rinadi, 2 soat qolganda bot eslatadi."},
            {"h": "Dastur / jihoz", "b": "[Premiere Pro / CapCut / ... — qaysi dasturda ishlaymiz, presetlar qayerda]"},
            {"h": "Etalon (namuna) videolar", "b": "[Bizning standart videolarga havolalar / qayerdan ko'rish]"},
        ],
        "checklist": ["Qo'llanmani o'qidim", "3 ta etalon videoni ko'rdim", "Dastur/presetlarni o'rnatdim", "Bitta test montaj qilib berdim"],
    },
    "operator": {
        "title": "📹 Operator (syomka) qo'llanmasi",
        "sections": [
            {"h": "Vazifang", "b": "Loyiha syomkalarini sifatli olib berish. [Qo'shimcha]"},
            {"h": "Ish jarayoni", "b": "1) «Kadr Media» kalendaridan bugungi syomkangizni ko'ring.\n2) Jihozni tayyorlang, vaqtida boring.\n3) Syomka qiling.\n4) TASHQI (boshqa joy) syomka bo'lsa — necha video olganingizni loyiha rahbariga ayting (u tizimga kiritadi).\n5) Materialni [qayerga] yuklang."},
            {"h": "Syomka standartlari", "b": "• Kadr/kompozitsiya: [...]\n• Yorug'lik: [...]\n• Ovoz: [petlichka, ...]\n• [Boshqa]"},
            {"h": "Operator puli", "b": "• Studio (1/2-xona): har syomka 50 000.\n• Tashqi (ofis/ko'cha): HAR VIDEO 20 000 (shogird — 10 000).\n• Vaqt behuda ketmasin: mijoz (ssenariy+feys) tayyor bo'lsagina syomkaga chiqing."},
            {"h": "Jihoz", "b": "[Kamera, ob'ektiv, mikrofon, svet — ro'yxat va qayerda saqlanadi]"},
            {"h": "Etalon syomkalar", "b": "[Namuna ishlarga havolalar]"},
        ],
        "checklist": ["Qo'llanmani o'qidim", "Jihozni ko'rib chiqdim", "Etalon syomkalarni ko'rdim", "Bitta test syomka qildim"],
    },
    "smm": {
        "title": "📷 SMM / Joylash qo'llanmasi",
        "sections": [
            {"h": "Vazifang", "b": "Tayyor videolarni Instagram/boshqa platformalarga joylash. [Qo'shimcha]"},
            {"h": "Ish jarayoni", "b": "1) «Joylash» bo'limidan qabul qilingan videoni oling.\n2) Caption + hashtag yozing.\n3) [Vaqtida] joylang.\n4) «📷 Joyladim» tugmasini bosing + Instagram link qo'ying."},
            {"h": "Standartlar", "b": "• Joylash vaqti: [eng yaxshi soatlar]\n• Hashtag: [ro'yxat/shablon]\n• Caption uslubi: [ohang, emoji, CTA]\n• [Boshqa]"},
            {"h": "Etalon postlar", "b": "[Namuna postlarga havolalar]"},
        ],
        "checklist": ["Qo'llanmani o'qidim", "Hashtag/caption shablonini oldim", "Etalon postlarni ko'rdim", "Bitta test post joyladim"],
    },
    "lead": {
        "title": "▦ Loyiha rahbari qo'llanmasi",
        "sections": [
            {"h": "Vazifang", "b": "O'z loyihalaringizni boshidan oxirigacha boshqarish: mijoz, jamoa, muddat, sifat. [Qo'shimcha]"},
            {"h": "Loyiha jarayoni", "b": "Ssenariy → Syomka → Montaj → Tasdiq → Joylash. Har bosqichni «Loyihalar»da yuriting; kimga biriktirish sizda."},
            {"h": "Mijoz tayyorligi (muhim!)", "b": "Operatorni yuborishdan OLDIN: ssenariy 100% tayyor + feys/talant kelishilgan + vaqt belgilangan bo'lsin. Aks holda operator vaqti behuda ketadi."},
            {"h": "Nazorat", "b": "Har kuni «Nazorat markazi»ni oching: kechikkan/jim qolgan ishlaringizni ko'ring va harakatga keltiring. Loyiha muddati o'tsa — jarima (kuniga 10 000, fiksaning 20%igacha)."},
            {"h": "Video biriktirish", "b": "«Montaj»da video biriktiring/tahrirlang. Tashqi syomkadan keyin operatorning video sonini kiriting."},
            {"h": "Mijoz bilan muloqot", "b": "[Ohang, javob vaqti, hisobot berish tartibi]"},
        ],
        "checklist": ["Qo'llanmani o'qidim", "Loyihalarim va mas'ul jamoani ko'rdim", "Nazorat markazini tushundim", "Mijoz tayyorligi qoidasini bildim"],
    },
    "sales": {
        "title": "📞 Sotuv operatori qo'llanmasi",
        "sections": [
            {"h": "Vazifang", "b": "Yangi mijozlarni topish va Kadr Media/Kadr Studio xizmatlariga jalb qilish. [Bu yerga qo'shimcha yozing]"},
            {"h": "Ish jarayoni (qadamlar)", "b": "1) [Lidlar qayerdan kelyapti — reklama/tavsiya/sovuq qidiruv]\n2) Mijoz bilan bog'laning, ehtiyojini aniqlang.\n3) Taklif/narx tақdim eting.\n4) Kelishuv bo'lsa — CEO/koordinatorga xabar bering, loyiha/bron tizimga kiritiladi.\n5) [Keyingi kuzatuv (follow-up) qoidasi]"},
            {"h": "Komissiya", "b": "Komissiya (% sotuvdan) hali ishlab chiqilmoqda — CEO tasdiqlagach shu yerga yoziladi. Hozircha Fiksa + Intizom asosida ishlaysiz."},
            {"h": "Standartlar", "b": "• Muloqot ohangi: [...]\n• Javob berish vaqti: [...]\n• CRM/hisobot: [qayerga yozib boriladi]\n• [Boshqa]"},
            {"h": "Mahsulotlar/xizmatlar", "b": "[Kadr Media va Kadr Studio xizmatlari ro'yxati, narxlar — CEO to'ldiradi]"},
        ],
        "checklist": ["Qo'llanmani o'qidim", "Xizmatlar va narxlar ro'yxatini oldim", "CRM/hisobot tartibini bildim", "Birinchi mijoz bilan bog'landim"],
    },
    "scenarist": {
        "title": "✎ Ssenarist qo'llanmasi",
        "sections": [
            {"h": "Vazifang", "b": "Loyihalar uchun ssenariy yozish. [Qo'shimcha]"},
            {"h": "Ish jarayoni", "b": "1) Loyiha/mavzuni oling.\n2) Ssenariy yozing.\n3) Mijoz/rahbar tasdiqlagach — tizimga kiriting.\n4) Syomkaga tayyor holatga keltiring."},
            {"h": "Ssenariy standartlari", "b": "• Tuzilma: [ilgak — asosiy — CTA]\n• Uzunlik: [reels uchun ... soniya]\n• Til/ohang: [...]\n• [Boshqa]"},
            {"h": "Shablon va etalonlar", "b": "[Ssenariy shabloni / eng zo'r ssenariylar]"},
        ],
        "checklist": ["Qo'llanmani o'qidim", "Ssenariy shablonini oldim", "Etalon ssenariylarni ko'rdim", "Bitta test ssenariy yozdim"],
    },
}
# Kadr Media (ichki syomka) — studio TUSHUMIga pul hisoblanmaydi (faqat xona/vaqt band + operator puli)
STUDIO_NO_INCOME_TYPES = ("kadr_media",)
STUDIO_OPERATORS = ("Samandar", "Umid", "Shodiya")  # Shodiya ba'zida operatorlik qiladi (2026-10-03: saqlab qolindi)
# Sotuv operatorlari — CRM (lid) bo'limiga kirish huquqi. Kelajakda ko'payadi.
CRM_USERS = ("Gulro", "Hakima")   # 2026-11-17: Nodira o'rniga Gulro; 2026-12-08: Hakima — faqat Kadr Akademiya lidlari (CRM_USERS[0] = standart sotuvchi)
AKADEMIYA_LEAD_USER = "Hakima"   # Kadr Akademiya lidlari (sayt, bot, Meta forma) shu kishiga
LEAD_STAGES = {
    "yangi":      "🆕 Yangi",
    "boglanildi": "📞 Bog'lanildi",
    "qiziqdi":    "🔥 Qiziqdi",
    "taklif":     "📨 Taklif yuborildi",
    "mijoz":      "✅ Mijoz bo'ldi",
    "rad":        "❌ Rad etildi",
}
LEAD_SOURCES = {
    "reklama": "Instagram/Telegram reklama",
    "tavsiya": "Tavsiya",
    "sovuq":   "Sovuq qidiruv",
    "boshqa":  "Sayt/boshqa",
    "sayt":    "Premium sayt (target)",
    "akademiya": "Kadr Akademiya sayti",
    "kadr_studio": "Kadr Studio (Instagram forma)",
}

# Kelib tushgan pullar shaffofligi — kim qabul qildi + qanday usul.
INCOME_RECEIVERS = ("Dilshod Khamraev", "Gulmira")
INCOME_METHODS = ("naqt", "plastik")
METHOD_LABEL = {"naqt": "Naqt", "plastik": "Plastik"}

# Ssenaristlar va har tasdiqlangan ssenariy uchun haq (so'm).
# Ssenarist o'z kabinetidan tasdiqlangan ssenariyni kiritadi — pul avtomatik hisoblanadi.
SCENARIST_PAY = {"Xonzoda": 100000, "Hakima": 100000}   # Hakima — 2026-11-18, faqat ssenariy (donasiga 100 000)

# Umida SMM qiladigan loyihalar. SMM to'liq daromadi shu loyihalar bajarilishiga bog'liq
# (hammasi bajarilsa — to'liq; qismi bajarilsa — foizi). Umida oy davomida belgilaydi.
SMM_PROJECTS = ["Kadr studio"]  # Namuna mebel (o'zi joylaydi) va Arab tili (tugagan) chiqarildi — 1 faol mijoz

# Kadr Studio xarajatlari uchun tayyor nomlar (+ "Boshqa" izoh bilan).
STUDIO_EXPENSE_NAMES = [
    "Studio ijarasi", "WiFi", "Kommunalka", "Kunlik tushlik", "Suv",
    "Shirinliklar", "Kofe", "Shakar", "Quruq Sut", "Salfetka",
]

# --- Maosh (payroll) konfiguratsiyasi ---
DEFAULT_USD_RATE = 12000  # 1$ = 12 000 so'm (sozlamadan o'zgartiriladi)
LEADERSHIP_USD_FULL = 50  # loyiha to'liq (deadline o'tmagan) bo'lsa
LEADERSHIP_USD_HALF = 25  # deadline o'tib ketgan bo'lsa
STUDIO_CLIENT_BONUS = 50000  # Gulmiraga studio mijozidan syomkaga kelgani uchun (har bron)

# Kunlik sarhisob yopish majburiyati shu 4 kishida.
DAILY_CLOSE_USERS = ("Gulmira", "Xonzoda", "Shodiya", "Samandar", "Abdulloh", "Hakima")
# Kun yopilmagan ish kuni Fiksaga KIRMAYDI (ertangi reja/brif talabiga qo'shimcha). 2026-11-18: Abdulloh.
CLOSE_GATES_FIKSA = ("Abdulloh",)
WORKDAYS_PER_MONTH = 25  # intizom bo'linadigan ish kunlari (yakshanba dam)
STORIES_PROJECT_SOM = 1000000  # har biriktirilgan "Stories" loyihasi uchun OYLIK maksimal (so'm; /25 kun = kunlik ulush). 2026-12-12: $100 → 1 000 000 so'm

# Video arxiv mas'uli — syomka fayllarini hard/noutbukka joylab, yo'qotmasdan
# montajchilarga tarqatish. Kuniga belgilagan kun uchun FILE_ARCHIVE_DAILY_RATE
# so'm hisoblanadi (20 000 × ~25 ish kuni ≈ 500 000 so'm/oy).
FILE_ARCHIVE_USERS = ("Sardor",)
FILE_ARCHIVE_DAILY_RATE = 20000

# Kun yopish cheklisti — har kishi uchun tayyor vazifalar (loyihalarigacha).
# Dashboardda tahrirlanadi; bular faqat boshlang'ich (seed) qiymatlar.
DEFAULT_CHECKLIST = {
    "Samandar": [
        "Namuna Mebel — syomka/loyiha nazorati",
        "Nova School — loyiha nazorati",
        "Nodirbek (arab tili) — loyiha nazorati",
        "Sifat nazorati — montaj videolarni tekshirdim",
        "Bugungi syomkalar bajarildi",
    ],
    "Gulmira": [
        "Kadr Studio operatsion boshqaruv",
        "Bugungi studio bronlar nazorati",
        "1 reels tayyorlandi",
        "5 stories joylandi",
        "Umida-targetolog loyihasi nazorati",
    ],
    "Xonzoda": [
        "Kunlik koordinatsiya hisoboti (barcha loyihalar holati)",
        "Amarkets — ssenariy/nazorat",
        "Fidda kumush — ssenariy/nazorat",
        "Bugungi ssenariylar yozildi",
    ],
    "Abdulloh": [
        "Obloshkalar tayyorlandi (nechta, qaysi loyiha)",
        "Reels'lar joylandi + opisaniya yozildi",
        "Captions (subtitr) qo'yildi",
        "Persona retushi qilindi",
        "Montaj (CapCut/AI video) — agar bugun qilgan bo'lsa",
    ],
    "Hakima": [
        "Bugungi ssenariylar yozildi (nechta, qaysi loyiha)",
    ],
    "Umida": [
        "Stories joylandi",
        "SMM: persona / caption / oblojka / opisaniya",
        "Videolar Instagram'ga joylandi",
        "Ssenarist yordami (Xonzodaga)",
    ],
    "Shodiya": [
        "G'oyalar: bugun taklif qilingan g'oyalar (qaysi loyiha, nomi)",
        "Rad etilgan/qaytarilgan g'oyalarni qayta ishlash",
        "Loyiha strategiyasi / PR: nima ustida ishladi (kontent kalendar, referens, kollab)",
        "KADR MEDIA rahbarligi: loyiha holati va bosqichlar nazorati",
        "Montaj yoki operatorlik (agar bugun qilgan bo'lsa)",
    ],
}

# Kelish nazorati (intizom) — telegram kruzhok orqali. Telegram username → ism.
ATTENDANCE_USERS = ("Gulmira", "Xonzoda", "Umid", "Sardor", "Shodiya", "Samandar", "Nodira", "Xayrulloh", "Fazliddin",
                    "Muhammadyusuf", "Gulro", "Abdulloh", "Hakima")
TELEGRAM_ATTEND = {
    "baxt_mira": "Gulmira", "pilotflight6": "Xonzoda",
    "kartal_ck": "Umid", "sardor0526": "Sardor", "mxmdjnva8": "Shodiya",
    "pardaboyev_samandar": "Samandar", "nbyva_929": "Nodira",
    "uzbawr": "Xayrulloh", "fx4040": "Fazliddin", "raxmatjanov_m": "Muhammadyusuf", "musfira_25": "Gulro",
    "shuxrativicc": "Abdulloh", "hakima_anvarovna": "Hakima",
}
ON_TIME_LIMIT = "10:15"      # shu vaqtgacha kelsa — o'z vaqtida
INTIZOM_PER_DAY = 20000      # har o'z vaqtida kelgan ish kuni uchun

# GPS geofencing (pilot, 2026-09-24) — telefon studiya hududiga kirganda
# (iPhone "Shortcuts" avtomatlashtirish) avtomatik so'rov yuboradi, xuddi
# dumaloq video kabi _record_attendance()ni chaqiradi. Token — shaxsni
# aniqlovchi maxfiy kalit (parol o'rnida), URL'da yuriladi. Hozircha
# dumaloq video BILAN PARALLEL ishlaydi (_record_attendance kuning
# birinchi chaqiruvini saqlaydi — ikkalasidan qaysi biri birinchi kelsa
# o'sha hisoblanadi), sinov muvaffaqiyatli bo'lsa keyin video olib tashlanadi.
VIDEO_CHECKIN_ENABLED = False  # 2026-09-24: WiFi-geofence pilot davrida vaqtincha
# o'chirilgan — dumaloq video endi "ishga keldi" deb belgilamaydi (ko'chadan
# turib video tashlab firibgarlik qilishning oldini olish uchun). Qayta
# yoqish uchun shunchaki True qilib qo'yish kifoya.
# 2026-09-28: Murodning Android'ida WiFi-avtomatlashtiruv ishonchli ishlamagani
# uchun, FAQAT unga dumaloq video hali ham "keldi" deb hisoblanadi (boshqalarga
# tegishli emas — ular hali ham faqat WiFi orqali belgilanadi).
# 2026-10-10: shu qoida Fazliddin (Android) uchun — dumaloq video bilan keldi deb belgilanadi.
# 2026-11-03: Muhammadyusuf ham Android — dumaloq video bilan keldi deb belgilanadi.
# 2026-12-26: Muhammadyusuf ketdi, Hakima onlaynga o'tdi — ikkalasi ro'yxatdan olindi.
VIDEO_CHECKIN_EXEMPT = ("Fazliddin", "Gulro", "Abdulloh")   # Gulro (@musfira_25) ham Android
GEOFENCE_TOKENS = {
    "xM8uvINfcyixJ8BXBwNuTeXq": "Dilshod Khamraev",  # pilot/sinov uchun
    "aNQSgSVZPXJjnFs0Mfj4EGFh": "Gulmira",
    "nosFInw2Mx87PiXdv6d3xtHj": "Xonzoda",
    "pNSIhjvSbKZzzeloU4dVEecf": "Umid",
    "w4JKobkuOcmvZqWZL5zJmij-": "Sardor",
    "YSvOOe6Rsbl_5Mq61SkrimF-": "Shodiya",
    "F3441WHP4AJ8REXQoVhoLL2C": "Samandar",
    "Y0s0M8Bu9qJc4DrFNXmSRbdQ": "Nodira",
    "eAIZP-tE3CmbMzN_cDTm8RlJ": "Xayrulloh",  # iPhone, 2026-10-01'dan boshlab
}

# Xodim OYNING O'RTASIDA tizimga qo'shilsa (masalan yangi ishga olingan/rol
# almashgan), undan OLDINGI kunlar "kelmagan/yopmagan" deb hisoblanmasin —
# aks holda Fiksa/Intizom/kun-yopish KPI adolatsiz ravishda nolga tushib qoladi
# (tizimda umuman bo'lmagan kunlar "missed" deb sanaladi). Bu kunlar hisobdan
# butunlay chiqadi (na foyda, na zarar) — xuddi otpusk kabi.
JOIN_DATE = {
    "Samandar": "2026-08-25",  # Saidning o'rniga shu sanada qo'shildi
    "Nodira": "2026-09-11",    # ATTENDANCE_USERS'ga shu sanada qo'shildi (tizim shu kundan kuzata boshladi)
    "Xayrulloh": "2026-10-01",  # yangi ishga olindi
    "Fazliddin": "2026-10-06",  # yangi ishga olindi (Xayrulloh bilan bir xil sharoit)
    "Muhammadyusuf": "2026-11-03",  # Fiksa/Intizom tizimiga shu sanadan o'tdi
    "Gulro": "2026-11-17",     # Nodira o'rniga yangi sotuv operatori
    "Abdulloh": "2026-11-18",  # yangi SMM mutaxassis
    "Hakima": "2026-11-18",    # yangi ssenarist
}
# Maosh (SALARY) tizimiga o'tgan oy: undan OLDINGI oylar dona-hisobda (piece-rate) qoladi
# — arxivlangan oktabr o'zgarmasligi uchun.
SALARY_START = {"Muhammadyusuf": "2026-11"}
# Fiksa o'zgargan xodimlar: {ism: (yangi stavka boshlangan oy, ESKI stavka)} — undan oldingi
# oylar (arxiv, o'tgan oy maoshi) eski stavkada hisoblanadi. Shodiya: 500k → 1 mln (2026-11 dan).
FIKSA_CHANGE = {"Shodiya": ("2026-11", 500000)}


def _fiksa_for(name, ym, default):
    ch = FIKSA_CHANGE.get(name)
    return ch[1] if ch and ym < ch[0] else default


def _salaried(name, ym):
    """Xodim shu oy uchun SALARY (fiksa+...) tizimidami (yoki dona-hisobdami)."""
    return name in SALARY and not (SALARY_START.get(name) and ym < SALARY_START[name])


# Ishdan ketgan xodimlar: shu sanagacha (shu kun ham) hisoblanadi, undan keyingi kunlar uchun
# Fiksa/Intizom/jarima/eslatma yo'q. Oldingi oylar (to'lanmagan maosh) o'z holicha qoladi.
LEFT_DATE = {"Nodira": "2026-09-30", "Muhammadyusuf": "2026-11-30"}   # Muhammadyusuf — dekabrda ishlamagan
# Onlayn ishlashga o'tganlar: {ism: ofisda hisoblangan oxirgi kun}. Keyingi kunlar uchun davomat
# (dumaloq video), davomat jarimasi va eslatma yo'q; keyingi oylardan Fiksa/Intizom ham yo'q.
OFFICE_END = {"Hakima": "2026-12-15"}

# CEO tasdiqlagan, lekin dumaloq video/WiFi orqali belgilanmagan kelgan kunlar (bir martalik,
# idempotent — har serverda faqat YO'Q kunlar yoziladi). Manba: 'ceo'.
ATTENDANCE_BACKFILL = {
    # Fazliddin kabineti 2026-10-06 da ochilgan, har kuni kelgan, lekin Android'da dumaloq video tashlanmagan
    "Fazliddin": ["2026-10-06", "2026-10-07", "2026-10-08", "2026-10-09", "2026-10-10"],
}
# Tizim ishlamay turgan kunda (baza kvotasi tugagan, 2026-10-28) vaqtida kelganlar — CEO tasdiqlagan,
# "vaqtida keldi" (on_time=1) deb yoziladi. Faqat YO'Q kunlar yoziladi (idempotent).
ATTENDANCE_ONTIME_BACKFILL = {
    "Samandar": ["2026-10-28"],
    "Sardor": ["2026-10-28"],
    "Gulmira": ["2026-10-28"],
}
# CEO qarori bilan Fiksaga QAYTA YOZILGAN ish kunlari (kelmagan yoki brif yozilmagani uchun hisobga kirmagan).
# Faqat Fiksaga ta'sir qiladi; davomat tarixi o'zgarmaydi. Kun allaqachon hisoblangan bo'lsa, ikki marta sanalmaydi.
# 2026-11-30: Shodiya — noyabrning hisoblanmagan hamma kunlari (30.11 brifi kechiksa ham).
FIKSA_RESTORE = {
    "Shodiya": ("2026-11-03", "2026-11-04", "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12",
                "2026-11-13", "2026-11-17", "2026-11-18", "2026-11-27", "2026-11-30"),
}
# Brif (ertangi reja) talabi shu sanagacha (shu kun ham) qo'llanmaydi — yangi xodim tizimni bilmagan davr.
BRIEF_GRACE_UNTIL = {"Fazliddin": "2026-10-09",
                     "Hakima": "2026-12-12"}   # Hakima: brif 13-dekabrdan majburiy (oldingi kunlar hisobga olinmaydi)
# Brif (ertangi reja) umuman talab qilinmaydigan xodimlar. Hakima 2026-11-18 dan 2026-12-12 gacha shu ro'yxatda edi,
# CEO qarori bilan brif unga ham majburiy qilindi (13-dekabrdan; BRIEF_GRACE_UNTIL).
BRIEF_EXEMPT = ()


def _backfill_attendance(conn):
    for person, dates in ATTENDANCE_BACKFILL.items():
        for d in dates:
            if conn.execute("SELECT 1 FROM attendance WHERE person=? AND adate=?", (person, d)).fetchone():
                continue
            # on_time=0: kun yarmidan keladigan xodim (LATE_SCHEDULE_EXEMPT) — kech-jarima yo'q, Intizom ham yo'q
            conn.execute("INSERT INTO attendance (person, adate, checkin_time, on_time, source) VALUES (?,?,?,?,?)",
                         (person, d, "", 0, "ceo"))
            log_audit(conn, "Tizim", "davomat qo'lda tasdiqlandi (CEO)", f"{person} · {d}")
    for person, dates in ATTENDANCE_ONTIME_BACKFILL.items():
        for d in dates:
            if conn.execute("SELECT 1 FROM attendance WHERE person=? AND adate=?", (person, d)).fetchone():
                continue
            conn.execute("INSERT INTO attendance (person, adate, checkin_time, on_time, source) VALUES (?,?,?,?,?)",
                         (person, d, "", 1, "ceo"))
            log_audit(conn, "Tizim", "davomat qo'lda tasdiqlandi (CEO, vaqtida)", f"{person} · {d}")
    # Avval on_time=1 bilan yozilgan qo'lda tasdiqlangan yozuvlarni to'g'rilash (bir martalik, idempotent)
    for person, dates in ATTENDANCE_BACKFILL.items():
        for d in dates:
            conn.execute("UPDATE attendance SET on_time=0 WHERE person=? AND adate=? AND source='ceo' AND on_time=1", (person, d))


def _effective_month_end(name, today):
    """Davomat hisobi tugaydigan kun: bugun yoki (ishdan ketgan / onlaynga o'tgan bo'lsa) o'sha sana."""
    for ld in (LEFT_DATE.get(name), OFFICE_END.get(name)):
        if ld:
            today = min(today, datetime.date.fromisoformat(ld))
    return today


def _attendance_roster(today=None):
    """Hozir ishlayotgan (ketmagan) davomat xodimlari — eslatma/ogohlantirishlar uchun."""
    t = (today or uz_today()).isoformat()
    return [n for n in ATTENDANCE_USERS if not (LEFT_DATE.get(n) and LEFT_DATE[n] < t)]


def _office_roster(today=None):
    """Ofisga keladigan xodimlar (onlaynga o'tganlarsiz) — davomat ogohlantirishi va jadvali uchun.
    Ertangi reja eslatmasi esa _attendance_roster bo'yicha (onlayndagilarga ham)."""
    t = (today or uz_today()).isoformat()
    return [n for n in _attendance_roster(today) if not (OFFICE_END.get(n) and OFFICE_END[n] < t)]


def _effective_month_start(name, today):
    """Oy boshi — yoki xodim shu oyning o'rtasida qo'shilgan bo'lsa, o'sha kun."""
    first = datetime.date(today.year, today.month, 1)
    jd = JOIN_DATE.get(name)
    if jd:
        try:
            j = datetime.date.fromisoformat(jd)
            if j.year == today.year and j.month == today.month and j > first:
                return j
        except ValueError:
            pass
    return first
INTIZOM_FULL = 500000        # to'liq intizom (25 kun × 20 000)

# Kechikish jarimasi (maoshdan) — Nazorat markazi signallaridan avtomatik.
# Montaj kechikishi bu yerga KIRMAYDI (u allaqachon 0/yarim pul bilan jazolangan).
LATE_PROJECT_PER_DAY = 10000  # rahbar loyihasi deadline'dan o'tgan har kun uchun
LATE_QC_PER_DAY = 10000       # Said sifat nazoratini kechiktirgan har kun (1 kun muhlatdan keyin)
QC_GRACE_DAYS = 1             # montaj qilingandan keyin sifat nazorati uchun muhlat
PENALTY_CAP_PCT = 0.20        # jarima fiksaning shu ulushidan oshmasin (maoshni vayron qilmaslik)

# Pace-asosli jarima: loyiha reja (plan) bo'yicha oy davomida QANDAY SUR'ATDA
# borishi kerakligini kuzatadi (masalan 15 video/oy = kuniga ~0.6). Yagona
# deadline'dan farqli, bu oy oxirini kutmasdan, ORTDA QOLISHNI DARHOL ko'radi.
PACE_PENALTY_PER_UNIT = 30000  # reja sur'atidan ortda qolgan har video uchun (2026-10-28: 20 000 → 30 000)
PACE_GRACE_UNITS = 2           # shuncha videogacha ortda qolish jarimasiz
PACE_START_DATE = "2026-09-02"  # bu jarima shu sanadan boshlab qo'llaniladi (retroaktiv emas)

# Ssenariy uchun ALOHIDA qat'iy chegara (sur'at emas — aniq sana): shu oyning
# 10-sanasigacha o'sha oy uchun rejalashtirilgan ssenariylar TO'LIQ tayyor
# bo'lishi kerak (self_script=true loyihalarda qo'llanilmaydi — mijoz o'zi
# beradi). O'tib ketsa, HAR KUN uchun — rahbar VA ssenaristning IKKALASIGA
# ALOHIDA (bo'lib emas, ikkalasiga to'liq) jarima yoziladi.
SSENARIY_DEADLINE_DAY = 10
SSENARIY_PENALTY_PER_DAY = 10000
SSENARIY_DEADLINE_START = "2026-09-01"  # bu qoida shu oydan boshlab qo'llaniladi

# Davomat (check-in) intizomi — kechikish jarimasi, mukammal davomat bonusi, otpusk.
LATENESS_FREE_LIMIT = 3           # oyda shuncha marta kechikish jarimasiz
LATENESS_PENALTY_PER_DAY = 20000  # 4-martadan boshlab har kechikkan kun uchun qo'shimcha jarima
# Institut o'qishi/individual jadval sababli standart ON_TIME_LIMIT'dan doim
# kech keladigan (CEO tomonidan tasdiqlangan normal jadval) xodimlar — ular
# uchun "kech kelish" kechikish jarimasiga kirmaydi (faqat Intizom yo'q,
# dumaloq video Fiksa uchun ishlatiladi), lekin umuman kelmagan kunlar
# baribir jarima limitiga kiradi. Murod, Xayrulloh — kun yarmidan (taxminan
# tushdan keyin) keladi.
LATE_SCHEDULE_EXEMPT = ("Xonzoda", "Shodiya", "Xayrulloh", "Fazliddin", "Abdulloh")
PERFECT_ATTENDANCE_BONUS = 500000  # butun oy (yakshanbadan tashqari) 100% vaqtida kelsa bonus
OTPUSK_DAYS = 2                   # bir martalik otpusk davomiyligi (kun)
OTPUSK_COOLDOWN_MONTHS = 1        # otpuskdan otpuskgacha eng kam oraliq (har oyda 1 marta)
INACTIVITY_DAYS = 3               # shuncha kun harakatsiz loyiha "stale" deb belgilanadi

# Har xodim rahbarlik qiladigan loyihalar (nomi projects jadvalidagi bilan mos).
# Samandar Saidning o'rniga shu 3 loyihaga rahbar bo'ldi (rahbarlik puli har
# loyihaning o'z "lead_usd" maydonidan olinadi: Nodirbek/Namuna=$50, Nova=$30).
LEADERSHIP = {
    "Xonzoda": ["Amarkets (Bekzod Treding)", "Fidda kumush taqinchoqlar"],
    "Gulmira": ["Umida-targetolog", "Kadr studio"],
    "Shodiya": ["Estetik Korreya Mastura"],
    "Samandar": ["Namuna mebel", "Nova school", "Nodirbek Primqulov (arab tili)"],
}

# Har xodim maoshi tarkibi:
#  som  — to'g'ridan-to'g'ri so'mda (fiksa, intizom)
#  usd  — dollarda (kursda so'mga aylanadi)
#  flags — dinamik qismlar: lead(rahbarlik), operator, scenarist, montaj, studio_bonus
SALARY = {
    "Dilshod Khamraev": {"title": "CEO", "som": {"CEO maosh": 16000000}},
    "Gulmira": {"title": "Kadr Studio rahbari",
                "som": {"Fiksa": 2000000, "Intizom": 500000, "Operatsion boshqaruv": 500000},
                "lead": True, "close_link": "Operatsion boshqaruv", "kassa_penalty": True,
                "backstage_penalty": True, "planyorka_penalty": True},
    # Institut o'qishi boshlangani uchun kunning yarmida (~14:00) keladi —
    # Intizom (kelish vaqtiga bog'liq) olib tashlandi, faqat Fiksa qoladi.
    "Xonzoda": {"title": "Ssenarist + koordinator", "som": {"Fiksa": 2000000},
                "usd": {"Koordinatorlik": 100}, "lead": True, "scenarist": True,
                "close_link": "Koordinatorlik"},
    "Samandar": {"title": "Operator + loyiha rahbari", "som": {"Fiksa": 2000000, "Intizom": 500000},
                 "usd": {"Sifat nazorati": 100}, "lead": True, "operator": True,
                 "close_link": "Sifat nazorati"},
    "Sardor": {"title": "Montajchi + Video arxiv mas'uli", "som": {"Fiksa": 500000, "Intizom": 500000},
               "montaj": True, "file_archive_daily": FILE_ARCHIVE_DAILY_RATE},
    "Umid": {"title": "Montajchi + operator + loyiha rahbari", "som": {"Fiksa": 500000, "Intizom": 500000},
             "montaj": True, "operator": True, "lead": True},
    # Institut o'qishi boshlangani uchun kunning yarmida (~14:00) keladi —
    # Intizom (kelish vaqtiga bog'liq) olib tashlandi, faqat Fiksa qoladi.
    # 2026-10-03: Shodiya SMM/Stories'dan chiqarildi — asosiy ish KREATIV STRATEG
    # (CREATIVE_PROJECTS bo'yicha, qabul qilingan g'oyalarga qarab to'lanadi).
    # KADR MEDIA rahbarligi, kun yopish, ba'zida montaj va operatorlik qoladi.
    "Shodiya": {"title": "Kreativ strateg + montajchi + operator", "som": {"Fiksa": 1000000},
                "lead": True, "montaj": True, "operator": True, "creative_strategist": True,
                "stories_projects_usd": True},   # 2026-12-23: Negina Zufarova stories'i Hakimadan o'tdi
    # Sotuv operatori — komissiya (% sotuvdan) hali kelishilmagan, keyin qo'shiladi.
    "Nodira": {"title": "Sotuv operatori", "som": {"Fiksa": 1000000, "Intizom": 500000}},
    # Gulro (2026-11-17, Nodira o'rniga): Fiksa 1 mln + Intizom 500k (+ mukammal davomat 500k) + sotuvdan % (keyin aniqlanadi)
    "Gulro": {"title": "Sotuv operatori", "som": {"Fiksa": 1000000, "Intizom": 500000}},
    # Kun yarmidan keladi — ATTENDANCE_USERS'da (Fiksa kunlik hisoblansin
    # uchun) va LATE_SCHEDULE_EXEMPT'da (kech kelishi jarima keltirmasin
    # uchun). Intizom yo'q — faqat Fiksa (kunlik) + montaj puli.
    # Murod: 2026-10-06 dan online ishlaydi, fiksa yo'q — Oygul kabi faqat montaj puli (piece-rate)
    "Xayrulloh": {"title": "Montajchi", "som": {"Fiksa": 500000}, "montaj": True},
    "Fazliddin": {"title": "Montajchi", "som": {"Fiksa": 500000}, "montaj": True},   # Xayrulloh bilan bir xil
    # AI kreator (2026-11-03 dan): Fiksa + Intizom (+ mukammal davomat bonusi umumiy qoida)
    # + dona-hisobdagi montaj puli (AI video, Claude reels/podcast, obloshka). Android — dumaloq video.
    # SMM mutaxassis (2026-11-18): obloshka, reels joylash, opisaniya, captions, persona retushi — Fiksa ichida.
    # Dona-hisobda: obloshka 5k (belgilangan), AI video va oddiy (CapCut) montaj — reels turi, 25k dan (lavozim bo'yicha, Sardor/Fazliddin kabi).
    # Intizom yo'q — abetdan keyin keladi (kech qolish jarimasi yo'q, Xonzoda/Shodiya kabi).
    # Ssenarist (2026-11-18): faqat ssenariy yozadi — donasiga 100 000 (SCENARIST_PAY) + Fiksa + Intizom (+ mukammal davomat 500k).
    # 2026-12-12: Stories-maker ham — CEO biriktirgan har «Stories: loyiha» uchun oyiga 1 000 000 so'm (kunlik ulush bilan, kun yopishdagi belgiga qarab).
    "Hakima": {"title": "Ssenarist (onlayn)", "som": {"Fiksa": 1000000, "Intizom": 500000}, "scenarist": True,
               "stories_projects_usd": True},
    "Abdulloh": {"title": "SMM mutaxassis + montajchi", "som": {"Fiksa": 1000000}, "montaj": True},
    "Muhammadyusuf": {"title": "AI kreator + Claude montajchi", "som": {"Fiksa": 500000, "Intizom": 500000},
                      "montaj": True},
}

# Rol='lead' bo'lsa ham montaj qiladigan rahbarlar (Shodiya): montajchi ro'yxatiga
# (video biriktirish, reyting, Bugun, pay) SALARY montaj+lead bayrog'i orqali qo'shiladi.
MONTAJ_LEADS = tuple(n for n, c in SALARY.items() if c.get("montaj") and c.get("lead"))


# role='editor' bo'lsa-da MONTAJ QILMAYDIGAN xodimlar (faqat ssenarist) — montajchilar ro'yxatiga, video
# biriktirishga va montajchi qo'llanmasiga kirmaydi.
NON_MONTAJ_EDITORS = ("Hakima",)


def is_montajchi_name(name, role=None):
    """Montajchi (video biriktiriladigan): role='editor' yoki montaj qiluvchi rahbar."""
    return (role == "editor" and name not in NON_MONTAJ_EDITORS) or name in MONTAJ_LEADS


def _montajchi_where():
    """users jadvalidan montajchilarni tanlash uchun WHERE (role='editor' + montaj-rahbarlar)."""
    nm = ",".join(["?"] * len(NON_MONTAJ_EDITORS))
    base = "role='editor' AND name NOT IN (%s)" % nm
    if MONTAJ_LEADS:
        ph = ",".join(["?"] * len(MONTAJ_LEADS))
        return "((%s) OR name IN (%s))" % (base, ph), list(NON_MONTAJ_EDITORS) + list(MONTAJ_LEADS)
    return "(%s)" % base, list(NON_MONTAJ_EDITORS)

# Montajyor lavozimlari (o'yin rank tizimi). Har lavozimga o'tish uchun
# RANK_STEP ta muvaffaqiyatli qabul qilingan video kerak.
RANK_STEP = 100
RANKS = [
    {"key": "junior",  "label": "Junior",  "icon": "🥉"},
    {"key": "pro",     "label": "Pro",     "icon": "🥈"},
    {"key": "elite",   "label": "Elite",   "icon": "🥇"},
    {"key": "master",  "label": "Master",  "icon": "💎"},
    {"key": "legenda", "label": "Legenda", "icon": "👑"},
    {"key": "titan",   "label": "Titan",   "icon": "🔱"},
]
# Lavozim + video turi bo'yicha montajyor haqi (so'm). Pul shu jadval bo'yicha
# avtomatik hisoblanadi — montajyor lavozimi qancha baland bo'lsa, haqi shuncha ko'p.
RANK_PRICES = {
    "junior":  {"reels": 25000, "podcast": 200000, "youtube": 25000, "ai_video": 25000, "ai_karusel": 25000},
    "pro":     {"reels": 35000, "podcast": 250000, "youtube": 35000, "ai_video": 35000, "ai_karusel": 35000},
    "elite":   {"reels": 50000, "podcast": 300000, "youtube": 50000, "ai_video": 50000, "ai_karusel": 50000},
    "master":  {"reels": 60000, "podcast": 350000, "youtube": 60000, "ai_video": 60000, "ai_karusel": 60000},
    "legenda": {"reels": 70000, "podcast": 400000, "youtube": 70000, "ai_video": 70000, "ai_karusel": 70000},
    "titan":   {"reels": 80000, "podcast": 450000, "youtube": 80000, "ai_video": 80000, "ai_karusel": 80000},
}
for _rk in RANK_PRICES.values():
    _rk.update(FIXED_PRICE_VTYPES)


# Ba'zi montajyorlar yuqori lavozimdan boshlanadi — qabul soniga qo'shiladigan bonus.
# Oygul Elite lavozimidan boshlanib hisoblanadi (2 lavozim = 2×RANK_STEP qabul).
# Xayrulloh — yangi qabul qilingan, lekin tajribasi uchun Pro'dan boshlanadi.
EDITOR_RANK_BASE = {"Oygul": 2 * RANK_STEP, "Xayrulloh": 1 * RANK_STEP}   # Fazliddin — Junior (0 dan)


def eff_count(name, accepted):
    """Lavozim hisobida ishlatiladigan samarali qabul soni (bazaviy bonus bilan)."""
    return int(accepted or 0) + EDITOR_RANK_BASE.get(name, 0)


# Montaj deadline (biriktirilgandan qabulgacha). Kechiksa: reels — pul yo'q, podcast/youtube — yarim.
DEADLINE_HOURS = {"reels": 24, "podcast": 48, "youtube": 48, "ai_video": 48, "ai_karusel": 48,
                  "claude_reels": 24, "claude_podcast": 48, "oblojka": 24}
REELS_PER_DAY = 3  # montajchiga kuniga nechta reels deadline (24 soatlik) qo'yiladi

# Kunlik 2 ta reels normasi (2026-09-29'dan) — barcha montajchilar (rahbar-
# montajchilar ham) uchun, yakshanbadan tashqari har kuni. Agar o'sha kuni
# muddati (due_at) kelgan reels 2 tadan kam bo'lsa, talab shu songa tushadi
# (ish yetishmasa jarima yo'q) — faqat BIRIKTIRILGAN ishni ulgurmaslik uchun.
REELS_QUOTA_PER_DAY = 2
REELS_QUOTA_PENALTY_PER_VIDEO = 25000
REELS_QUOTA_START_DATE = "2026-09-29"

# Oylik hajm bonusi — bir oyda (barcha turdagi video birga, uzluksizlik shart
# emas) MONTHLY_VOLUME_BONUS_TARGET tagacha qabul qilingan video bo'lsa,
# ustiga bir martalik qo'shimcha bonus. 2026-10-01'dan boshlab (2026-09-30
# CEO bilan kelishilgan qaror — retrospektiv emas, kelgusi to'liq oydan).
MONTHLY_VOLUME_BONUS_TARGET = 60           # BOSHLANG'ICH norma (1-bosqich)
MONTHLY_VOLUME_BONUS_AMOUNT = 1000000      # har bosqichda bir xil
MONTHLY_VOLUME_BONUS_START_DATE = "2026-10-01"
# 2026-11-17: bonus qo'lga kiritilsa, keyingi oy norma +10 ta ko'tariladi (60 → 70 → 80 ...),
# puli o'zgarmaydi. Bonus olinmagan oyda bosqich o'zgarmaydi (norma shu holda qoladi).
MONTHLY_VOLUME_BONUS_STEP = 10
# Ichki (Kadr Studio / Kadr Media) videolar oylik bonus hisobiga shu oydan kiradi.
# Undan oldingi oylar (oktabr) o'sha paytdagi qoida bilan — ichkisiz — hisoblanadi.
VOLUME_INTERNAL_INCLUDED_FROM = "2026-11"

# Kunlik 2 ta reels normasidan ozod: montaj ularning asosiy ishi emas (faqat
# vaqti yetsa qiladi), shuning uchun majburiy norma/jarima tegishli emas.
REELS_QUOTA_EXEMPT = ("Shodiya",)

# KREATIV STRATEG (2026-10-03, CEO bilan kelishilgan; 60 kunlik sinov). Haq
# rahbarlik puli bilan bir xil mantiqda: har loyiha uchun stavka ($) × (qabul
# qilingan g'oyalar / shu oy uchun talab, 100% dan oshmaydi); muzlatilgan
# loyiha = $0. G'oya FAQAT loyiha rahbari/CEO/koordinator qabul qilgandagina
# sanaladi (muallif o'zi qabul qila olmaydi). CREATIVE_EXEC_WEIGHT > 0 bo'lsa,
# haqning shu ulushi "ishlatilgan" (ishlab chiqarilgan) g'oyalarga bog'lanadi.
CREATIVE_STRATEGIST = "Shodiya"
CREATIVE_START_MONTH = "2026-10"
CREATIVE_EXEC_WEIGHT = 0.0
CREATIVE_PROJECTS = {
    "Kadr Studio":            {"usd": 50, "ideas": 4},
    "KADR MEDIA":             {"usd": 50, "ideas": 4},
    "Irs_uzbekistan":         {"usd": 50, "ideas": 4},
    "Dr Temur Nizamov":       {"usd": 50, "ideas": 4},
    "Rohatoy Murodullayevna": {"usd": 50, "ideas": 4},
    "Shirina Xalitova":       {"usd": 30, "ideas": 4},
    "MEDLAYT klinika":        {"usd": 30, "ideas": 4},
}
# YANGI MIJOZ JALB QILISH SHARTI (Safari promoushn). Har oy (blok) `points_per_month`
# ball: katta mijoz (oylik to'lov >= big_fee) = 2 ball, kichik (min_fee..big_fee) = 1 ball.
# Ball FAQAT mijoz haqiqatan to'lagandan keyin hisoblanadi (kredit sanasidan beri kassaga
# tushgan pul >= paid_ratio x oylik to'lov) va loyiha muzlatilmagan bo'lsa. Kim jalb
# qilganini CEO belgilaydi (projects.sourced_by / sourced_at). Blok sanalari `start`dan
# boshlab har oy. `pass_blocks` ta blok bajarilsa — shart bajarilgan.
NEWCLIENT_GOALS = {
    "Shodiya": {"start": "2026-10-06", "months": 3, "points_per_month": 2, "pass_blocks": 2,
                "big_fee": 10000000, "min_fee": 5000000, "paid_ratio": 1.0},
}

# G'oya shabloni: barcha maydon to'ldirilmasa g'oya qabul qilinmaydi.
CREATIVE_TEMPLATE = (
    ("goal", "Maqsad (nimaga erishamiz)"),
    ("audience", "Auditoriya (kim uchun)"),
    ("hook", "Hook (birinchi 3 soniya)"),
    ("outline", "Ssenariy skeleti / format"),
    ("reference", "Referens (misol havolasi)"),
    ("kpi", "Ko'rsatkich (qanday o'lchaymiz)"),
)

# Dushanba/Juma planyorka (kompaniya rejalashtirish yig'ilishi) — mas'ul
# Gulmira, soat 21:00gacha dashboardda tasdiqlanmasa jarima.
PLANYORKA_PERSON = "Gulmira"
PLANYORKA_WEEKDAYS = (0, 4)  # Python weekday(): Dushanba=0, Juma=4
PLANYORKA_PENALTY = 50000
PLANYORKA_DEADLINE = "21:00"
PLANYORKA_START_DATE = "2026-09-29"


def _parse_dt(s):
    try:
        return datetime.datetime.strptime((s or "")[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


def _norm_due(s):
    """Qo'lda kiritilgan muddatni 'YYYY-MM-DD HH:MM:SS' ko'rinishiga keltiradi.
    Faqat sana berilsa — o'sha kun oxiri (23:59). Bo'sh bo'lsa None."""
    s = (s or "").strip().replace("T", " ")
    if not s:
        return None
    s = s[:19]
    if len(s) <= 10:
        return s[:10] + " 23:59:00"
    if len(s) == 16:  # YYYY-MM-DD HH:MM
        return s + ":00"
    return s


def _video_deadline_dt(v):
    """Videoning deadline datetime'i: rejalashtirilgan due_at bo'lsa o'sha,
    aks holda assigned_at + tur bo'yicha soat."""
    due = _parse_dt(v.get("due_at"))
    if due:
        return due
    vt = v.get("vtype") if v.get("vtype") in DEADLINE_HOURS else "reels"
    a = _parse_dt(v.get("assigned_at") or v.get("created_at"))
    return (a + datetime.timedelta(hours=DEADLINE_HOURS.get(vt, 24))) if a else None


def _next_reel_slot(conn, editor, assign_date):
    """Montajchiga yangi reels uchun keyingi bo'sh kun-slot deadline'i.
    Kuniga REELS_PER_DAY ta, ertadan boshlab, yakshanba o'tkaziladi;
    montajchining hozir turgan (bajarilmagan) reelslari ham hisobga olinadi."""
    day_counts = {}
    for r in conn.execute(
        "SELECT assigned_at, due_at, vtype, created_at FROM videos "
        "WHERE editor=? AND vtype='reels' AND status IN ('biriktirildi','qaytarildi')",
        (editor,)).fetchall():
        dl = _video_deadline_dt(dict(r))
        if dl:
            day_counts[dl.date()] = day_counts.get(dl.date(), 0) + 1
    day = assign_date + datetime.timedelta(days=1)  # ertadan boshlaymiz (24 soat)
    for _ in range(180):
        if day.weekday() == 6:  # yakshanba — dam kuni, o'tkazamiz
            day += datetime.timedelta(days=1)
            continue
        if day_counts.get(day, 0) < REELS_PER_DAY:
            break
        day += datetime.timedelta(days=1)
    return datetime.datetime(day.year, day.month, day.day, 23, 59, 59)


def _deadline_check(assigned_at, vtype, approved_at):
    """(kechikdimi, deadline_datetime) qaytaradi. Ikkalasi ham Toshkent vaqti (now_local formati)."""
    hours = DEADLINE_HOURS.get(vtype if vtype in DEADLINE_HOURS else "reels", 24)
    try:
        a = datetime.datetime.strptime((assigned_at or "")[:19], "%Y-%m-%d %H:%M:%S")
        p = datetime.datetime.strptime((approved_at or "")[:19], "%Y-%m-%d %H:%M:%S")
        deadline = a + datetime.timedelta(hours=hours)
        return (p > deadline), deadline
    except (ValueError, TypeError):
        return False, None


def rank_for_count(count):
    """Qabul qilingan video soniga qarab lavozim indeksi (0=Junior ... 5=Titan)."""
    return min(int(count) // RANK_STEP, len(RANKS) - 1)


def rank_info(count):
    """Lavozim + keyingi lavozimga progress ma'lumoti."""
    count = int(count or 0)
    idx = rank_for_count(count)
    rk = RANKS[idx]
    nxt = RANKS[idx + 1] if idx + 1 < len(RANKS) else None
    in_rank = count - idx * RANK_STEP          # joriy lavozimdagi qabul soni
    to_next = (RANK_STEP - (count % RANK_STEP)) if nxt else 0
    pct = 100 if not nxt else round(in_rank / RANK_STEP * 100)
    return {
        "rank_key": rk["key"], "rank_label": rk["label"], "rank_icon": rk["icon"],
        "rank_index": idx, "next_label": (nxt["label"] if nxt else None),
        "in_rank": in_rank, "to_next": to_next, "rank_pct": pct,
    }


def _rank_up_message(editor, new_idx):
    """Montajchi yangi darajaga (lavozimga) o'tganda guruhga yuboriladigan
    tabrik xabari — har safar avtomatik chaqiriladi (api_qc_action 'accept')."""
    new_rank = RANKS[new_idx]
    old_rank = RANKS[new_idx - 1]
    threshold = new_idx * RANK_STEP
    mention = _telegram_mention(editor)
    lines = [
        f"🎉{new_rank['icon']} <b>{editor.upper()} — YANGI DARAJA: {new_rank['label'].upper()}!</b>",
        "",
        f"{old_rank['icon']} {old_rank['label']} ({threshold}-video) → {new_rank['icon']} <b>{new_rank['label'].upper()}</b>",
        "",
        "[███████████████████] 100%",
        f"{threshold}-video bosqichini bosib o'tdi! {old_rank['icon']} {old_rank['label']} → {new_rank['icon']} {new_rank['label']}",
        "",
        f"Tabriklaymiz, {mention}! Mehnatingiz jamoaning eng yaxshi natijalaridan biri. 👏🔥",
    ]
    if new_idx + 1 < len(RANKS):
        nxt = RANKS[new_idx + 1]
        lines.append(f"Navbatdagi daraja — {nxt['icon']} {nxt['label']}. Kim quvib yetadi? 😏")
    else:
        lines.append("Bu — eng yuqori daraja! Siz haqiqiy 🔱 chempionsiz! 😏")
    return "\n".join(lines)


def editor_pay(count, vtype):
    """Montajyor lavozimi (count bo'yicha) va video turiga qarab haq (so'm) + lavozim kaliti."""
    idx = rank_for_count(count)
    rk = RANKS[idx]["key"]
    vt = vtype if vtype in VIDEO_TYPES else "reels"
    return RANK_PRICES[rk][vt], rk

# Mijoz bilan kelishilgan oylik video reja (har bir bosqich uchun shu son).
CLIENT_PLAN = {
    "Nova School": 40,
    "Zebo Rixsibayevna (Nova School asoschisi)": 15,
    "Nodirbek Primqulov Arab tili": 15,
    "Rohatoy Mamolog": 15,
    "Aziza Psixolog": 50,
    "Namuna Mebel": 30,
    "Mohira Valiyeva Kosmetolog": 15,
    'Bekzod Trading "AMARKETS"': 10,
}
DONE_COLS = ["done_ssenariy", "done_syomka", "done_montaj", "done_tasdiq", "done_joylash"]

# Rollar: ceo, coordinator, lead (rahbar), editor (montajchi), client (mijoz)
# Tasdiqlay oladiganlar (video/ssenariy):
APPROVER_ROLES = ("ceo", "coordinator", "lead")
# Hamma narsani ko'radiganlar:
ADMIN_ROLES = ("ceo", "coordinator")
# Sifat nazorati — videoni tasdiqlash/qabul qilish FAQAT Said (+ CEO zaxira).
# Loyiha rahbarlari videoni faqat biriktiradi, tasdiqlay olmaydi.
QC_APPROVER = "Samandar"


def is_qc_approver(user):
    return bool(user) and (user["name"] == QC_APPROVER or user["role"] == "ceo")

# Jamoa va kirish ma'lumotlari. (name, username, password, role, title, color, client_name)
TEAM = [
    ("Dilshod Khamraev", "dilshod", "ceo2026",  "ceo",         "CEO",                    "#0A84FF", None),
    ("Xonzoda",          "xonzoda", "xonz2026", "coordinator", "Loyiha koordinatori",    "#BF5AF2", None),
    ("Said",             "said",    "said2026", "lead",        "Loyiha rahbari · Syomka", "#FF9F0A", None),
    ("Gulmira",          "gulmira", "gulm2026", "lead",        "Loyiha rahbari",          "#30D158", None),
    ("Robiya",           "robiya",  "robi2026", "editor",      "Montajchi",               "#FF375F", None),
    ("Samandar",         "samandar","sama2026", "lead",        "Operator + loyiha rahbari · Syomka", "#FF9F0A", None),
    # Montajchilar
    ("Sardor",           "sardor",  "sard2026", "editor",      "Montajchi",               "#64D2FF", None),
    ("Talg'at",          "talgat",  "talg2026", "editor",      "Montajchi",               "#FFD60A", None),
    ("Oygul",            "oygul",   "oygu2026", "editor",      "Montajchi",               "#FF6482", None),
    ("Umid",             "umid",    "umid2026", "lead",        "Montajchi + operator + loyiha rahbari", "#5E5CE6", None),
    ("Umida",            "umida",   "umid2027", "editor",      "Montajchi · Ssenarist",   "#AC8E68", None),
    ("Shodiya",          "shodiya", "shod2026", "lead",        "Kreativ strateg + montajchi + operator", "#32D74B", None),
    # Kun yarmidan (taxminan tushdan keyin) keladi — shuning uchun Intizom
    # (kelish vaqtiga bog'liq) hisoblanmaydi, faqat Fiksa + montaj puli.
    ("Murod",            "murod",   "murod2026","editor",      "Montajchi",               "#00C7BE", None),
    # Yangi qabul qilindi 2026-10-01, Pro lavozimidan boshlanadi (EDITOR_RANK_BASE). Telegram: @uzbawr
    ("Xayrulloh",        "xayrulloh","xayr2026","editor",      "Montajchi",               "#6E6E73", None),
    # Yangi qabul qilindi 2026-10-06, Xayrulloh bilan bir xil sharoit (Pro, Fiksa 500k, kun yarmidan keladi)
    ("Fazliddin",        "fazliddin","fazl2026","editor",      "Montajchi",               "#8E8E93", None),
    # AI kreator — AI video va AI karusel post yasaydi. Fiksa/Intizom yo'q,
    # daromadi montajchilar kabi (RANK_PRICES ai_video/ai_karusel, 25.000dan
    # boshlab, tasdiqlangan ish soniga qarab o'sadi). Telegram: @raxmatjanov_m
    ("Muhammadyusuf",    "muhammadyusuf", "yusuf2026", "editor", "AI kreator", "#40E0D0", None),
    # Sotuv operatori — komissiya modeli hali kelishilmagan, hozircha faqat
    # Fiksa+Intizom (SALARY pastda). Sotuv kabineti keyin qo'shiladi.
    ("Nodira",           "nodira",  "nodira2026","sales",      "Sotuv operatori",         "#FF6B00", None),
    ("Gulro",            "gulro",   "gulro2026", "sales",      "Sotuv operatori",         "#FF6B00", None),
    ("Abdulloh",         "abdulloh","abdulloh2026","editor",   "SMM mutaxassis",          "#FF2D55", None),
    ("Hakima",           "hakima",  "hakima2026", "editor",    "Ssenarist",               "#BF5AF2", None),
    # SMM menejer (faqat joylash)
    ("Aisha",            "aisha",   "aisha2026","smm",         "SMM menejer · Joylash",   "#FF2D55", None),
    # Jarvis (AI yordamchi, Kadr Jarvis OS loyihasi) — coordinator darajasi: operatsion
    # ma'lumotlarni (loyiha/vazifa/montaj/oy statistikasi) o'qiy oladi, lekin moliya/
    # payroll (role=="ceo"ga qat'iy bog'langan) KO'RMAYDI — ovoz-biometrika xavfsizlik
    # qatlami (Kadr Jarvis OS Phase 9) qo'shilmaguncha ataylab shunday cheklangan.
    ("Jarvis",           "jarvis",  "BRcIaecCe01qqr1vkcnZ", "coordinator", "AI Yordamchi", "#5AC8FA", None),
    # Mijozlar (faqat o'z loyihasini ko'radi)
    ("Rohatoy Mamolog",                          "rohatoy",  "mijoz2601", "client", "Mijoz", "#0A84FF", "Rohatoy Mamolog"),
    ("Nova School",                              "novaschool","mijoz2602", "client", "Mijoz", "#30D158", "Nova School"),
    ("Aziza Psixolog",                           "aziza",    "mijoz2603", "client", "Mijoz", "#BF5AF2", "Aziza Psixolog"),
    ("Namuna Mebel",                             "namuna",   "mijoz2604", "client", "Mijoz", "#FF9F0A", "Namuna Mebel"),
    ('Bekzod Trading "AMARKETS"',                "bekzod",   "mijoz2605", "client", "Mijoz", "#64D2FF", 'Bekzod Trading "AMARKETS"'),
    ("Mohira Valiyeva Kosmetolog",               "mohira",   "mijoz2606", "client", "Mijoz", "#FF375F", "Mohira Valiyeva Kosmetolog"),
    ("Nodirbek Primqulov Arab tili",             "nodirbek", "mijoz2607", "client", "Mijoz", "#FFD60A", "Nodirbek Primqulov Arab tili"),
    ("Zebo Rixsibayevna (Nova School asoschisi)","zebo",     "mijoz2608", "client", "Mijoz", "#5E5CE6", "Zebo Rixsibayevna (Nova School asoschisi)"),
]

# Jamoadan ketgan, tizimda MUZLATILGAN xodimlar — login qila olmaydi, hech qanday
# eslatma/ogohlantirish/vazifa/daromad ularga tegishli bo'lmaydi. Tarixiy ma'lumotlari
# (o'tgan oylardagi to'lovlar, arxiv) o'chirilmaydi — faqat bundan keyingi faollik to'xtaydi.
FROZEN_USERS = ("Said", "Umida", "Nodira", "Muhammadyusuf")   # Nodira 2026-10-10: ishdan ketdi (keyingi sotuv menejerga o'tkaziladi)


def make_salt():
    return secrets.token_hex(8)


def hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", (password or "").encode(), salt.encode(), 100000).hex()


def uz_now():
    """Toshkent vaqti bilan hozirgi sana-vaqt."""
    return datetime.datetime.now(UZ_TZ)


def uz_today():
    """Toshkent vaqti bilan bugungi sana."""
    return uz_now().date()


def send_telegram(text, chat_id=None, thread_id=None, buttons=None, fallback=False):
    """Telegram'ga xabar yuboradi (fon oqimida, xatolar yutiladi).
    chat_id berilmasa — jamoa guruhiga, berilsa — o'sha shaxsga (masalan CEOga).
    thread_id — guruh ichidagi aniq topic'ga (masalan CRM "LID" topic)."""
    target = chat_id or TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN or not target:
        return

    def _try(th, btns):
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": target,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if th:
            payload["message_thread_id"] = th
        if btns:  # [(matn, url), ...] — har biri alohida qatorda inline tugma
            payload["reply_markup"] = {"inline_keyboard": [[{"text": t, "url": u}] for t, u in btns]}
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            urllib.request.urlopen(req, timeout=15)
            return True
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                body = ""
            print(f"[telegram] xato {e.code} (thread={th}, tugma={bool(btns)}): {body}", flush=True)
        except Exception as e:
            print(f"[telegram] xato (thread={th}): {type(e).__name__}: {e}", flush=True)
        return False

    def _send():
        try:
            # fallback=True (muhim xabarlar, masalan lid): tugmasiz, so'ng topic'siz qayta urinamiz — xabar yo'qolmasin
            attempts = [(thread_id, buttons)]
            if fallback:
                attempts += [(thread_id, None), (None, None)] if buttons else [(None, None)]
                if not thread_id:
                    attempts = [a for a in attempts if a != (None, None)] + [(None, None)]
            seen = []
            for a in attempts:
                if a in seen:
                    continue
                seen.append(a)
                if _try(*a):
                    return
        except Exception:
            pass  # bildirishnoma muvaffaqiyatsiz bo'lsa ham ilova ishlashda davom etadi

    threading.Thread(target=_send, daemon=True).start()


def send_telegram_video(video_bytes, caption, chat_id=None, thread_id=None):
    """Telegram'ga video fayl yuboradi (sinxron — muvaffaqiyat/xato qaytaradi,
    chaqiruvchi shunga qarab keyingi qadamni (masalan 'bajarildi' belgilashni)
    qaror qiladi). multipart/form-data qo'lda quriladi (tashqi kutubxonasiz)."""
    target = chat_id or TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN or not target:
        return False
    boundary = "----KadrTimelapse" + secrets.token_hex(16)
    fields = {"chat_id": str(target), "caption": caption, "parse_mode": "HTML"}
    if thread_id:
        fields["message_thread_id"] = str(thread_id)
    parts = []
    for key, val in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{val}\r\n".encode("utf-8"))
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"video\"; filename=\"timelapse.mp4\"\r\n"
        f"Content-Type: video/mp4\r\n\r\n".encode("utf-8")
    )
    parts.append(video_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
        req = urllib.request.Request(
            url, data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        return bool(res.get("ok"))
    except Exception:
        return False


def send_telegram_photo(img_bytes, caption, filename="hisobot.jpg", mime="image/jpeg", chat_id=None):
    """Telegram'ga rasm yuboradi (sinxron — True/False). Mijoz oylik hisoboti uchun."""
    target = chat_id or TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN or not target:
        return False
    boundary = "----KadrPhoto" + secrets.token_hex(16)
    fields = {"chat_id": str(target), "caption": caption, "parse_mode": "HTML"}
    parts = []
    for key, val in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{val}\r\n".encode("utf-8"))
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{filename}\"\r\n"
        f"Content-Type: {mime}\r\n\r\n".encode("utf-8")
    )
    parts.append(img_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        req = urllib.request.Request(url, data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        return bool(res.get("ok"))
    except Exception:
        return False


def send_telegram_document(file_bytes, filename, caption, chat_id=None):
    """Telegram'ga matnli hujjat (masalan oylik hisobot .txt) yuboradi —
    sendVideo bilan bir xil qo'lda-multipart uslub, faqat 'document' maydoni."""
    target = chat_id or TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN or not target:
        return False
    boundary = "----KadrDoc" + secrets.token_hex(16)
    fields = {"chat_id": str(target), "caption": caption, "parse_mode": "HTML"}
    parts = []
    for key, val in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{val}\r\n".encode("utf-8"))
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"{filename}\"\r\n"
        f"Content-Type: text/plain; charset=utf-8\r\n\r\n".encode("utf-8")
    )
    parts.append(file_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendDocument"
        req = urllib.request.Request(
            url, data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        return bool(res.get("ok"))
    except Exception:
        return False


# ------------------------------------------------------------
#  Database — bitta interfeys, ikki dvigatel (SQLite / Postgres)
# ------------------------------------------------------------
YOZUV = {"n": 0}   # shu serverdagi bazaga yozuvlar soni: virtual ofis keshi faqat biror narsa o'zgarganda yangilanadi


class Conn:
    """Yagona ulanish o'rami: '?' belgilarini Postgres uchun '%s' ga aylantiradi."""

    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql, params=()):
        if IS_PG:
            # psycopg3: parametrli so'rovdagi literal '%' (masalan LIKE '%abc%') '%%' bo'lishi shart
            sql = sql.replace("%", "%%").replace("?", "%s")
        return self.raw.execute(sql, params)

    def executemany(self, sql, seq):
        if IS_PG:
            sql = sql.replace("%", "%%").replace("?", "%s")
        cur = self.raw.cursor()
        cur.executemany(sql, seq)
        return cur

    def commit(self):
        self.raw.commit()
        YOZUV["n"] += 1

    def close(self):
        self.raw.close()


def get_db():
    if IS_PG:
        import psycopg
        from psycopg.rows import dict_row
        raw = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    else:
        raw = sqlite3.connect(DB_PATH)
        raw.row_factory = sqlite3.Row
    return Conn(raw)


def add_column_if_missing(conn, table, col, coltype):
    """users jadvaliga yangi ustun qo'shadi (agar yo'q bo'lsa). SQLite/Postgres."""
    if IS_PG:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {coltype}")
    else:
        cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {coltype}")


def ensure_accounts(conn):
    """Jamoa va mijoz akkauntlarini ta'minlaydi (idempotent — qayta-qayta xavfsiz).
    Mavjud foydalanuvchi (ism bo'yicha) bo'lsa — login ma'lumotini qo'shadi,
    bo'lmasa — yangi yaratadi. Parol faqat bo'sh bo'lsa o'rnatiladi."""
    for name, username, password, role, title, color, client_name in TEAM:
        existing = conn.execute(
            "SELECT id, password_hash FROM users WHERE username=? OR name=?",
            (username, name),
        ).fetchone()
        salt = make_salt()
        ph = hash_pw(password, salt)
        if existing:
            # Parol allaqachon o'rnatilgan bo'lsa — tegmaymiz (foydalanuvchi o'zgartirgan bo'lishi mumkin)
            if existing["password_hash"]:
                conn.execute(
                    "UPDATE users SET username=?, role=?, title=?, color=?, client_name=? WHERE id=?",
                    (username, role, title, color, client_name, existing["id"]),
                )
            else:
                conn.execute(
                    "UPDATE users SET username=?, salt=?, password_hash=?, role=?, title=?, color=?, client_name=? WHERE id=?",
                    (username, salt, ph, role, title, color, client_name, existing["id"]),
                )
        else:
            conn.execute(
                "INSERT INTO users (name, username, salt, password_hash, role, title, color, client_name) VALUES (?,?,?,?,?,?,?,?)",
                (name, username, salt, ph, role, title, color, client_name),
            )
    conn.commit()


def init_db():
    conn = get_db()
    pk = "SERIAL PRIMARY KEY" if IS_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
    ts = "TIMESTAMP DEFAULT CURRENT_TIMESTAMP" if IS_PG else "TEXT DEFAULT CURRENT_TIMESTAMP"

    conn.execute(f"""CREATE TABLE IF NOT EXISTS users (
        id {pk}, name TEXT NOT NULL, role TEXT NOT NULL, title TEXT, color TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS clients (
        id {pk}, name TEXT NOT NULL)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS projects (
        id {pk}, name TEXT NOT NULL, client TEXT, responsible TEXT,
        ssenariy TEXT DEFAULT 'kutilmoqda', syomka TEXT DEFAULT 'kutilmoqda',
        montaj TEXT DEFAULT 'kutilmoqda', tasdiq TEXT DEFAULT 'kutilmoqda',
        joylash TEXT DEFAULT 'kutilmoqda',
        deadline TEXT, muammo TEXT DEFAULT '', izoh TEXT DEFAULT '',
        created_at {ts}, updated_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS activity (
        id {pk}, project_id INTEGER, project_name TEXT, stage TEXT, status TEXT,
        actor TEXT, created_at TEXT)""")

    # --- Yangi modul jadvallari (mavjud ma'lumotga tegmaydi) ---
    conn.execute(f"""CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS scripts (
        id {pk}, project_id INTEGER, project TEXT, client TEXT DEFAULT '', author TEXT, title TEXT,
        status TEXT DEFAULT 'yozilmoqda', hook TEXT DEFAULT '', story TEXT DEFAULT '',
        cta TEXT DEFAULT '', link TEXT DEFAULT '',
        approved_by TEXT DEFAULT '', approved_at TEXT DEFAULT '',
        expert_ok INTEGER DEFAULT 0, expert_note TEXT DEFAULT '', expert_at TEXT DEFAULT '',
        created_at {ts}, updated_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS script_versions (
        id {pk}, script_id INTEGER, version INTEGER, hook TEXT, story TEXT, cta TEXT,
        edited_by TEXT, created_at TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS videos (
        id {pk}, project_id INTEGER, project TEXT, client TEXT DEFAULT '', script_id INTEGER,
        title TEXT, editor TEXT, vdate TEXT, drive_link TEXT DEFAULT '', note TEXT DEFAULT '',
        tier TEXT DEFAULT '', amount INTEGER DEFAULT 0, status TEXT DEFAULT 'topshirildi',
        approved_by TEXT DEFAULT '', approved_at TEXT DEFAULT '',
        instagram_link TEXT DEFAULT '', created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS payments (
        id {pk}, editor TEXT, amount INTEGER, paid_by TEXT, note TEXT DEFAULT '',
        pdate TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS report_items (
        id {pk}, client TEXT, kind TEXT DEFAULT 'boshqa', label TEXT, qty INTEGER DEFAULT 0,
        source TEXT DEFAULT '', sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1, start_ym TEXT DEFAULT '')""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS report_followers (
        id {pk}, project TEXT, platform TEXT, ym TEXT, start_count INTEGER, end_count INTEGER,
        updated_by TEXT, updated_at TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS report_done (
        id {pk}, item_id INTEGER, ym TEXT, qty INTEGER DEFAULT 0, updated_by TEXT, updated_at TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS report_log (
        id {pk}, item_id INTEGER, client TEXT, ym TEXT, qty INTEGER DEFAULT 1, note TEXT DEFAULT '',
        created_by TEXT, created_at TEXT, deleted INTEGER DEFAULT 0)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS manual_penalties (
        id {pk}, person TEXT, amount INTEGER, reason TEXT DEFAULT '', pdate TEXT, ym TEXT,
        created_by TEXT, created_at TEXT, cancelled INTEGER DEFAULT 0,
        cancelled_by TEXT DEFAULT '', cancelled_at TEXT DEFAULT '')""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS audit (
        id {pk}, actor TEXT, action TEXT, detail TEXT DEFAULT '', created_at TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS studio_bookings (
        id {pk}, room TEXT, client_name TEXT, phone TEXT DEFAULT '',
        bdate TEXT, start_time TEXT, end_time TEXT, hours REAL DEFAULT 0,
        amount INTEGER DEFAULT 0, paid INTEGER DEFAULT 0, note TEXT DEFAULT '',
        created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS shoots (
        id {pk}, project_id INTEGER, project TEXT, shoot_type TEXT DEFAULT 'reels',
        operator TEXT DEFAULT '', operator_pay INTEGER DEFAULT 0, sdate TEXT,
        status TEXT DEFAULT 'active', note TEXT DEFAULT '', created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS scenarist_scripts (
        id {pk}, author TEXT, project TEXT DEFAULT '', client TEXT DEFAULT '', title TEXT,
        amount INTEGER DEFAULT 0, status TEXT DEFAULT 'active', sdate TEXT,
        note TEXT DEFAULT '', created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS studio_expenses (
        id {pk}, name TEXT, amount INTEGER DEFAULT 0, edate TEXT,
        note TEXT DEFAULT '', created_by TEXT, created_at {ts})""")
    conn.execute("""CREATE TABLE IF NOT EXISTS settings (
        skey TEXT PRIMARY KEY, svalue TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS budgets (
        category TEXT PRIMARY KEY, monthly INTEGER DEFAULT 0, responsible TEXT DEFAULT '')""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS daily_close (
        id {pk}, person TEXT, cdate TEXT, closed_at TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS safari_wallet (
        id {pk}, kind TEXT DEFAULT 'in', amount INTEGER DEFAULT 0, wdate TEXT, note TEXT DEFAULT '',
        cash_expense_id INTEGER, created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS charity_ledger (
        id {pk}, kind TEXT, amount INTEGER DEFAULT 0, note TEXT DEFAULT '',
        cdate TEXT, created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS attendance (
        id {pk}, person TEXT, adate TEXT, checkin_time TEXT,
        on_time INTEGER DEFAULT 0, source TEXT DEFAULT 'bot', created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS absence_warned (
        id {pk}, person TEXT, adate TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS smm_done (
        id {pk}, person TEXT, project TEXT, ym TEXT)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS file_archive_log (
        id {pk}, person TEXT, fdate TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS penalty_waiver (
        id {pk}, person TEXT, ym TEXT, created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS daily_briefs (
        id {pk}, person TEXT, for_date TEXT, text TEXT DEFAULT '',
        submitted_at TEXT, created_at {ts})""")
    # OTPUSK — har 2 oyda 1 marta, 5 kunlik, jarimasiz ta'til so'rovi/tasdiqi
    conn.execute(f"""CREATE TABLE IF NOT EXISTS otpusk_requests (
        id {pk}, person TEXT, start_date TEXT, end_date TEXT, status TEXT DEFAULT 'pending',
        note TEXT DEFAULT '', requested_at {ts}, decided_at TEXT, decided_by TEXT)""")
    # TASHQARIDA (bir kunlik) — WiFi-geofence pilot davrida, syomka jadvalida
    # qayd etilmagan favqulodda tashqi ish kunlari uchun, CEO tasdiqlashi bilan.
    conn.execute(f"""CREATE TABLE IF NOT EXISTS offsite_requests (
        id {pk}, person TEXT, odate TEXT, status TEXT DEFAULT 'pending',
        note TEXT DEFAULT '', requested_at {ts}, decided_at TEXT, decided_by TEXT)""")
    # Davomat kechikish/kelmaslik jarimasini CEO ANIQ BIR KUN uchun kechiradi
    # (butun oy uchun emas!) — "shu vaqtgacha kechirilgan, bundan keyingisi
    # emas" mantig'i uchun.
    conn.execute(f"""CREATE TABLE IF NOT EXISTS attendance_forgiven (
        id {pk}, person TEXT, adate TEXT, created_by TEXT, created_at {ts})""")
    # Kunlik 2 ta reels normasi — CEO ANIQ BIR KUN uchun kechirgan kunlar.
    conn.execute(f"""CREATE TABLE IF NOT EXISTS reels_quota_forgiven (
        id {pk}, editor TEXT, qdate TEXT, created_by TEXT, created_at {ts})""")
    # Dushanba/Juma planyorka — kun bo'yicha tasdiqlash/jarima jurnali.
    conn.execute(f"""CREATE TABLE IF NOT EXISTS planyorka_log (
        id {pk}, pdate TEXT UNIQUE, confirmed_by TEXT, confirmed_at TEXT,
        penalized INTEGER DEFAULT 0)""")
    # Montaj 3 kunda tugatilmasa jarima (video_id+editor bo'yicha bir marta)
    conn.execute(f"""CREATE TABLE IF NOT EXISTS montaj_late_fines (
        id {pk}, video_id INTEGER, editor TEXT, ym TEXT, amount INTEGER, created_at {ts},
        UNIQUE (video_id, editor))""")
    # Oy oxiri (23:00) avtomatik hisobot — bir oyga bir marta yuborilganini
    # belgilaydi (cron ikki marta yubormasligi uchun).
    conn.execute(f"""CREATE TABLE IF NOT EXISTS monthly_report_log (
        id {pk}, ym TEXT UNIQUE, sent_at {ts})""")
    # Kreativ strateg g'oyalari: taklif -> qabul/rad -> ishlatildi.
    conn.execute(f"""CREATE TABLE IF NOT EXISTS creative_ideas (
        id {pk}, project TEXT, title TEXT, goal TEXT, audience TEXT, hook TEXT,
        outline TEXT, reference TEXT, kpi TEXT, status TEXT DEFAULT 'taklif',
        reason TEXT DEFAULT '', created_by TEXT, created_at TEXT,
        decided_by TEXT, decided_at TEXT, used_at TEXT, used_link TEXT DEFAULT '')""")
    # OMBOR — rol qo'llanmalari (bilim bazasi) + onboarding
    conn.execute(f"""CREATE TABLE IF NOT EXISTS playbooks (
        id {pk}, role_key TEXT, title TEXT, sections TEXT DEFAULT '[]',
        checklist TEXT DEFAULT '[]', updated_by TEXT, updated_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS onboarding_done (
        id {pk}, person TEXT, role_key TEXT, step INTEGER, done_at {ts})""")
    # KASSA — kunlik moliya yopish (sanoq + rasm dalil) + rasmli xarajatlar
    conn.execute(f"""CREATE TABLE IF NOT EXISTS finance_images (
        id {pk}, data TEXT, kind TEXT DEFAULT '', ai_amount INTEGER, created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS daily_finance (
        id {pk}, fdate TEXT, opening INTEGER DEFAULT 0, income INTEGER DEFAULT 0,
        expense INTEGER DEFAULT 0, expected INTEGER DEFAULT 0, cash_counted INTEGER DEFAULT 0,
        card_balance INTEGER DEFAULT 0, actual INTEGER DEFAULT 0, diff INTEGER DEFAULT 0,
        cash_img INTEGER, card_img INTEGER, note TEXT DEFAULT '', closed_by TEXT, closed_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS cash_expense (
        id {pk}, edate TEXT, amount INTEGER DEFAULT 0, category TEXT DEFAULT '',
        paid_to TEXT DEFAULT '', method TEXT DEFAULT 'naqt', paid_by TEXT DEFAULT '',
        note TEXT DEFAULT '', img INTEGER, ai_amount INTEGER, ai_note TEXT DEFAULT '',
        created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS client_payments (
        id {pk}, project TEXT, ym TEXT, amount INTEGER DEFAULT 0,
        pdate TEXT, note TEXT DEFAULT '', created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS checklist_items (
        id {pk}, person TEXT, text TEXT, sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS checklist_done (
        id {pk}, person TEXT, cdate TEXT, item_id INTEGER)""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS assigned_tasks (
        id {pk}, assignee TEXT, text TEXT, tdate TEXT, done INTEGER DEFAULT 0,
        note TEXT DEFAULT '', done_at TEXT DEFAULT '', assigned_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS monthly_archive (
        ym TEXT PRIMARY KEY, data TEXT, net INTEGER DEFAULT 0,
        created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS income_ledger (
        id {pk}, source_type TEXT, source_id INTEGER, source_label TEXT, amount INTEGER DEFAULT 0,
        received_by TEXT, method TEXT, pdate TEXT, note TEXT DEFAULT '', created_by TEXT, created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS leads (
        id {pk}, name TEXT NOT NULL, phone TEXT DEFAULT '', source TEXT DEFAULT 'boshqa',
        stage TEXT DEFAULT 'yangi', value_estimate INTEGER DEFAULT 0,
        assigned_to TEXT DEFAULT '', lost_reason TEXT DEFAULT '',
        converted_project TEXT DEFAULT '', created_by TEXT DEFAULT '',
        created_at {ts}, updated_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS lead_notes (
        id {pk}, lead_id INTEGER NOT NULL, kind TEXT DEFAULT 'note', text TEXT DEFAULT '',
        created_by TEXT DEFAULT '', created_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS lead_followups (
        id {pk}, lead_id INTEGER NOT NULL, due_at TEXT NOT NULL, note TEXT DEFAULT '',
        done INTEGER DEFAULT 0, done_at TEXT DEFAULT '', warned INTEGER DEFAULT 0,
        created_by TEXT DEFAULT '', created_at {ts})""")

    # users jadvaliga login ustunlarini qo'shish (idempotent)
    add_column_if_missing(conn, "users", "username", "TEXT")
    add_column_if_missing(conn, "users", "salt", "TEXT")
    add_column_if_missing(conn, "users", "password_hash", "TEXT")
    add_column_if_missing(conn, "users", "client_name", "TEXT")
    add_column_if_missing(conn, "users", "avatar", "TEXT")
    # projects: oylik reja + har bosqich bo'yicha bajarilgan sanoq
    add_column_if_missing(conn, "projects", "plan", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "projects", "monthly_fee", "INTEGER DEFAULT 0")
    for col in DONE_COLS:
        add_column_if_missing(conn, "projects", col, "INTEGER DEFAULT 0")
    # videos: ish jarayoni ustunlari
    for col in ("assigned_by", "qc_by", "qc_at", "posted_by", "posted_at", "montaj_at"):
        add_column_if_missing(conn, "videos", col, "TEXT")
    # videos: video turi (reels/podcast/youtube)
    add_column_if_missing(conn, "videos", "vtype", "TEXT DEFAULT 'reels'")
    add_column_if_missing(conn, "videos", "deadline_reminded", "INTEGER DEFAULT 0")
    # videos: deadline uchun biriktirilgan vaqt (Toshkent) va kechikish belgisi
    add_column_if_missing(conn, "videos", "assigned_at", "TEXT")
    add_column_if_missing(conn, "videos", "montaj_first_at", "TEXT")   # birinchi marta montaj tugatilgan vaqt (qaytarilsa o'zgarmaydi)
    add_column_if_missing(conn, "videos", "is_late", "INTEGER DEFAULT 0")
    # reels deadline avtomatik taqsimoti uchun rejalashtirilgan muddat (Toshkent)
    add_column_if_missing(conn, "videos", "due_at", "TEXT")
    # studio_bookings: operator, syomka turi, operator puli, avans, holat
    add_column_if_missing(conn, "studio_bookings", "operator", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "studio_bookings", "shoot_type", "TEXT DEFAULT 'reels'")
    add_column_if_missing(conn, "studio_bookings", "operator_pay", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "studio_bookings", "paid_amount", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "studio_bookings", "status", "TEXT DEFAULT 'active'")
    # shoots (Kadr Media syomkalari): syomka vaqti (nechidan nechigacha)
    add_column_if_missing(conn, "shoots", "start_time", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "shoots", "end_time", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "shoots", "room", "TEXT DEFAULT ''")  # lokatsiya: white/black/tashqi
    add_column_if_missing(conn, "shoots", "video_count", "INTEGER DEFAULT 0")  # tashqi syomka: olingan video soni
    # backstage nazorati: syomka boshlanganidan keyin tayyorlab qo'yilganmi
    add_column_if_missing(conn, "shoots", "backstage_ready", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "shoots", "backstage_by", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "shoots", "backstage_at", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "shoots", "backstage_warned", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "shoots", "backstage_penalized", "INTEGER DEFAULT 0")
    # Kadr Studio bronlarida ham backstage kuzatuvi uchun ustunlar (1-bosqich:
    # faqat ustun, hali kod mantig'i yo'q - xavfsizlik uchun alohida qadam).
    add_column_if_missing(conn, "studio_bookings", "backstage_ready", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "studio_bookings", "backstage_by", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "studio_bookings", "backstage_at", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "studio_bookings", "backstage_warned", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "studio_bookings", "backstage_penalized", "INTEGER DEFAULT 0")
    # servis nazorati: mijozga choy/qahva/suv/shirinlik berilganmi (faqat Kadr Studio bronlari)
    add_column_if_missing(conn, "studio_bookings", "service_ready", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "studio_bookings", "service_by", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "studio_bookings", "service_at", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "studio_bookings", "service_warned", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "studio_bookings", "service_penalized", "INTEGER DEFAULT 0")
    # Taymlaps (tezlashtirilgan syomka videosi, Kadr Jarvis kamera orqali,
    # backstage'dan mustaqil — avtomatik, mijoz nomi bilan Telegramga yuboriladi.
    add_column_if_missing(conn, "studio_bookings", "timelapse_sent", "INTEGER DEFAULT 0")
    # xarajatlar: qayerdan pul chiqdi — usul (naqt/plastik) + kim to'ladi (Dilshod/Gulmira)
    add_column_if_missing(conn, "studio_expenses", "method", "TEXT DEFAULT 'naqt'")
    add_column_if_missing(conn, "studio_expenses", "paid_by", "TEXT DEFAULT ''")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS project_period_log (
        id {pk}, project_id INTEGER, project TEXT DEFAULT '', period_from TEXT DEFAULT '', period_to TEXT DEFAULT '',
        plan INTEGER DEFAULT 0, done_ssenariy INTEGER DEFAULT 0, done_syomka INTEGER DEFAULT 0,
        done_montaj INTEGER DEFAULT 0, done_tasdiq INTEGER DEFAULT 0, done_joylash INTEGER DEFAULT 0,
        approx INTEGER DEFAULT 0, self_post INTEGER DEFAULT 0, self_script INTEGER DEFAULT 0,
        closed_at {ts})""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS promo_manual (
        id {pk}, person TEXT, goal_key TEXT, month_idx INTEGER DEFAULT 0, value INTEGER DEFAULT 0,
        note TEXT DEFAULT '', status TEXT DEFAULT 'kutilmoqda', entered_by TEXT, entered_at {ts},
        decided_by TEXT DEFAULT '', decided_at TEXT DEFAULT '')""")
    conn.execute(f"""CREATE TABLE IF NOT EXISTS promo_credits (
        id {pk}, person TEXT, kind TEXT, label TEXT DEFAULT '', project_id INTEGER, price INTEGER DEFAULT 0,
        credited_at TEXT, paid_amount INTEGER DEFAULT 0, status TEXT DEFAULT 'active',
        created_by TEXT, created_at {ts})""")
    add_column_if_missing(conn, "projects", "sourced_by", "TEXT DEFAULT ''")   # yangi mijozni kim jalb qilgan (CEO belgilaydi)
    add_column_if_missing(conn, "projects", "sourced_at", "TEXT DEFAULT ''")   # kredit sanasi (YYYY-MM-DD)
    # jamoa maosh to'lovlari: qaysi hisobdan (Dilshod/Gulmira) + usul (naqt/plastik)
    add_column_if_missing(conn, "payments", "paid_from", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "payments", "method", "TEXT DEFAULT 'naqt'")
    # cash_date: pul HAQIQATDA qo'ldan chiqqan kun — pdate (qaysi oyning maoshi
    # sifatida hisoblanishi) dan farqli bo'lishi mumkin (masalan avgust maoshi
    # sentabrda to'lansa: pdate=avgust, cash_date=sentabr). Kassa/pul oqimi
    # hisob-kitobi cash_date bo'yicha, oylik "to'langan/qolgan" esa pdate bo'yicha.
    add_column_if_missing(conn, "payments", "cash_date", "TEXT DEFAULT ''")
    conn.execute("UPDATE payments SET cash_date=pdate WHERE cash_date IS NULL OR cash_date=''")
    # checklist_done: belgi (done) + qo'lda izoh (note — masalan nechta ssenariy)
    add_column_if_missing(conn, "checklist_done", "done", "INTEGER DEFAULT 1")
    add_column_if_missing(conn, "checklist_done", "note", "TEXT DEFAULT ''")
    # scenarist_scripts: mijozdan ALOHIDA olinadigan to'lov (loyiha oylik puliga
    # kirmagan bo'lsa) — client_amount qancha qarz, client_paid mijoz to'laganmi.
    add_column_if_missing(conn, "scenarist_scripts", "client_amount", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "scenarist_scripts", "client_paid", "INTEGER DEFAULT 0")
    # projects: mijoz o'zi joylaydigan loyihalar (joylash bosqichi yo'q)
    add_column_if_missing(conn, "projects", "self_post", "INTEGER DEFAULT 0")
    # mijoz o'zi ssenariy beradigan loyihalar (ssenariy bosqichi/deadline/jarima yo'q)
    add_column_if_missing(conn, "projects", "self_script", "INTEGER DEFAULT 0")
    # shu loyihaning ssenariysini aynan kim yozishga mas'ul (10-sana jarimasi uchun)
    add_column_if_missing(conn, "projects", "ssenarist", "TEXT DEFAULT ''")
    # Muzlatilgan loyiha — mijoz vaqtincha to'xtatgan: hech qanday pul/jarima/
    # deadline hisoblanmaydi, tiklanganda toza holatdan davom etadi.
    add_column_if_missing(conn, "projects", "frozen", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "projects", "frozen_at", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "projects", "lead_usd", "INTEGER DEFAULT 50")  # rahbarlik puli: 30$, 50$ yoki 70$
    # Har loyiha o'z sanasida alohida "yangilanadi" (10/20-sana mijozlar uchun).
    # Yangilashdan OLDINGI holat shu ustunlarga muzlatiladi (tarixiy, kulrang ko'rinish,
    # qayta hisoblanmaydi) — chunki u davr uchun daromad allaqachon hisoblangan/to'langan.
    for c in ("prev_done_ssenariy", "prev_done_syomka", "prev_done_montaj", "prev_done_tasdiq", "prev_done_joylash", "prev_plan"):
        add_column_if_missing(conn, "projects", c, "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "projects", "prev_period", "TEXT DEFAULT ''")
    add_column_if_missing(conn, "projects", "prev_reset_at", "TEXT DEFAULT ''")
    # Loyiha 3+ kun harakatsiz qolsa — bir martalik Telegram ogohlantirish (spam qilmaslik uchun flag)
    add_column_if_missing(conn, "projects", "inactivity_notified", "INTEGER DEFAULT 0")
    # Jamoadan ketgan xodimni login qila olmaydigan qilib "muzlatish" uchun.
    add_column_if_missing(conn, "users", "active", "INTEGER DEFAULT 1")
    _seed_checklist(conn)
    _seed_playbooks(conn)
    _backfill_studio_ledger(conn)
    _backfill_operator_pay(conn)
    _apply_vebinar_rate_change(conn)
    _backfill_period_log(conn)
    _backfill_attendance(conn)
    _zero_promo_unpaid_shoots(conn)
    conn.commit()

    # Seed (faqat bo'sh bo'lsa)
    if conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"] == 0:
        users = [
            ("Dilshod Khamraev", "ceo", "CEO", "#0A84FF"),
            ("Xonzoda", "coordinator", "Loyiha koordinatori", "#BF5AF2"),
            ("Said", "lead", "Loyiha rahbari · Syomka bo'limi", "#FF9F0A"),
            ("Gulmira", "lead", "Loyiha rahbari", "#30D158"),
            ("Robiya", "lead", "Loyiha rahbari", "#FF375F"),
        ]
        conn.executemany("INSERT INTO users (name,role,title,color) VALUES (?,?,?,?)", users)

        clients = [
            "Rohatoy Mamolog", "Nova School", "Aziza Psixolog", "Namuna Mebel",
            'Bekzod Trading "AMARKETS"', "Mohira Valiyeva Kosmetolog",
            "Nodirbek Primqulov Arab tili", "Zebo Rixsibayevna (Nova School asoschisi)",
        ]
        conn.executemany("INSERT INTO clients (name) VALUES (?)", [(x,) for x in clients])

        today = uz_today()
        def d(off):
            return (today + datetime.timedelta(days=off)).isoformat()

        sample = [
            ("Reels: Ko'krak sog'lig'i", "Rohatoy Mamolog", "Gulmira",
             "tayyor", "tayyor", "jarayonda", "kutilmoqda", "kutilmoqda", d(2), "", "Mijoz ko'proq sub'titr so'radi"),
            ("Tanishuv video", "Nova School", "Robiya",
             "tayyor", "tayyor", "tayyor", "tayyor", "jarayonda", d(1), "", "Obloshka tayyor, caption yozilyapti"),
            ("Stress haqida 3 ta reels", "Aziza Psixolog", "Said",
             "tayyor", "jarayonda", "kutilmoqda", "kutilmoqda", "kutilmoqda", d(-1),
             "Syomka kuni mijoz kelmadi, qayta belgilanyapti", ""),
            ("Katalog syomka", "Namuna Mebel", "Xonzoda",
             "tayyor", "tayyor", "jarayonda", "kutilmoqda", "kutilmoqda", d(4), "", "Divan kolleksiyasi"),
            ('AMARKETS treyding reels', 'Bekzod Trading "AMARKETS"', "Said",
             "jarayonda", "kutilmoqda", "kutilmoqda", "kutilmoqda", "kutilmoqda", d(5), "", "Ssenariy 2-variant kutilyapti"),
            ("Yuz parvarishi", "Mohira Valiyeva Kosmetolog", "Gulmira",
             "tayyor", "tayyor", "tayyor", "jarayonda", "kutilmoqda", d(0), "", "Mijoz tasdig'i kutilmoqda"),
            ("Arab tili darslik reels", "Nodirbek Primqulov Arab tili", "Robiya",
             "jarayonda", "kutilmoqda", "kutilmoqda", "kutilmoqda", "kutilmoqda", d(7), "", ""),
            ("Asoschi intervyu", "Zebo Rixsibayevna (Nova School asoschisi)", "Xonzoda",
             "tayyor", "kutilmoqda", "kutilmoqda", "kutilmoqda", "kutilmoqda", d(-2),
             "Deadline o'tib ketdi, syomka sanasi kelishilmagan", "Asoschi bilan"),
        ]
        conn.executemany(
            """INSERT INTO projects
               (name,client,responsible,ssenariy,syomka,montaj,tasdiq,joylash,deadline,muammo,izoh)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            sample,
        )
        conn.commit()

    ensure_accounts(conn)
    ensure_project_plans(conn)
    migrate_report_keys(conn)
    freeze_departed_users(conn)
    conn.close()


def freeze_departed_users(conn):
    """FROZEN_USERS'dagi xodimlarni login qila olmaydigan qilib belgilaydi va
    ochiq sessiyalarini bekor qiladi (idempotent — har server ishga tushganda
    xavfsiz qayta ishlaydi)."""
    if not FROZEN_USERS:
        return
    ph = ",".join(["?"] * len(FROZEN_USERS))
    conn.execute(f"UPDATE users SET active=0 WHERE name IN ({ph})", list(FROZEN_USERS))
    conn.execute(
        f"DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE name IN ({ph}))",
        list(FROZEN_USERS))
    # 2026-11-17: Nodira o'rniga Gulro — Nodira'ning OCHIQ lidlari (mijoz bo'lmagan/rad etilmagan)
    # yangi sotuv operatoriga o'tadi (idempotent). Yopilgan lidlar tarix sifatida qoladi.
    if "Nodira" in FROZEN_USERS and CRM_USERS and CRM_USERS[0] != "Nodira":
        conn.execute("UPDATE leads SET assigned_to=? WHERE assigned_to='Nodira' AND stage NOT IN ('mijoz','rad')",
                     (CRM_USERS[0],))
    conn.commit()


def migrate_report_keys(conn):
    """Hisobot oldin mijoz nomi bo'yicha yuritilgan edi; endi «Loyihalar»dagi loyiha nomi bo'yicha.
    Mijoz nomi bilan saqlangan kelishuvlar shu mijozning (birinchi) loyihasiga ko'chiriladi. Idempotent."""
    names = {r["name"] for r in conn.execute("SELECT name FROM projects").fetchall()}
    for r in conn.execute("SELECT DISTINCT client FROM report_items").fetchall():
        key = r["client"]
        if not key or key in names:
            continue
        cand = conn.execute("SELECT name FROM projects WHERE client=? ORDER BY id LIMIT 1", (key,)).fetchone()
        if cand:
            conn.execute("UPDATE report_items SET client=? WHERE client=?", (cand["name"], key))
            conn.execute("UPDATE report_log SET client=? WHERE client=?", (cand["name"], key))
    conn.commit()


def ensure_project_plans(conn):
    """Mavjud loyihalarga mijoz bo'yicha oylik rejani o'rnatadi.
    Faqat reja hali kiritilmagan (0/NULL) loyihalarga — qo'lda o'zgartirilganiga tegmaydi."""
    for client, plan in CLIENT_PLAN.items():
        conn.execute(
            "UPDATE projects SET plan=? WHERE client=? AND (plan IS NULL OR plan=0)",
            (plan, client),
        )
    conn.commit()


# ------------------------------------------------------------
#  Helpers
# ------------------------------------------------------------
def decorate(row):
    p = dict(row)
    self_post = bool(p.get("self_post"))
    self_script = bool(p.get("self_script"))
    frozen = bool(p.get("frozen"))
    p["selfPost"] = self_post
    p["selfScript"] = self_script
    p["frozen"] = frozen
    # Mijoz o'zi joylaydigan loyihalarda "joylash", o'zi ssenariy beradiganlarda
    # "ssenariy" bosqichi hisobga olinmaydi
    stages = [s for s in STAGES if not (self_post and s == "joylash") and not (self_script and s == "ssenariy")]
    done = sum(1 for s in stages if p.get(s) == "tayyor")
    p["doneCount"] = done
    p["stageCount"] = len(stages)
    p["progress"] = round(done / len(stages) * 100) if stages else 0
    p["fullyDone"] = done == len(stages)

    days_left = None
    overdue = False
    if p.get("deadline") and not frozen:
        try:
            dl = datetime.date.fromisoformat(p["deadline"])
            days_left = (dl - uz_today()).days
            overdue = (not p["fullyDone"]) and days_left < 0
        except ValueError:
            pass
    p["daysLeft"] = days_left
    p["overdue"] = overdue

    has_problem = bool((p.get("muammo") or "").strip())
    p["atRisk"] = (not frozen) and (not p["fullyDone"]) and (
        (days_left is not None and days_left <= 2 and p["progress"] < 60) or has_problem
    )

    # Oylik reja progressi (har bosqich uchun plan dona) — selfPost'da joylash yo'q.
    # done_X — UMRBOD jamlanuvchi hisoblagich (hech qachon 0ga tushmaydi).
    # prev_done_X — oxirgi "loyihani yangilash" chegarasi (muzlatilgan, kulrang).
    # cur_done_X = done_X − prev_done_X — JORIY davr uchun hisoblanadigan (rangli) qism.
    plan = p.get("plan") or 0
    done_cols = [c for c in DONE_COLS if not (self_post and c == "done_joylash")
                 and not (self_script and c == "done_ssenariy")]
    cur_total = 0
    for c in done_cols:
        prev_v = p.get("prev_" + c) or 0
        cur_v = max((p.get(c) or 0) - prev_v, 0)
        p["cur_" + c] = cur_v
        cur_total += cur_v
    p["planTotal"] = plan * len(done_cols)
    p["planDone"] = cur_total
    p["planPct"] = round(cur_total / (plan * len(done_cols)) * 100) if plan and done_cols else 0
    return p


def now_local():
    return uz_now().strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------
#  API logic
# ------------------------------------------------------------
def api_users():
    conn = get_db()
    rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def api_clients():
    conn = get_db()
    rows = conn.execute("SELECT * FROM clients ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _script_debts(conn):
    """Har loyiha bo'yicha hali to'lanmagan ('mijozdan alohida to'lov' deb
    belgilangan, lekin hali to'lov tushmagan) ssenariy qarzlari yig'indisi.
    Loyiha nomi ssenariy kiritishda erkin matn sifatida yoziladi, shuning
    uchun katta-kichik harf/bo'sh joy farqiga qaramay moslashtiriladi."""
    rows = conn.execute(
        "SELECT project, COALESCE(SUM(client_amount),0) AS s FROM scenarist_scripts "
        "WHERE client_amount>0 AND client_paid=0 AND (status IS NULL OR status<>'bekor_qilindi') "
        "GROUP BY project").fetchall()
    out = {}
    for r in rows:
        key = (r["project"] or "").strip().lower()
        if key:
            out[key] = out.get(key, 0) + (r["s"] or 0)
    return out


def api_projects():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM projects ORDER BY deadline IS NULL, deadline ASC"
    ).fetchall()
    debts = _script_debts(conn)
    # "Jim qolgan" (harakatsiz) — oxirgi marta biror bosqich "tayyor" bo'lgan vaqt
    # (Nazorat markazidagi "silentProjects" bilan bir xil manba/mantiq).
    act = {r["project_name"]: r["last"] for r in conn.execute(
        "SELECT project_name, MAX(created_at) AS last FROM activity GROUP BY project_name").fetchall()}
    today = uz_today()
    conn.close()
    out = []
    for r in rows:
        p = decorate(r)
        p["scriptDebt"] = debts.get((p["name"] or "").strip().lower(), 0)
        last_d = _parse_dt(act.get(p["name"]))
        inactive_days = (today - last_d.date()).days if last_d else None
        p["inactiveDays"] = inactive_days
        p["isStale"] = (not p["frozen"]) and (not p["fullyDone"]) and inactive_days is not None and inactive_days >= INACTIVITY_DAYS
        out.append(p)
    return out


def api_get_project(pid):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    conn.close()
    return decorate(row) if row else None


def _row_val(row, key, default=0):
    try:
        v = row[key]
    except (KeyError, IndexError):
        return default
    return default if v is None else v


def _log_project_period(conn, pid, row, approx=False):
    """Tugayotgan davr natijasini (reja + har bosqichdagi bajarilgan son) arxiv jadvaliga yozadi.
    Davr natijasi = done_X − prev_done_X (approx=True bo'lsa — jamlangan prev_done_X)."""
    cols = ("done_ssenariy", "done_syomka", "done_montaj", "done_tasdiq", "done_joylash")
    vals = {}
    for c in cols:
        v = _row_val(row, "prev_" + c) if approx else max(_row_val(row, c) - _row_val(row, "prev_" + c), 0)
        vals[c] = v
    if not any(vals.values()):
        return False
    plan = _row_val(row, "prev_plan") if approx else _row_val(row, "plan")
    if approx:
        pto = (_row_val(row, "prev_period", "") or _row_val(row, "prev_reset_at", "") or "")[:10]
        pfrom = ""
    else:
        pto = uz_today().isoformat()
        pfrom = (_row_val(row, "prev_period", "") or "")[:10]
    conn.execute(
        "INSERT INTO project_period_log (project_id, project, period_from, period_to, plan, done_ssenariy, done_syomka, "
        "done_montaj, done_tasdiq, done_joylash, approx, self_post, self_script) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (pid, _row_val(row, "name", ""), pfrom, pto, plan, vals["done_ssenariy"], vals["done_syomka"], vals["done_montaj"],
         vals["done_tasdiq"], vals["done_joylash"], 1 if approx else 0,
         1 if _row_val(row, "self_post") else 0, 1 if _row_val(row, "self_script") else 0))
    return True


def _backfill_period_log(conn):
    """Bir martalik: loyiha avval yangilangan bo'lsa-yu arxivi bo'sh bo'lsa, o'sha davrni
    (jamlangan prev_done_X bo'yicha, 'taxminiy') arxivga ko'chiradi. Idempotent."""
    if conn.execute("SELECT 1 FROM settings WHERE skey='period_log_backfilled'").fetchone():
        return   # faqat BIR MARTA (keyin prev_* yangi chegarani bildiradi, qayta ko'chirilmaydi)
    for r in conn.execute("SELECT * FROM projects WHERE prev_reset_at IS NOT NULL AND prev_reset_at<>''").fetchall():
        if conn.execute("SELECT 1 FROM project_period_log WHERE project_id=?", (r["id"],)).fetchone():
            continue
        _log_project_period(conn, r["id"], r, approx=True)
    conn.execute("INSERT INTO settings (skey, svalue) VALUES ('period_log_backfilled', '1')")


def _freeze_and_reset_project(conn, pid, row):
    """Loyihaning JORIY (hozirgacha jamlangan) bosqich sonlarini 'muzlatish
    chegarasi' sifatida prev_* ustunlarga belgilaydi — bu chegaragacha bo'lgan
    qism kulrang (tarixiy, allaqachon hisoblangan/to'langan) bo'ladi.
    done_X ustunlari O'ZGARMAYDI (0ga TUSHIRILMAYDI!) — ular umrbod jamlanuvchi
    hisoblagich, rahbar keyingi ishni ustiga qo'shib yozadi. Yangi davrda
    hisoblanadigan daromad = done_X − prev_done_X (chegaradan keyingi qism).
    Bosqich holati esa yangi davr belgisi sifatida 'kutilmoqda'ga tushadi
    (jamlanuvchi son bilan aralashtirilmaydi — ikkalasi alohida narsa).
    Deadline ham YANGI davr oxiriga (joriy oyning oxirgi kuniga) suriladi —
    aks holda eski deadline abadiy o'tgan holicha qolib, loyiha doim
    'kechikkan' bo'lib ko'rinar va rahbarga har kuni bekorga jarima yozilar edi."""
    from calendar import monthrange
    today = uz_today()
    new_deadline = datetime.date(today.year, today.month, monthrange(today.year, today.month)[1]).isoformat()
    _log_project_period(conn, pid, row)   # tugayotgan davr natijasi arxivga (kartadan ketadi)
    conn.execute(
        """UPDATE projects SET
             prev_done_ssenariy=done_ssenariy, prev_done_syomka=done_syomka,
             prev_done_montaj=done_montaj, prev_done_tasdiq=done_tasdiq,
             prev_done_joylash=done_joylash, prev_plan=plan,
             prev_period=?, prev_reset_at=?, deadline=?,
             ssenariy='kutilmoqda', syomka='kutilmoqda', montaj='kutilmoqda',
             tasdiq='kutilmoqda', joylash='kutilmoqda', updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (today.isoformat(), now_local(), new_deadline, pid))


def api_project_periods(user, pid=None):
    """Loyiha davrlari arxivi (har yangilashda yopilgan davr natijasi).
    pid berilsa — o'sha loyiha (CEO/koordinator hamma, rahbar faqat o'zinikini);
    berilmasa — hamma (faqat CEO)."""
    role, name = user["role"], user["name"]
    conn = get_db()
    if pid:
        pr = conn.execute("SELECT name, responsible FROM projects WHERE id=?", (pid,)).fetchone()
        if not pr:
            conn.close()
            return {"error": "Topilmadi"}, 404
        if role not in ("ceo", "coordinator") and not (role == "lead" and pr["responsible"] == name):
            conn.close()
            return {"error": "Ruxsat yo'q"}, 403
        rows = conn.execute("SELECT * FROM project_period_log WHERE project_id=? ORDER BY period_to DESC, id DESC", (pid,)).fetchall()
    else:
        if role != "ceo":
            conn.close()
            return {"error": "Ruxsat yo'q"}, 403
        rows = conn.execute("SELECT * FROM project_period_log ORDER BY period_to DESC, id DESC").fetchall()
    out = [{"id": r["id"], "projectId": r["project_id"], "project": r["project"], "from": r["period_from"], "to": r["period_to"],
            "plan": r["plan"], "approx": bool(r["approx"]), "selfPost": bool(r["self_post"]), "selfScript": bool(r["self_script"]),
            "done": {"ssenariy": r["done_ssenariy"], "syomka": r["done_syomka"], "montaj": r["done_montaj"],
                     "tasdiq": r["done_tasdiq"], "joylash": r["done_joylash"]}} for r in rows]
    conn.close()
    return {"periods": out}


def api_reset_project_stats(user):
    """CEO — BARCHA (tugagan yoki tugamagan, muzlatilmagan) loyihalar statistikasini
    bir yo'la yangilaydi. 100% bajarilgan (fullyDone) loyihalar ayni shu tugma
    uchun ENG MUHIM holat — ular yangi davrga o'tishi aynan shu orqali bo'ladi.
    Shu oyda ALLAQACHON yangilangan loyihaga qayta tegilmaydi (prev_reset_at
    tekshiriladi) — aks holda bugun erta tongda yangi davr uchun qo'shilgan
    ishlar yana 'eski davr' deb hisoblanib ketib qolardi. Eski sonlar tarixiy
    (prev_*) saqlanadi, yo'qolmaydi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    rows = conn.execute("SELECT * FROM projects").fetchall()
    ym = uz_today().strftime("%Y-%m")
    n = 0
    for r in rows:
        if r["frozen"]:
            continue
        if (r["prev_reset_at"] or "")[:7] == ym:
            continue  # shu oyda allaqachon yangilangan — qayta tegilmaydi
        _freeze_and_reset_project(conn, r["id"], r)
        n += 1
    log_audit(conn, user["name"], "loyiha statistikasi reset qilindi (barchasi)", f"{n} loyiha · {uz_today().isoformat()}")
    conn.commit()
    conn.close()
    return {"ok": True, "count": n}


def api_reset_single_project(user, pid):
    """CEO — bitta loyihani o'z sanasida (10/20-sana mijozlar uchun yoki 100%
    bajarilgan loyihani yangi davrga o'tkazish uchun) alohida yangilaydi. Shu
    oyda allaqachon yangilangan bo'lsa qayta ruxsat berilmaydi (ikki marta
    yangilash joriy davr ishini "eski" deb hisoblab, yo'qotib qo'yadi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    ym = uz_today().strftime("%Y-%m")
    if (row["prev_reset_at"] or "")[:7] == ym:
        conn.close()
        return {"error": "Bu loyiha shu oyda allaqachon yangilangan"}, 400
    _freeze_and_reset_project(conn, pid, row)
    log_audit(conn, user["name"], "loyihani yangiladi (davr)", f"#{pid} {row['name']}")
    conn.commit()
    row2 = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    conn.close()
    return decorate(dict(row2))


def api_toggle_freeze(user, pid):
    """CEO — loyihani MUZLATADI yoki TIKLAYDI. Muzlatilgan loyihada hech qanday
    pul (rahbarlik), jarima (kechikish/pace/ssenariy) yoki deadline (overdue/
    atRisk/isStale) hisoblanmaydi — mijoz vaqtincha to'xtatgan holatlar uchun
    (masalan '2 oydan keyin davom etamiz'). Tiklanganda loyiha TOZA holatdan
    davom etadi (_freeze_and_reset_project — muzlagan davr uchun jarima/kam
    ish qilingandek hisoblanmasin)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    row = dict(row)
    if row.get("frozen"):
        _freeze_and_reset_project(conn, pid, row)
        conn.execute("UPDATE projects SET frozen=0, frozen_at='' WHERE id=?", (pid,))
        log_audit(conn, user["name"], "loyihani tikladi (muzlatishdan)", row["name"])
    else:
        conn.execute("UPDATE projects SET frozen=1, frozen_at=? WHERE id=?", (now_local(), pid))
        log_audit(conn, user["name"], "loyihani muzlatdi", row["name"])
    conn.commit()
    row2 = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    conn.close()
    return decorate(dict(row2))


LEAD_USD_OPTIONS = (30, 50, 70)   # loyiha rahbarligi uchun oylik stavka ($)


def _lead_usd_value(v, default=50):
    """Ruxsat etilgan stavkalardan biri; noto'g'ri qiymat bo'lsa — joriy/standart qiymat."""
    try:
        n = int(v)
    except (ValueError, TypeError):
        return default if default in LEAD_USD_OPTIONS else 50
    return n if n in LEAD_USD_OPTIONS else (default if default in LEAD_USD_OPTIONS else 50)


def api_create_project(b):
    def st(v):
        return v if v in STATUSES else "kutilmoqda"

    def iv(k):
        try:
            return int(b.get(k) or 0)
        except (ValueError, TypeError):
            return 0
    lead_usd = _lead_usd_value(b.get("lead_usd"), 50)  # rahbarlik: 30$, 50$ yoki 70$
    conn = get_db()
    sql = """INSERT INTO projects
           (name,client,responsible,ssenariy,syomka,montaj,tasdiq,joylash,deadline,muammo,izoh,
            plan,monthly_fee,done_ssenariy,done_syomka,done_montaj,done_tasdiq,done_joylash,self_post,self_script,ssenarist,lead_usd)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
    params = (
        b.get("name") or "Nomsiz loyiha", b.get("client") or "",
        b.get("responsible") or "", st(b.get("ssenariy")), st(b.get("syomka")),
        st(b.get("montaj")), st(b.get("tasdiq")), st(b.get("joylash")),
        b.get("deadline") or None, b.get("muammo") or "", b.get("izoh") or "",
        iv("plan"), iv("monthly_fee"), iv("done_ssenariy"), iv("done_syomka"), iv("done_montaj"), iv("done_tasdiq"), iv("done_joylash"),
        1 if b.get("self_post") else 0, 1 if b.get("self_script") else 0, b.get("ssenarist") or "", lead_usd,
    )
    if IS_PG:
        pid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        pid = conn.execute(sql, params).lastrowid
    conn.commit()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    conn.close()

    p = decorate(row)
    send_telegram(
        f"🆕 <b>Yangi loyiha qo'shildi</b>\n"
        f"📁 {p['name']}\n"
        f"👤 Javobgar: {p['responsible'] or '—'}\n"
        f"🏢 Mijoz: {p['client'] or '—'}\n"
        f"📅 Deadline: {p['deadline'] or '—'}"
    )
    return p


def api_update_project(pid, b, user=None):
    conn = get_db()
    existing = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not existing:
        conn.close()
        return None
    existing = dict(existing)
    actor = b.get("_actor") or "Tizim"
    is_ceo = bool(user) and user.get("role") == "ceo"

    def pick(key):
        v = b.get(key)
        return v if v in STATUSES else existing[key]

    def iv(key):
        if key not in b or b.get(key) is None or b.get(key) == "":
            return existing.get(key) or 0
        try:
            return int(b.get(key))
        except (ValueError, TypeError):
            return existing.get(key) or 0

    # Oylik reja (plan — "Oyiga nechta video, har bosqich uchun shu son") faqat
    # CEO o'zgartira oladi. "Bu oy bajarilgan" (done_*) esa loyiha rahbari ham
    # kiritadi — bu haqiqiy ishning kundalik hisobi, rahbar o'zi yuritadi.
    plan_val = iv("plan") if is_ceo else (existing.get("plan") or 0)
    done_vals = {k: iv(k) for k in
                 ("done_ssenariy", "done_syomka", "done_montaj", "done_tasdiq", "done_joylash")}

    merged = {
        "name": b.get("name", existing["name"]),
        "client": b.get("client", existing["client"]),
        "responsible": b.get("responsible", existing["responsible"]),
        "ssenariy": pick("ssenariy"), "syomka": pick("syomka"),
        "montaj": pick("montaj"), "tasdiq": pick("tasdiq"), "joylash": pick("joylash"),
        "deadline": b["deadline"] if "deadline" in b else existing["deadline"],
        "muammo": b.get("muammo", existing["muammo"]),
        "izoh": b.get("izoh", existing["izoh"]),
        "plan": plan_val,
        "monthly_fee": iv("monthly_fee") if is_ceo else (existing.get("monthly_fee") or 0),
        **done_vals,
        "self_post": (1 if b.get("self_post") else 0) if "self_post" in b else (existing.get("self_post") or 0),
        "self_script": (1 if b.get("self_script") else 0) if "self_script" in b else (existing.get("self_script") or 0),
        "ssenarist": b.get("ssenarist", existing.get("ssenarist") or ""),
        "lead_usd": (_lead_usd_value(b.get("lead_usd"), existing.get("lead_usd") or 50) if "lead_usd" in b else (existing.get("lead_usd") or 50)) if is_ceo else (existing.get("lead_usd") or 50),
    }

    # Faollik jurnali — qaysi bosqich "tayyor" bo'ldi
    completed_stages = []
    for s in STAGES:
        if merged[s] != existing[s] and merged[s] == "tayyor":
            completed_stages.append(s)
            conn.execute(
                "INSERT INTO activity (project_id,project_name,stage,status,actor,created_at) VALUES (?,?,?,?,?,?)",
                (pid, merged["name"], s, "tayyor", actor, now_local()),
            )
            conn.execute("UPDATE projects SET inactivity_notified=0 WHERE id=?", (pid,))

    # Yangi muammo qo'shildimi?
    new_problem = (
        (merged["muammo"] or "").strip()
        and (merged["muammo"] or "").strip() != (existing["muammo"] or "").strip()
    )

    conn.execute(
        """UPDATE projects SET name=?,client=?,responsible=?,ssenariy=?,syomka=?,montaj=?,
           tasdiq=?,joylash=?,deadline=?,muammo=?,izoh=?,
           plan=?,monthly_fee=?,done_ssenariy=?,done_syomka=?,done_montaj=?,done_tasdiq=?,done_joylash=?,
           self_post=?,self_script=?,ssenarist=?,lead_usd=?,updated_at=CURRENT_TIMESTAMP WHERE id=?""",
        (
            merged["name"], merged["client"], merged["responsible"], merged["ssenariy"],
            merged["syomka"], merged["montaj"], merged["tasdiq"], merged["joylash"],
            merged["deadline"], merged["muammo"], merged["izoh"],
            merged["plan"], merged["monthly_fee"], merged["done_ssenariy"], merged["done_syomka"],
            merged["done_montaj"], merged["done_tasdiq"], merged["done_joylash"], merged["self_post"], merged["self_script"], merged["ssenarist"], merged["lead_usd"], pid,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    conn.close()

    p = decorate(row)
    # Telegram bildirishnomalar
    if p["fullyDone"] and not all(existing[s] == "tayyor" for s in STAGES):
        send_telegram(f"🎉 <b>Loyiha to'liq yakunlandi!</b>\n📁 {p['name']} — {p['responsible'] or '—'}")
    else:
        for s in completed_stages:
            send_telegram(
                f"✅ <b>{STAGE_LABEL[s]} tayyor</b>\n"
                f"📁 {p['name']}\n👤 {actor} · {p['progress']}% bajarildi"
            )
    if new_problem:
        send_telegram(
            f"⚠️ <b>Muammo qayd etildi</b>\n📁 {p['name']} ({p['responsible'] or '—'})\n💬 {merged['muammo']}"
        )
    return p


def api_delete_project(pid):
    conn = get_db()
    conn.execute("DELETE FROM projects WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    return {"ok": True}


def lead_project_names(name):
    """Rahbar javobgar bo'lgan loyiha nomlari to'plami."""
    conn = get_db()
    rows = conn.execute("SELECT name FROM projects WHERE responsible=?", (name,)).fetchall()
    conn.close()
    return set(r["name"] for r in rows)


def visible_projects(user, show_all=False):
    """Foydalanuvchi rolига qarab ko'rinadigan loyihalar."""
    rows = api_projects()
    if not user:
        return rows
    role = user["role"]
    if role == "client":
        return [p for p in rows if p.get("client") == user.get("client_name")]
    if role == "lead" and not show_all:
        return [p for p in rows if p.get("responsible") == user["name"]]
    return rows


def api_stats(user=None, show_all=False):
    rows = visible_projects(user, show_all)
    total = len(rows)
    completed = sum(1 for p in rows if p["fullyDone"])
    overdue = sum(1 for p in rows if p["overdue"])
    at_risk = sum(1 for p in rows if p["atRisk"])

    conn = get_db()
    today = uz_today().isoformat()
    if user and user["role"] == "lead" and not show_all:
        names = set(p["name"] for p in rows)
        acts = conn.execute(
            "SELECT project_name FROM activity WHERE substr(created_at,1,10)=?", (today,)
        ).fetchall()
        today_tasks = sum(1 for a in acts if a["project_name"] in names)
    else:
        today_tasks = conn.execute(
            "SELECT COUNT(*) AS n FROM activity WHERE substr(created_at,1,10)=?", (today,)
        ).fetchone()["n"]
    leads = conn.execute(
        "SELECT name FROM users WHERE role IN ('lead','coordinator')"
    ).fetchall()
    recent = conn.execute(
        "SELECT * FROM activity ORDER BY id DESC LIMIT 15"
    ).fetchall()

    # Joylash statistikasi (rahbar o'z loyihalari bo'yicha, admin hammasi)
    if user and user["role"] == "lead" and not show_all:
        proj_names = tuple(p["name"] for p in rows)
        if proj_names:
            ph = ",".join(["?"] * len(proj_names))
            ready_to_post = conn.execute(
                f"SELECT COUNT(*) AS n FROM videos WHERE status='qabul_qilindi' AND project IN ({ph})",
                proj_names,
            ).fetchone()["n"]
            posted_count = conn.execute(
                f"SELECT COUNT(*) AS n FROM videos WHERE status='joylandi' AND project IN ({ph})",
                proj_names,
            ).fetchone()["n"]
        else:
            ready_to_post = 0
            posted_count = 0
    else:
        ready_to_post = conn.execute(
            "SELECT COUNT(*) AS n FROM videos WHERE status='qabul_qilindi'"
        ).fetchone()["n"]
        posted_count = conn.execute(
            "SELECT COUNT(*) AS n FROM videos WHERE status='joylandi'"
        ).fetchone()["n"]

    conn.close()

    # Workload har doim BARCHA loyihalardan (faqat admin team view'da ishlatiladi)
    allrows = api_projects()

    workload = []
    for u in leads:
        mine = [p for p in allrows if p["responsible"] == u["name"]]
        workload.append({
            "name": u["name"], "total": len(mine),
            "active": sum(1 for p in mine if not p["fullyDone"]),
            "overdue": sum(1 for p in mine if p["overdue"]),
            "atRisk": sum(1 for p in mine if p["atRisk"]),
        })

    return {
        "total": total, "active": total - completed, "completed": completed,
        "overdue": overdue, "atRisk": at_risk, "todayTasks": today_tasks,
        "readyToPost": ready_to_post, "postedCount": posted_count,
        "workload": workload, "recent": [dict(r) for r in recent],
    }


def api_telegram_test():
    """Telegram ulanishini sinash uchun test xabari yuboradi."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return {"ok": False, "error": "Telegram sozlanmagan (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID yo'q)"}
    send_telegram("🤖 <b>Kadr Media Dashboard</b>\nTelegram bildirishnoma muvaffaqiyatli ulandi! ✅")
    return {"ok": True}


def api_telegram_digest():
    """Kechikkan va muddati yaqin loyihalar bo'yicha kunlik hisobot yuboradi.
    Buni bepul cron xizmati (masalan cron-job.org) har kuni chaqirishi mumkin."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return {"ok": False, "error": "Telegram sozlanmagan"}
    rows = api_projects()
    overdue = [p for p in rows if p["overdue"]]
    soon = [
        p for p in rows
        if not p["overdue"] and not p["fullyDone"]
        and p["daysLeft"] is not None and 0 <= p["daysLeft"] <= 2
    ]
    lines = [f"📊 <b>Kunlik hisobot — {uz_today().isoformat()}</b>"]
    if overdue:
        lines.append("\n⏱ <b>Kechikkan loyihalar:</b>")
        for p in overdue:
            lines.append(f"• {p['name']} — {p['responsible'] or '—'} ({abs(p['daysLeft'])} kun kechikdi)")
    if soon:
        lines.append("\n🔔 <b>Muddati yaqin (≤2 kun):</b>")
        for p in soon:
            when = "bugun" if p["daysLeft"] == 0 else f"{p['daysLeft']} kun qoldi"
            lines.append(f"• {p['name']} — {p['responsible'] or '—'} ({when})")
    if not overdue and not soon:
        lines.append("\n✅ Kechikkan yoki muddati yaqin loyiha yo'q. Zo'r!")
    send_telegram("\n".join(lines))
    return {"ok": True, "overdue": len(overdue), "soon": len(soon)}


# ============================================================
#  AUTH (login / parol)
# ============================================================
def _is_budget_user(name, conn=None):
    """Foydalanuvchi biror budjet kategoriyasiga mas'ul qilib biriktirilganmi."""
    close = conn is None
    conn = conn or get_db()
    row = conn.execute("SELECT 1 FROM budgets WHERE responsible=? LIMIT 1", (name,)).fetchone()
    if close:
        conn.close()
    return bool(row)


def public_user(u, conn=None):
    if not u:
        return None
    d = dict(u)
    d.pop("salt", None)
    d.pop("password_hash", None)
    d["hasPassword"] = True
    d["budgetUser"] = _is_budget_user(d.get("name"), conn)
    d["isScenarist"] = d.get("name") in SCENARIST_PAY
    d["crmUser"] = d.get("name") in CRM_USERS
    return d


def user_from_token(token):
    if not token:
        return None
    conn = get_db()
    row = conn.execute(
        "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?",
        (token,),
    ).fetchone()
    conn.close()
    if row and not row["active"]:
        return None
    return dict(row) if row else None


def api_login(b):
    username = (b.get("username") or "").strip().lower()
    password = b.get("password") or ""
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE lower(username) = ?", (username,)).fetchone()
    if not row or not row["password_hash"] or hash_pw(password, row["salt"]) != row["password_hash"] or not row["active"]:
        conn.close()
        return None
    token = secrets.token_hex(24)
    conn.execute(
        "INSERT INTO sessions (token, user_id, created_at) VALUES (?,?,?)",
        (token, row["id"], now_local()),
    )
    log_audit(conn, row["name"], "kirdi", "")
    conn.commit()
    conn.close()
    return {"token": token, "user": public_user(dict(row))}


def api_logout(token):
    conn = get_db()
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
    conn.close()
    return {"ok": True}


def api_change_password(user, b):
    old = b.get("old") or ""
    new = b.get("new") or ""
    if len(new) < 4:
        return {"ok": False, "error": "Yangi parol kamida 4 ta belgi bo'lsin"}
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    if hash_pw(old, row["salt"]) != row["password_hash"]:
        conn.close()
        return {"ok": False, "error": "Eski parol noto'g'ri"}
    salt = make_salt()
    conn.execute(
        "UPDATE users SET salt=?, password_hash=? WHERE id=?",
        (salt, hash_pw(new, salt), user["id"]),
    )
    conn.commit()
    conn.close()
    return {"ok": True}


def api_set_avatar(user, b):
    """Foydalanuvchi o'z avatar rasmini yuklaydi (data URL, kichraytirilgan JPEG)."""
    avatar = b.get("avatar")
    if avatar is not None and avatar != "":
        if not isinstance(avatar, str) or not avatar.startswith("data:image"):
            return {"ok": False, "error": "Rasm formati noto'g'ri"}
        if len(avatar) > 400000:  # ~300KB rasm chegarasi
            return {"ok": False, "error": "Rasm juda katta (kichikroq tanlang)"}
    conn = get_db()
    conn.execute("UPDATE users SET avatar=? WHERE id=?", (avatar or None, user["id"]))
    conn.commit()
    conn.close()
    return {"ok": True, "avatar": avatar or None}


def log_audit(conn, actor, action, detail=""):
    conn.execute(
        "INSERT INTO audit (actor, action, detail, created_at) VALUES (?,?,?,?)",
        (actor, action, detail, now_local()),
    )


def api_team():
    """Login uchun emas — boshqaruvda ishlatish uchun jamoa ro'yxati (parolsiz)."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    result = [public_user(dict(r), conn) for r in rows]
    conn.close()
    return result


# ============================================================
#  SSENARIYLAR (scripts)
# ============================================================
SCRIPT_STATUSES = ["yozilmoqda", "tasdiq_kutilmoqda", "tasdiqlandi", "qaytarildi"]


def api_scripts(user, show_all=False):
    conn = get_db()
    if user["role"] == "client":
        rows = conn.execute(
            "SELECT * FROM scripts WHERE client = ? ORDER BY id DESC",
            (user.get("client_name") or "",),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM scripts ORDER BY id DESC").fetchall()
    conn.close()
    result = [dict(r) for r in rows]
    if user["role"] == "lead" and not show_all:
        names = lead_project_names(user["name"])
        result = [r for r in result if r.get("project") in names]
    return result


def api_create_script(user, b):
    conn = get_db()
    title = b.get("title") or "Nomsiz ssenariy"
    project = b.get("project") or ""
    client = b.get("client") or ""
    author = b.get("author") or user["name"]
    sql = """INSERT INTO scripts (project_id, project, client, author, title, status, hook, story, cta, link)
             VALUES (?,?,?,?,?,?,?,?,?,?)"""
    params = (
        b.get("project_id"), project, client, author, title, "yozilmoqda",
        b.get("hook") or "", b.get("story") or "", b.get("cta") or "", b.get("link") or "",
    )
    if IS_PG:
        sid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        sid = conn.execute(sql, params).lastrowid
    conn.execute(
        "INSERT INTO script_versions (script_id, version, hook, story, cta, edited_by, created_at) VALUES (?,?,?,?,?,?,?)",
        (sid, 1, b.get("hook") or "", b.get("story") or "", b.get("cta") or "", author, now_local()),
    )
    log_audit(conn, user["name"], "ssenariy yaratdi", f"#{sid} {title}")
    conn.commit()
    row = conn.execute("SELECT * FROM scripts WHERE id=?", (sid,)).fetchone()
    conn.close()
    return dict(row)


def api_update_script(user, sid, b):
    conn = get_db()
    ex = conn.execute("SELECT * FROM scripts WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    new = {
        "title": b.get("title", ex["title"]),
        "project": b.get("project", ex["project"]),
        "client": b.get("client", ex["client"]),
        "hook": b.get("hook", ex["hook"]),
        "story": b.get("story", ex["story"]),
        "cta": b.get("cta", ex["cta"]),
        "link": b.get("link", ex["link"]),
    }
    text_changed = (new["hook"], new["story"], new["cta"]) != (ex["hook"], ex["story"], ex["cta"])
    if text_changed:
        ver = conn.execute("SELECT COUNT(*) AS n FROM script_versions WHERE script_id=?", (sid,)).fetchone()["n"] + 1
        conn.execute(
            "INSERT INTO script_versions (script_id, version, hook, story, cta, edited_by, created_at) VALUES (?,?,?,?,?,?,?)",
            (sid, ver, new["hook"], new["story"], new["cta"], user["name"], now_local()),
        )
        log_audit(conn, user["name"], "ssenariy tahrirladi", f"#{sid} v{ver}")
    conn.execute(
        "UPDATE scripts SET title=?, project=?, client=?, hook=?, story=?, cta=?, link=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (new["title"], new["project"], new["client"], new["hook"], new["story"], new["cta"], new["link"], sid),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM scripts WHERE id=?", (sid,)).fetchone()
    conn.close()
    return dict(row)


def api_script_action(user, sid, b):
    """submit | approve | return | expert — ssenariy holatini o'zgartiradi."""
    action = b.get("action")
    conn = get_db()
    ex = conn.execute("SELECT * FROM scripts WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    if action == "submit":
        conn.execute("UPDATE scripts SET status='tasdiq_kutilmoqda', updated_at=CURRENT_TIMESTAMP WHERE id=?", (sid,))
        log_audit(conn, user["name"], "ssenariy tasdiqqa yubordi", f"#{sid} {ex['title']}")
    elif action == "approve" and user["role"] in APPROVER_ROLES:
        conn.execute(
            "UPDATE scripts SET status='tasdiqlandi', approved_by=?, approved_at=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (user["name"], now_local(), sid),
        )
        log_audit(conn, user["name"], "ssenariy tasdiqladi", f"#{sid} {ex['title']}")
        send_telegram(f"📝 <b>Ssenariy tasdiqlandi</b>\n{ex['title']} — {ex['project']}\n✅ {user['name']}")
    elif action == "return" and user["role"] in APPROVER_ROLES:
        conn.execute(
            "UPDATE scripts SET status='qaytarildi', approved_by=?, approved_at=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (user["name"], now_local(), sid),
        )
        log_audit(conn, user["name"], "ssenariy qaytardi", f"#{sid} {ex['title']}")
    elif action == "expert" and user["role"] in APPROVER_ROLES:
        ok = 1 if b.get("expert_ok") else 0
        conn.execute(
            "UPDATE scripts SET expert_ok=?, expert_note=?, expert_at=? WHERE id=?",
            (ok, b.get("expert_note") or "", now_local(), sid),
        )
        log_audit(conn, user["name"], "ekspert tasdig'i", f"#{sid} {'ha' if ok else 'yoq'}")
    else:
        conn.close()
        return {"error": "Ruxsat yo'q yoki noto'g'ri amal"}
    conn.commit()
    row = conn.execute("SELECT * FROM scripts WHERE id=?", (sid,)).fetchone()
    conn.close()
    return dict(row)


def api_script_versions(sid):
    conn = get_db()
    rows = conn.execute("SELECT * FROM script_versions WHERE script_id=? ORDER BY version DESC", (sid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def api_script_stats():
    """Har bir ssenarist bo'yicha statistika."""
    conn = get_db()
    rows = conn.execute("SELECT author, status FROM scripts").fetchall()
    conn.close()
    by = {}
    for r in rows:
        a = r["author"] or "—"
        by.setdefault(a, {"author": a, "total": 0, "approved": 0, "returned": 0})
        by[a]["total"] += 1
        if r["status"] == "tasdiqlandi":
            by[a]["approved"] += 1
        if r["status"] == "qaytarildi":
            by[a]["returned"] += 1
    for v in by.values():
        v["rate"] = round(v["approved"] / v["total"] * 100) if v["total"] else 0
    return sorted(by.values(), key=lambda x: -x["total"])


# ============================================================
#  VIDEOLAR (montaj) + pul hisobi
# ============================================================
# Video ish jarayoni:
#  biriktirildi  → rahbar montajchiga biriktirdi (montajchi montaj qilishi kerak)
#  montaj_qilindi→ montajchi tugatdi → sifat nazoratiga (Said)
#  sifat_ok      → sifat nazorati o'tdi → loyiha rahbari yakuniy qabuliga
#  qabul_qilindi → rahbar qabul qildi → PUL hisoblandi → joylashga (Aisha)
#  joylandi      → SMM Instagram'ga joyladi (tugadi)
#  qaytarildi    → qaytarildi (montajchi qayta ishlaydi)
VIDEO_STATUSES = ["biriktirildi", "montaj_qilindi", "sifat_ok", "qabul_qilindi", "joylandi", "qaytarildi", "bekor_qilindi"]
DONE_STATUSES = ("qabul_qilindi", "joylandi")  # pul hisoblanadigan holatlar
SMM_ROLES = ("smm", "ceo", "coordinator")


def _editor_accepted_counts(conn):
    """Har montajyor uchun qabul qilingan video soni (haqiqiy dona — ko'rsatish uchun)."""
    counts = {}
    for r in conn.execute(
        "SELECT editor, COUNT(*) AS n FROM videos WHERE status IN ('qabul_qilindi','joylandi') GROUP BY editor"
    ).fetchall():
        counts[r["editor"] or ""] = r["n"]
    return counts


# Podcast ko'p vaqt oladi — lavozim (rank) uchun 1 podcast = PODCAST_RANK_WEIGHT video.
PODCAST_RANK_WEIGHT = 3
_RANK_POINTS_SQL = ("CASE WHEN vtype='podcast' THEN %d WHEN vtype IN " % PODCAST_RANK_WEIGHT
                    + _NO_RANK_SQL + " THEN 0 ELSE 1 END")


def _video_rank_points(v):
    """Bitta videoning lavozimga qo'shadigan ball: podcast — 3, boshqasi — 1."""
    if v.get("vtype") in FIXED_PRICE_VTYPES:
        return 0
    return PODCAST_RANK_WEIGHT if (v.get("vtype") == "podcast") else 1


def _editor_rank_points(conn):
    """Har montajyor uchun lavozim ballari (podcast=3). rank_info shu ballardan hisoblanadi."""
    pts = {}
    for r in conn.execute(
        "SELECT editor, SUM(" + _RANK_POINTS_SQL + ") AS n "
        "FROM videos WHERE status IN ('qabul_qilindi','joylandi') GROUP BY editor"
    ).fetchall():
        pts[r["editor"] or ""] = r["n"] or 0
    return pts


def _self_post_names(conn):
    """Mijoz o'zi joylaydigan loyihalar nomlari (joylash bosqichi yo'q)."""
    return {r["name"] for r in conn.execute(
        "SELECT name FROM projects WHERE self_post=1").fetchall()}


def decorate_video(d, counts, role, username, self_post_names=None):
    """Videoga montajyor lavozimini qo'shadi va pulni faqat CEO/o'z montajyoriga ko'rsatadi."""
    if self_post_names is not None:
        d["self_post"] = d.get("project") in self_post_names
    ed = d.get("editor") or ""
    cnt = eff_count(ed, counts.get(ed, 0))
    info = rank_info(cnt)
    d["editor_rank"] = info["rank_key"]
    d["editor_rank_label"] = info["rank_label"]
    d["editor_rank_icon"] = info["rank_icon"]
    own = (ed == username and is_montajchi_name(username, role))
    if role == "ceo" or own:
        # Hali qabul qilinmagan bo'lsa — lavozim+tur bo'yicha prognoz haq ko'rsatiladi
        if d.get("status") not in DONE_STATUSES:
            d["amount"] = editor_pay(cnt, d.get("vtype") or "reels")[0]
        d["pay_visible"] = True
    else:
        d["amount"] = None
        d["pay_visible"] = False
    # Deadline ma'lumoti (hali jarayonda bo'lgan videolar uchun)
    d["deadline_hours"] = DEADLINE_HOURS.get(d.get("vtype") or "reels", 24)
    if (d.get("assigned_at") or d.get("due_at")) and d.get("status") in ("biriktirildi", "montaj_qilindi", "sifat_ok", "qaytarildi"):
        deadline = _video_deadline_dt(d)
        if deadline:
            now = uz_now().replace(tzinfo=None)
            d["deadline_at"] = deadline.strftime("%Y-%m-%d %H:%M")
            d["overdue"] = now > deadline
            d["hours_left"] = round((deadline - now).total_seconds() / 3600, 1)
    return d


def api_videos(user, show_all=False):
    conn = get_db()
    role = user["role"]
    if role == "client":
        rows = conn.execute("SELECT * FROM videos WHERE client=? ORDER BY id DESC", (user.get("client_name") or "",)).fetchall()
    elif role == "editor":
        rows = conn.execute("SELECT * FROM videos WHERE editor=? ORDER BY id DESC", (user["name"],)).fetchall()
    elif role == "smm":
        # Aisha faqat qabul qilingan (joylash kutayotgan) va joylangan videolarni ko'radi
        rows = conn.execute(
            "SELECT * FROM videos WHERE status IN ('qabul_qilindi','joylandi') ORDER BY id DESC"
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM videos ORDER BY id DESC").fetchall()
    counts = _editor_rank_points(conn)
    sp = _self_post_names(conn)
    conn.close()
    result = [decorate_video(dict(r), counts, role, user["name"], sp) for r in rows]
    # SMM (joylash) — mijoz o'zi joylaydigan loyihalarni ko'rsatmaymiz
    if role == "smm":
        result = [r for r in result if not r.get("self_post")]
    if role == "lead" and not show_all:
        names = lead_project_names(user["name"])
        result = [r for r in result if r.get("project") in names]
    return result


def api_my_tasks(user):
    """Foydalanuvchining bugungi vazifalari — rolga qarab (montaj, sifat, qabul, joylash, syomka)."""
    conn = get_db()
    role = user["role"]
    name = user["name"]
    counts = _editor_rank_points(conn)
    sp = _self_post_names(conn)

    def dec(rows):
        return [decorate_video(dict(r), counts, role, name, sp) for r in rows]

    tasks = {}
    # Montaj qilish kerak (montajchi) — muddat bilan
    if is_montajchi_name(name, role):
        tasks["montaj"] = dec(conn.execute(
            "SELECT * FROM videos WHERE editor=? AND status IN ('biriktirildi','qaytarildi') ORDER BY id DESC",
            (name,)).fetchall())
    # Sifat nazorati + qabul — FAQAT Said (+ CEO). Loyiha rahbarlari tasdiqlamaydi.
    if is_qc_approver(user):
        tasks["qc"] = dec(conn.execute(
            "SELECT * FROM videos WHERE status='montaj_qilindi' ORDER BY id DESC").fetchall())
        tasks["accept"] = dec(conn.execute(
            "SELECT * FROM videos WHERE status='sifat_ok' ORDER BY id DESC").fetchall())
    # Joylash (SMM / CEO / koordinator) — mijoz o'zi joylaydiganlar bundan mustasno
    if role in SMM_ROLES:
        tasks["post"] = [v for v in dec(conn.execute(
            "SELECT * FROM videos WHERE status='qabul_qilindi' ORDER BY id DESC").fetchall())
            if not v.get("self_post")]
    # Bugungi syomkalar (operator)
    today = uz_today().isoformat()
    if name in STUDIO_OPERATORS:
        b = [dict(r) for r in conn.execute(
            "SELECT * FROM studio_bookings WHERE operator=? AND bdate=? AND (status IS NULL OR status<>'bekor_qilindi') ORDER BY start_time",
            (name, today)).fetchall()]
        s = [dict(r) for r in conn.execute(
            "SELECT * FROM shoots WHERE operator=? AND sdate=? AND (status IS NULL OR status<>'bekor_qilindi')",
            (name, today)).fetchall()]
        tasks["shoots"] = b + s
    ob_done, ob_total = _onboarding_pending(conn, user)
    conn.close()
    total = sum(len(v) for v in tasks.values())
    return {"tasks": tasks, "total": total, "name": name,
            "onboarding": {"done": ob_done, "total": ob_total}}


def api_control_center(user):
    """NAZORAT MARKAZI — CEO/rahbar uchun 'hozir nima qotib qolgan' bir ekranda.
    Menejment by exception: kechikkan montaj, muddati o'tgan/xavfli loyihalar,
    jim qolgan loyihalar, sifat nazorati navbati — egasi bilan. Rahbar faqat
    o'z loyihalari bo'yicha, CEO/koordinator hammasi."""
    conn = get_db()
    role = user["role"]
    is_admin = role in ("ceo", "coordinator")
    projects = visible_projects(user)  # rol bo'yicha ko'rinadigan (rahbar → o'ziniki)
    proj_names = set(p["name"] for p in projects)
    now = uz_now().replace(tzinfo=None)
    today = uz_today()

    # --- Kechikkan / muddati yaqin montaj ---
    vrows = [dict(r) for r in conn.execute(
        "SELECT * FROM videos WHERE status IN ('biriktirildi','qaytarildi') ORDER BY id DESC").fetchall()]
    overdue_montaj, soon_montaj = [], []
    for v in vrows:
        if not is_admin and v.get("project") not in proj_names:
            continue
        dl = _video_deadline_dt(v)
        if not dl:
            continue
        hrs = round((dl - now).total_seconds() / 3600.0, 1)
        item = {"id": v["id"], "title": v["title"], "editor": v.get("editor") or "—",
                "project": v.get("project") or "—", "hours": hrs, "vtype": v.get("vtype") or "reels"}
        if hrs < 0:
            overdue_montaj.append(item)
        elif hrs <= 6:
            soon_montaj.append(item)
    overdue_montaj.sort(key=lambda x: x["hours"])
    soon_montaj.sort(key=lambda x: x["hours"])

    # --- Loyihalar: kechikkan / xavf / jim (harakatsiz) ---
    act = {r["project_name"]: r["last"] for r in conn.execute(
        "SELECT project_name, MAX(created_at) AS last FROM activity GROUP BY project_name").fetchall()}
    overdue_proj, risk_proj, silent_proj = [], [], []
    for p in projects:
        if p["fullyDone"] or p.get("frozen"):
            continue
        nxt = next((s for s in STAGES if (p.get(s) or "") != "tayyor"), None)
        base = {"name": p["name"], "responsible": p.get("responsible") or "—",
                "daysLeft": p.get("daysLeft"), "stage": nxt}
        if p.get("overdue"):
            overdue_proj.append(base)
        elif p.get("atRisk"):
            risk_proj.append(base)
        last_d = _parse_dt(act.get(p["name"]))
        silent_days = (today - last_d.date()).days if last_d else None
        if silent_days is not None and silent_days >= 3:
            silent_proj.append({**base, "silentDays": silent_days})
    overdue_proj.sort(key=lambda x: (x["daysLeft"] if x["daysLeft"] is not None else 0))
    silent_proj.sort(key=lambda x: -x["silentDays"])

    # --- Sifat nazorati navbati (Said kutmoqda) ---
    qc_rows = [dict(r) for r in conn.execute(
        "SELECT id, title, editor, project FROM videos WHERE status='montaj_qilindi' ORDER BY id DESC").fetchall()]
    if not is_admin:
        qc_rows = [q for q in qc_rows if q.get("project") in proj_names]
    conn.close()

    # --- Kim orqada (egasi bo'yicha jamlanma) ---
    by_person = {}
    for m in overdue_montaj:
        by_person.setdefault(m["editor"], {"overdueMontaj": 0, "overdueProjects": 0})["overdueMontaj"] += 1
    for pr in overdue_proj:
        by_person.setdefault(pr["responsible"], {"overdueMontaj": 0, "overdueProjects": 0})["overdueProjects"] += 1
    people = sorted(
        [{"name": k, "overdueMontaj": v["overdueMontaj"], "overdueProjects": v["overdueProjects"],
          "total": v["overdueMontaj"] + v["overdueProjects"]} for k, v in by_person.items()],
        key=lambda x: -x["total"])

    return {
        "overdueMontaj": overdue_montaj, "soonMontaj": soon_montaj,
        "overdueProjects": overdue_proj, "atRiskProjects": risk_proj,
        "silentProjects": silent_proj, "qcBacklog": qc_rows, "byPerson": people,
        "totals": {"overdueMontaj": len(overdue_montaj), "soonMontaj": len(soon_montaj),
                   "overdueProjects": len(overdue_proj), "atRisk": len(risk_proj),
                   "silent": len(silent_proj), "qc": len(qc_rows)},
    }


def api_qc(user):
    """Sifat nazorati uchun — montaj qilingan, tasdiq kutayotgan videolar (hammasi)."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM videos WHERE status='montaj_qilindi' ORDER BY id DESC").fetchall()
    counts = _editor_rank_points(conn)
    conn.close()
    return [decorate_video(dict(r), counts, user["role"], user["name"]) for r in rows]


def api_create_video(user, b):
    """Loyiha rahbari videoni montajchiga BIRIKTIRADI."""
    conn = get_db()
    editor = b.get("editor") or ""
    title = b.get("title") or "Nomsiz video"
    vtype = b.get("vtype") if b.get("vtype") in VIDEO_TYPES else "reels"
    # Muddat: qo'lda kiritilsa — o'sha (override). Aks holda:
    #  Reels — avtomatik taqsimlanadi (kuniga 3 ta, yakshanba o'tkaziladi).
    #  Boshqa turlar (podcast/youtube) — assigned_at + soat bo'yicha (due_at bo'sh).
    # Muddatni qo'lda belgilash — FAQAT CEO. Boshqalar uchun avtomatik (avvalgidek).
    manual_due = _norm_due(b.get("due_at")) if user["role"] == "ceo" else None
    due_at = None
    if manual_due:
        due_at = manual_due
    elif vtype == "reels" and editor:
        due_at = _next_reel_slot(conn, editor, uz_today()).strftime("%Y-%m-%d %H:%M:%S")
    sql = """INSERT INTO videos (project_id, project, client, script_id, title, editor, vdate, drive_link, note, status, assigned_by, vtype, assigned_at, due_at)
             VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
    params = (
        b.get("project_id"), b.get("project") or "", b.get("client") or "", b.get("script_id"),
        title, editor, b.get("vdate") or uz_today().isoformat(),
        b.get("drive_link") or "", b.get("note") or "", "biriktirildi", user["name"], vtype, now_local(), due_at,
    )
    if IS_PG:
        vid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        vid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "video biriktirdi", f"#{vid} {title} → {editor}")
    conn.commit()
    row = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    conn.close()
    dline = (" ".join(due_at.split(" ")[:1]) if due_at else "")
    send_telegram(f"🎬 <b>Yangi montaj biriktirildi</b>\n{title}\n🎞 Tur: {VIDEO_TYPES.get(vtype, vtype)}\n👤 Montajchi: {editor}\n📁 {b.get('project') or '—'}"
                  + (f"\n⏰ Muddat: {dline}" if dline else "")
                  + f"\n👮 {user['name']}")
    return dict(row)


def api_update_video(user, vid, b):
    """Biriktirilgan videoni tahrirlash (rahbar): montajchi, tur, muddat, nom, loyiha, izoh.
    Faqat hali montaj bosqichiga o'tmagan (biriktirildi/qaytarildi) videolar."""
    if user["role"] not in APPROVER_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    ex = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    if ex["status"] not in ("biriktirildi", "qaytarildi"):
        conn.close()
        return {"error": "Bu video allaqachon montaj bosqichida — tahrirlab bo'lmaydi"}, 400
    title = (b.get("title") or ex["title"]).strip() or ex["title"]
    editor = (b.get("editor") if b.get("editor") is not None else ex["editor"]) or ex["editor"]
    vtype = b.get("vtype") if b.get("vtype") in VIDEO_TYPES else (ex.get("vtype") or "reels")
    project = b.get("project", ex["project"])
    client = b.get("client", ex["client"])
    note = b.get("note", ex["note"])
    drive = b.get("drive_link", ex["drive_link"])
    vdate = b.get("vdate") or ex["vdate"]
    # Muddat: qo'lda kiritilsa — override (FAQAT CEO); aks holda mavjud due_at saqlanadi.
    manual_due = _norm_due(b.get("due_at")) if user["role"] == "ceo" else None
    due_at = manual_due if manual_due else ex.get("due_at")
    reassigned = editor != ex["editor"]
    if reassigned:
        _montaj_sweep(conn, vid)   # oldingi montajchining muddati o'tgan bo'lsa — jarima shunda qoladi
    conn.execute(
        "UPDATE videos SET title=?, editor=?, vtype=?, project=?, client=?, note=?, drive_link=?, vdate=?, due_at=? WHERE id=?",
        (title, editor, vtype, project, client, note, drive, vdate, due_at, vid),
    )
    if reassigned:   # yangi montajchi uchun 3 kunlik hisob qaytadan boshlanadi
        conn.execute("UPDATE videos SET assigned_at=?, montaj_first_at=NULL WHERE id=?", (now_local(), vid))
    log_audit(conn, user["name"], "videoni tahrirladi", f"#{vid} {title} → {editor}")
    conn.commit()
    row = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    conn.close()
    dline = (" ".join(due_at.split(" ")[:1]) if due_at else "")
    send_telegram(f"✏️ <b>Video tahrirlandi</b>\n{title}\n🎞 {VIDEO_TYPES.get(vtype, vtype)}\n👤 Montajchi: {editor}"
                  + (f"\n⏰ Muddat: {dline}" if dline else "")
                  + f"\n👮 {user['name']}")
    return dict(row)


def api_video_action(user, vid, b):
    """Ish jarayoni amallari: montaj_done | qc_ok | qc_return | accept | return | posted."""
    action = b.get("action")
    role = user["role"]
    conn = get_db()
    ex = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)

    if action == "montaj_done" and (ex["editor"] == user["name"] or role in ADMIN_ROLES):
        conn.execute(
            "UPDATE videos SET status='montaj_qilindi', drive_link=?, note=?, montaj_at=?, "
            "montaj_first_at=COALESCE(NULLIF(montaj_first_at,''), ?) WHERE id=?",
            (b.get("drive_link") or ex["drive_link"], b.get("note") or ex["note"], now_local(), now_local(), vid),
        )
        _montaj_sweep(conn, vid)   # 3 kundan keyin tugatilgan bo'lsa — jarima yoziladi
        log_audit(conn, user["name"], "montaj tugatdi", f"#{vid} {ex['title']}")
        send_telegram(f"🎞 <b>Montaj tugatildi</b>\n{ex['title']}\n👤 {ex['editor']}\n→ Sifat nazoratiga")
    elif action == "qc_ok" and is_qc_approver(user):
        conn.execute(
            "UPDATE videos SET status='sifat_ok', qc_by=?, qc_at=? WHERE id=?",
            (user["name"], now_local(), vid),
        )
        log_audit(conn, user["name"], "sifat tasdiqladi", f"#{vid} {ex['title']}")
        send_telegram(f"🔎 <b>Sifat nazorati o'tdi</b>\n{ex['title']}\n👮 {user['name']} → qabulga")
    elif action == "qc_return" and is_qc_approver(user):
        conn.execute(
            "UPDATE videos SET status='qaytarildi', qc_by=?, qc_at=?, note=? WHERE id=?",
            (user["name"], now_local(), b.get("note") or ex["note"], vid),
        )
        log_audit(conn, user["name"], "sifat qaytardi", f"#{vid} {ex['title']}")
        send_telegram(f"↩️ <b>Sifatdan qaytarildi</b>\n{ex['title']}\n👤 {ex['editor']}\n👮 {user['name']}")
    elif action == "accept" and is_qc_approver(user):
        # Montajyor lavozimiga (shu paytgacha to'plangan lavozim ballari — podcast=3) qarab pul avtomatik
        prev_points = conn.execute(
            "SELECT SUM(" + _RANK_POINTS_SQL + ") AS n "
            "FROM videos WHERE editor=? AND status IN ('qabul_qilindi','joylandi')",
            (ex["editor"],),
        ).fetchone()["n"] or 0
        vt = ex.get("vtype") or "reels"
        amount, rk = editor_pay(eff_count(ex["editor"], prev_points), vt)
        rk_label = next((r["label"] for r in RANKS if r["key"] == rk), rk)
        now_s = now_local()
        if ex["editor"] in PROMO_UNPAID_EDITORS and _internal_kind(ex.get("project")) and vt != "podcast" \
                and now_local()[:10] >= PROMO_START:
            amount = 0   # Safari tanlovi: Studio/Media montaji — puli hisoblanmaydi
        # Deadline: kechiksa reels — pul yo'q, podcast/youtube — yarim.
        # Reelsda rejalashtirilgan due_at (3/kun taqsimot), aks holda assigned_at + soat.
        _dl = _video_deadline_dt(ex)
        _now_dt = _parse_dt(now_s)
        late = bool(_dl and _now_dt and _now_dt > _dl)
        late_note = ""
        if late:
            if vt == "reels":
                amount = 0
                late_note = " · ⏰ KECHIKKAN (pul yo'q)"
            else:
                amount = amount // 2
                late_note = " · ⏰ KECHIKKAN (yarim pul)"
        conn.execute(
            "UPDATE videos SET status='qabul_qilindi', tier=?, amount=?, approved_by=?, approved_at=?, is_late=? WHERE id=?",
            (rk, amount, user["name"], now_s, 1 if late else 0, vid),
        )
        log_audit(conn, user["name"], "video qabul qildi", f"#{vid} {ex['title']} · {VIDEO_TYPES.get(vt, vt)} · {rk_label}{late_note}")
        log_audit(conn, "Tizim", "pul hisoblandi", f"#{vid} {ex['editor']} ({rk_label}) +{amount} so'm{late_note}")
        send_telegram(
            f"✅ <b>Video QABUL QILINDI</b>\n{ex['title']}\n👤 {ex['editor']} · {rk_label}\n"
            f"💰 {VIDEO_TYPES.get(vt, vt)} — {amount:,} so'm hisoblandi{late_note}\n👮 Tasdiqladi: {user['name']}\n→ Joylashga".replace(",", " ")
        )
        # Yangi daraja (lavozim) ochilganmi — bo'lsa, alohida tabrik xabari
        new_points = prev_points + (PODCAST_RANK_WEIGHT if vt == "podcast" else 0 if vt in FIXED_PRICE_VTYPES else 1)
        old_idx = rank_for_count(eff_count(ex["editor"], prev_points))
        new_idx = rank_for_count(eff_count(ex["editor"], new_points))
        if new_idx > old_idx:
            send_telegram(_rank_up_message(ex["editor"], new_idx))
    elif action == "return" and is_qc_approver(user):
        conn.execute(
            "UPDATE videos SET status='qaytarildi', approved_by=?, approved_at=?, note=? WHERE id=?",
            (user["name"], now_local(), b.get("note") or ex["note"], vid),
        )
        log_audit(conn, user["name"], "video qaytardi", f"#{vid} {ex['title']}")
        send_telegram(f"↩️ <b>Video qaytarildi</b>\n{ex['title']}\n👤 {ex['editor']}\n👮 {user['name']}")
    elif action == "cancel" and role == "ceo":   # 2026-11-09: biriktirishni faqat CEO bekor qiladi
        _montaj_sweep(conn, vid)   # muddati o'tib bo'lgan bo'lsa, jarima bekor qilish bilan yo'qolmasin
        conn.execute(
            "UPDATE videos SET status='bekor_qilindi', note=? WHERE id=?",
            (b.get("note") or ex["note"], vid),
        )
        log_audit(conn, user["name"], "biriktirishni bekor qildi", f"#{vid} {ex['title']}")
        send_telegram(f"🚫 <b>Biriktirish bekor qilindi</b>\n{ex['title']}\n👤 {ex['editor']}\n👮 {user['name']}")
    elif action == "posted" and role in SMM_ROLES:
        conn.execute(
            "UPDATE videos SET status='joylandi', instagram_link=?, posted_by=?, posted_at=? WHERE id=?",
            (b.get("instagram_link") or ex["instagram_link"], user["name"], now_local(), vid),
        )
        log_audit(conn, user["name"], "Instagram'ga joyladi", f"#{vid} {ex['title']}")
        send_telegram(f"📷 <b>Instagram'ga joylandi</b>\n{ex['title']}\n📁 {ex['project']}\n👤 {user['name']}")
    else:
        conn.close()
        return {"error": "Ruxsat yo'q yoki noto'g'ri amal"}
    conn.commit()
    row = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    conn.close()
    return dict(row)


def api_delete_video(user, vid):
    if user["role"] not in ADMIN_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    conn.execute("DELETE FROM videos WHERE id=?", (vid,))
    log_audit(conn, user["name"], "video o'chirdi", f"#{vid}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_recompute_editor(user, editor):
    """CEO — montajchining qabul qilingan videolari summasini JORIY lavozimi
    bo'yicha qayta hisoblaydi (kechikish holati saqlanadi). Lavozim o'zgargach ishlatiladi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM videos WHERE editor=? AND status IN ('qabul_qilindi','joylandi') "
        "ORDER BY approved_at, id", (editor,)).fetchall()]
    prev_points = 0
    changed = []
    for v in rows:
        vt = v.get("vtype") or "reels"
        amount, rk = editor_pay(eff_count(editor, prev_points), vt)
        if v.get("is_late"):
            amount = 0 if vt == "reels" else amount // 2
        if (v.get("amount") or 0) != amount or (v.get("tier") or "") != rk:
            conn.execute("UPDATE videos SET amount=?, tier=? WHERE id=?", (amount, rk, v["id"]))
            changed.append({"id": v["id"], "title": v.get("title"),
                            "old": v.get("amount") or 0, "new": amount, "rank": rk})
        prev_points += _video_rank_points(v)
    log_audit(conn, user["name"], "montaj summalari qayta hisoblandi", f"{editor}: {len(changed)} video")
    conn.commit()
    conn.close()
    return {"ok": True, "editor": editor, "changed": changed}


def api_set_video_project(user, b):
    """CEO/koordinator — videolarga loyiha (yoki mijoz nomi) biriktiradi."""
    if user["role"] not in ADMIN_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    ids = b.get("ids") or []
    project = (b.get("project") or "").strip()
    if not ids:
        return {"error": "ids kerak"}, 400
    conn = get_db()
    n = 0
    for vid in ids:
        try:
            vid = int(vid)
        except (ValueError, TypeError):
            continue
        conn.execute("UPDATE videos SET project=? WHERE id=?", (project, vid))
        n += 1
    log_audit(conn, user["name"], "video loyihasi biriktirildi", f"{n} video → {project or '—'}")
    conn.commit()
    conn.close()
    return {"ok": True, "updated": n, "project": project}


def api_backfill_videos(user, b):
    """CEO — hisoblanmay qolib ketgan montajlarni kiritadi: to'g'ridan-to'g'ri
    'qabul_qilindi' holatда, joriy lavozim bo'yicha pul bilan (Telegramsiz, kechikishsiz)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    editor = (b.get("editor") or "").strip()
    items = b.get("videos") or []
    if not editor or not items:
        return {"error": "editor va videos kerak"}, 400
    conn = get_db()
    now_s = now_local()
    prev_points = conn.execute(
        "SELECT COALESCE(SUM(" + _RANK_POINTS_SQL + "),0) AS n "
        "FROM videos WHERE editor=? AND status IN ('qabul_qilindi','joylandi')",
        (editor,)).fetchone()["n"] or 0
    created = []
    for it in items:
        title = (it.get("title") or "Nomsiz").strip()
        project = (it.get("project") or "").strip()
        vt = it.get("vtype") if it.get("vtype") in VIDEO_TYPES else "reels"
        amount, rk = editor_pay(eff_count(editor, prev_points), vt)
        sql = ("INSERT INTO videos (project, title, editor, vtype, status, amount, tier, approved_by, approved_at, is_late, vdate, assigned_by) "
               "VALUES (?,?,?,?,'qabul_qilindi',?,?,?,?,0,?,?)")
        params = (project, title, editor, vt, amount, rk, user["name"], now_s, uz_today().isoformat(), user["name"])
        if IS_PG:
            vid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
        else:
            vid = conn.execute(sql, params).lastrowid
        created.append({"id": vid, "title": title, "project": project, "amount": amount})
        prev_points += PODCAST_RANK_WEIGHT if vt == "podcast" else 0 if vt in FIXED_PRICE_VTYPES else 1
    log_audit(conn, user["name"], "montaj backfill (hisoblanmagan)", f"{editor}: {len(created)} video")
    conn.commit()
    conn.close()
    return {"ok": True, "editor": editor, "created": created, "total": sum(c["amount"] for c in created)}


def _full_pay(v):
    """Videoning kechikishsiz (to'liq) haqi — saqlangan lavozim (tier) va turi bo'yicha."""
    vt = v.get("vtype") if v.get("vtype") in VIDEO_TYPES else "reels"
    tier = v.get("tier") if v.get("tier") in RANK_PRICES else "junior"
    return RANK_PRICES.get(tier, RANK_PRICES["junior"]).get(vt, 0)


def api_late_videos(user):
    """CEO — deadline o'tib puli kamaygan/hisoblanmagan qabul qilingan videolar ro'yxati."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM videos WHERE is_late=1 AND status IN ('qabul_qilindi','joylandi') "
        "ORDER BY approved_at DESC, id DESC").fetchall()]
    conn.close()
    return [{
        "id": v["id"], "title": v.get("title"), "editor": v.get("editor"),
        "project": v.get("project"), "vtype": v.get("vtype") or "reels",
        "amount": v.get("amount") or 0, "full": _full_pay(v),
        "rank": v.get("tier") or "junior", "approved_at": v.get("approved_at"),
    } for v in rows]


def api_restore_video_pay(user, vid):
    """CEO — kechikkan videoning to'liq pulini tiklaydi (is_late olib tashlanadi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    v = dict(row)
    if v["status"] not in DONE_STATUSES:
        conn.close()
        return {"error": "Faqat qabul qilingan video"}, 400
    full = _full_pay(v)
    conn.execute("UPDATE videos SET amount=?, is_late=0 WHERE id=?", (full, vid))
    log_audit(conn, user["name"], "kechikkan video puli tiklandi",
              f"#{vid} {v.get('title')} · {v.get('editor')} → {full} so'm")
    conn.commit()
    conn.close()
    send_telegram(f"💰 <b>Kechikkan video puli tiklandi</b>\n{v.get('title')}\n👤 {v.get('editor')}\n"
                  f"{full:,} so'm hisoblandi\n👮 {user['name']}".replace(",", " "))
    return {"ok": True, "amount": full}


# ============================================================
#  MONTAJCHILAR KABINETI + STATISTIKA
# ============================================================
def _volume_month_count(conn, name, ym):
    """Shu oy bonus uchun sanaladigan videolar soni (qabul qilingan; belgilangan narxli
    Claude/obloshka turlari kirmaydi; ichki videolar VOLUME_INTERNAL_INCLUDED_FROM'dan kiradi)."""
    sql = ("SELECT COUNT(*) AS c FROM videos WHERE editor=? AND approved_at LIKE ? "
           "AND status IN ('qabul_qilindi','joylandi') AND COALESCE(vtype,'reels') NOT IN " + _NO_RANK_SQL)
    if ym < VOLUME_INTERNAL_INCLUDED_FROM:
        sql += " AND " + _INTERNAL_SQL
    return conn.execute(sql, (name, ym + "%")).fetchone()["c"] or 0


def _volume_target(conn, name, ym):
    """Shu oy uchun bonus normasi: 60 + 10 × (shu oygacha bonus olingan oylar soni)."""
    y, m = (int(x) for x in MONTHLY_VOLUME_BONUS_START_DATE[:7].split("-"))
    stage = 0
    while f"{y:04d}-{m:02d}" < ym:
        t = MONTHLY_VOLUME_BONUS_TARGET + MONTHLY_VOLUME_BONUS_STEP * stage
        if _volume_month_count(conn, name, f"{y:04d}-{m:02d}") >= t:
            stage += 1
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return MONTHLY_VOLUME_BONUS_TARGET + MONTHLY_VOLUME_BONUS_STEP * stage


def editor_summary(conn, name, ym=None):
    """ym berilmasa — joriy oy. Arxiv uchun o'tgan oy ('2026-10') beriladi."""
    cur_ym = uz_now().strftime("%Y-%m")
    ym = ym or cur_ym
    vids = [dict(r) for r in conn.execute("SELECT * FROM videos WHERE editor=?", (name,)).fetchall()]
    accepted_all = [v for v in vids if v["status"] in DONE_STATUSES]
    # Daromad/to'lov — FAQAT shu oy (oylik birlik; qolgan = shu oy ishlagan − shu oy to'langan)
    accepted_m = [v for v in accepted_all if (v.get("approved_at") or "").startswith(ym)]
    montaj_earned = sum(v["amount"] or 0 for v in accepted_m)
    paid = _paid_to(conn, name, ym)
    # Oylik hajm bonusi — barcha turdagi video birga, MONTHLY_VOLUME_BONUS_TARGET
    # tagacha yetsa bir martalik qo'shimcha (compute_salary ichida SALARY
    # xodimlar uchun ham hisoblanadi — bu yerda faqat ko'rsatish/piece-rate uchun).
    vb_count = _volume_month_count(conn, name, ym)
    vb_target = _volume_target(conn, name, ym)
    vb_bonus = MONTHLY_VOLUME_BONUS_AMOUNT if (
        ym >= MONTHLY_VOLUME_BONUS_START_DATE[:7] and vb_count >= vb_target) else 0
    # Salaried montajchi (SALARYda bor) uchun "ishlagan" = TO'LIQ oylik maosh
    # (fiksa+intizom+montaj+...), aks holda (sof piece-rate) faqat montaj puli.
    reels_quota_penalty = 0
    if _salaried(name, ym):
        _sal = compute_salary(conn, name, get_usd_rate(), ym=ym)
        earned = _sal["total"] if _sal else montaj_earned
    else:
        # SALARYda yo'q (sof piece-rate) montajchilar uchun kunlik 2 reels
        # normasi jarimasi va oylik hajm bonusi compute_salary orqali emas,
        # shu yerda hisoblanadi.
        if ym < cur_ym:   # o'tgan oy — oxirgi kuni holatida
            from calendar import monthrange
            _yy, _mm = (int(x) for x in ym.split("-"))
            _qday = datetime.date(_yy, _mm, monthrange(_yy, _mm)[1])
        else:
            _qday = uz_today()
        reels_quota_penalty, _ = _reels_quota_penalty(conn, name, _qday)
        earned = (montaj_earned - reels_quota_penalty - _montaj_late_penalty(conn, name, ym)[0] + vb_bonus
                  - sum(int(m["amount"] or 0) for m in _manual_penalties(conn, name, ym)))
    by_project = {}
    for v in accepted_m:
        by_project[v["project"]] = by_project.get(v["project"], 0) + 1
    # Lavozim — butun kariyera ballari (podcast=3); "accepted" jami kariyera dona
    rank_points = sum(_video_rank_points(v) for v in accepted_all)
    rinfo = rank_info(eff_count(name, rank_points))
    return {
        "name": name,
        "videos": len(vids),
        "accepted": len(accepted_all),         # jami (kariyera) — lavozim uchun
        "acceptedMonth": len(accepted_m),      # shu oy qabul qilingan
        **rinfo,
        # montaj qilishi kerak: biriktirilgan + qaytarilgan
        "toDo": sum(1 for v in vids if v["status"] in ("biriktirildi", "qaytarildi")),
        # tasdiq jarayonida: montaj qilingan + sifat o'tgan
        "inReview": sum(1 for v in vids if v["status"] in ("montaj_qilindi", "sifat_ok")),
        "returned": sum(1 for v in vids if v["status"] == "qaytarildi"),
        "pending": sum(1 for v in vids if v["status"] in ("biriktirildi", "qaytarildi")),
        "earned": earned,
        "montajEarned": montaj_earned,
        "reelsQuotaPenalty": reels_quota_penalty,
        "montajLatePenalty": _montaj_late_penalty(conn, name, ym)[0],
        "manualPenalties": _manual_penalties(conn, name, ym),
        "monthlyVolumeCount": vb_count,
        "monthlyVolumeBonus": vb_bonus,
        "monthlyVolumeTarget": vb_target,
        "monthlyVolumeBonusAmount": MONTHLY_VOLUME_BONUS_AMOUNT,
        "paid": paid,
        "remaining": earned - paid,
        "month": ym,
        "avg": round(montaj_earned / len(accepted_m)) if accepted_m else 0,
        "byProject": [{"project": k, "count": v} for k, v in sorted(by_project.items(), key=lambda x: -x[1])],
    }


def api_editors(user):
    conn = get_db()
    _mw, _mp = _montajchi_where()
    editors = conn.execute("SELECT name, color, title, avatar, active FROM users WHERE " + _mw + " ORDER BY name", _mp).fetchall()
    result = []
    for e in editors:
        s = editor_summary(conn, e["name"])
        s["color"] = e["color"]
        s["title"] = e["title"]
        s["avatar"] = e["avatar"]
        s["active"] = e["active"]
        result.append(s)
    conn.close()
    return result


def api_editor_cabinet(user):
    """Montajchining o'z kabineti (o'zi uchun)."""
    conn = get_db()
    s = editor_summary(conn, user["name"])
    vids = [dict(r) for r in conn.execute("SELECT * FROM videos WHERE editor=? ORDER BY id DESC", (user["name"],)).fetchall()]
    pays = [dict(r) for r in conn.execute("SELECT * FROM payments WHERE editor=? ORDER BY id DESC", (user["name"],)).fetchall()]
    conn.close()
    s["videosList"] = vids
    s["payments"] = pays
    s["color"] = user.get("color")
    return s


# ============================================================
#  TO'LOVLAR
# ============================================================
def api_payments(user):
    conn = get_db()
    if user["role"] == "editor":
        rows = conn.execute("SELECT * FROM payments WHERE editor=? ORDER BY id DESC", (user["name"],)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM payments ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def api_create_payment(user, b):
    conn = get_db()
    editor = b.get("editor") or ""
    amount = int(b.get("amount") or 0)
    method, paid_from = _norm_pay_source(b, user)   # usul + qaysi hisobdan (Dilshod/Gulmira)
    pdate = b.get("pdate") or uz_today().isoformat()
    # cash_date: pul haqiqatda qo'ldan chiqqan kun. Odatda pdate bilan bir xil;
    # o'tgan oyning qolgan maoshi BUGUN to'lansa — cash_date=bugun, pdate=o'sha oy.
    cash_date = b.get("cash_date") or pdate
    sql = ("INSERT INTO payments (editor, amount, paid_by, note, pdate, paid_from, method, cash_date) "
           "VALUES (?,?,?,?,?,?,?,?)")
    params = (editor, amount, user["name"], b.get("note") or "", pdate, paid_from, method, cash_date)
    if IS_PG:
        pid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        pid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "maosh to'ladi", f"{editor} +{amount} so'm · {paid_from} {method}")
    _flag_stale_close(conn, pdate)
    conn.commit()
    conn.close()
    # Telegram'ga YUBORILMAYDI — kimning qancha maosh olayotgani umumiy guruhda
    # ko'rinmasligi kerak (audit jurnalida saqlanadi, CEO/kassa sahifasida ko'rinadi).
    return {"ok": True, "id": pid}


def api_delete_payment(user, pid):
    """CEO — xato kiritilgan maosh to'lovini o'chiradi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT editor, amount FROM payments WHERE id=?", (pid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    conn.execute("DELETE FROM payments WHERE id=?", (pid,))
    log_audit(conn, user["name"], "maosh to'lovini o'chirdi", f"#{pid} {row['editor']} −{row['amount']}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_update_payment(user, pid, b):
    """CEO — xato sanaga/summaga kiritilgan maosh to'lovini tuzatadi (masalan
    avgustga yozilib qolgan, aslida iyul oyi qolgan maoshi bo'lgan to'lov)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM payments WHERE id=?", (pid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    try:
        amount = int(b.get("amount")) if b.get("amount") not in (None, "") else row["amount"]
    except (ValueError, TypeError):
        amount = row["amount"]
    pdate = b.get("pdate") or row["pdate"]
    cash_date = b.get("cash_date") or row["cash_date"] or pdate
    method = b.get("method") if b.get("method") in ("naqt", "plastik") else row["method"]
    paid_from = b.get("paid_from") if b.get("paid_from") in ("Dilshod Khamraev", "Gulmira") else row["paid_from"]
    note = b.get("note") if "note" in b else row["note"]
    conn.execute(
        "UPDATE payments SET amount=?, pdate=?, cash_date=?, method=?, paid_from=?, note=? WHERE id=?",
        (amount, pdate, cash_date, method, paid_from, note, pid))
    log_audit(conn, user["name"], "maosh to'lovini tuzatdi",
              f"#{pid} {row['editor']} {row['pdate']}->{pdate} · {row['amount']}->{amount}")
    _flag_stale_close(conn, pdate)
    if row["pdate"] != pdate:
        _flag_stale_close(conn, row["pdate"])
    conn.commit()
    conn.close()
    return {"ok": True}


# ============================================================
#  AUDIT LOG
# ============================================================
def api_audit(limit=200):
    conn = get_db()
    rows = conn.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ============================================================
#  CEO MOLIYA PANELI
# ============================================================
def api_finance():
    conn = get_db()
    month = uz_now().strftime("%Y-%m")
    editors = api_editors({"role": "ceo"})
    total_earned = sum(e["earned"] for e in editors)
    total_paid = sum(e["paid"] for e in editors)
    # Shu oydagi xarajat (shu oy qabul qilingan videolar)
    accepted = [dict(r) for r in conn.execute("SELECT * FROM videos WHERE status IN ('qabul_qilindi','joylandi')").fetchall()]
    accepted_m = [v for v in accepted if (v["approved_at"] or "").startswith(month)]
    month_cost = sum(v["amount"] or 0 for v in accepted_m)
    # Loyiha bo'yicha montaj xarajati (SHU OY) — qaysi loyihani kimlar montaj qilgani bilan
    by_project = {}
    for v in accepted_m:
        p = v["project"] or "—"
        d = by_project.setdefault(p, {"cost": 0, "editors": {}})
        d["cost"] += v["amount"] or 0
        ed = v["editor"] or "—"
        e = d["editors"].setdefault(ed, {"count": 0, "amount": 0})
        e["count"] += 1
        e["amount"] += v["amount"] or 0
    # Kadr Media P&L: loyiha daromadi − jamoa maoshi
    rate = get_usd_rate()
    fee_rows = [dict(r) for r in conn.execute("SELECT name, monthly_fee FROM projects WHERE monthly_fee>0 AND COALESCE(frozen,0)=0 ORDER BY monthly_fee DESC").fetchall()]
    media_income = sum(p["monthly_fee"] or 0 for p in fee_rows)   # muzlatilgan loyiha daromadga kirmaydi
    payroll_total = 0
    for n in SALARY:
        s = compute_salary(conn, n, rate)
        if s:
            payroll_total += s["total"]
    payroll_total += sum(e for _n, e, _p, _s in _piece_rate_payroll(conn))
    conn.close()
    top = max(editors, key=lambda e: e["accepted"], default=None)
    return {
        "month": month,
        "totalEarned": total_earned,
        "totalPaid": total_paid,
        "totalRemaining": total_earned - total_paid,
        "monthCost": month_cost,
        "topEditor": (top["name"] if top and top["accepted"] else None),
        "topEditorVideos": (top["accepted"] if top else 0),
        "editors": editors,
        "byProject": [{"project": k, "cost": d["cost"],
                       "editors": sorted(
                           [{"name": en, "count": ev["count"], "amount": ev["amount"]}
                            for en, ev in d["editors"].items()], key=lambda x: -x["amount"])}
                      for k, d in sorted(by_project.items(), key=lambda x: -x[1]["cost"])],
        "mediaIncome": media_income,
        "payrollTotal": payroll_total,
        "mediaNet": media_income - payroll_total,
        "projectIncome": [{"name": p["name"], "fee": p["monthly_fee"]} for p in fee_rows],
    }


def api_cashflow(user):
    """CEO uchun — mijoz to'lovlari holati + umumiy pul oqimi (kirim/chiqim/sof).
    Kadr Media (mijoz oylik to'lovlari) + Kadr Studio bronlari kirim;
    payroll + studio xarajatlari chiqim."""
    conn = get_db()
    ym = uz_now().strftime("%Y-%m")
    rate = get_usd_rate()

    # --- Mijoz oylik to'lovlari (loyihalar) ---
    fee_rows = [dict(r) for r in conn.execute(
        "SELECT name, monthly_fee, responsible FROM projects WHERE monthly_fee>0 AND COALESCE(frozen,0)=0 ORDER BY monthly_fee DESC").fetchall()]   # muzlatilgan — kutilayotgan pul emas
    paid_rows = conn.execute(
        "SELECT project, COALESCE(SUM(amount),0) AS s FROM client_payments WHERE ym=? GROUP BY project",
        (ym,)).fetchall()
    paid_map = {r["project"]: (r["s"] or 0) for r in paid_rows}
    clients = []
    media_expected = 0
    media_received = 0
    for p in fee_rows:
        fee = p["monthly_fee"] or 0
        rec = paid_map.get(p["name"], 0)
        media_expected += fee
        media_received += rec
        clients.append({
            "project": p["name"],
            "responsible": p.get("responsible") or "",
            "fee": fee,
            "received": rec,
            "paid": rec >= fee and fee > 0,
        })
    media_outstanding = max(media_expected - media_received, 0)

    # --- Kadr Studio bronlari (shu oy) — paid_amount (qisman to'lovlar ham) + operator puli ---
    srows = [dict(r) for r in conn.execute(
        "SELECT amount, paid_amount, operator_pay FROM studio_bookings WHERE bdate LIKE ? "
        "AND (status IS NULL OR status<>'bekor_qilindi')", (ym + "%",)).fetchall()]
    studio_total = sum(r["amount"] or 0 for r in srows)
    studio_paid = sum(r.get("paid_amount") or 0 for r in srows)
    studio_unpaid = max(studio_total - studio_paid, 0)
    studio_op = sum(r.get("operator_pay") or 0 for r in srows)

    # --- Chiqim: payroll + studio xarajatlari (shu oy) ---
    payroll_total = 0
    payroll_paid = 0
    for n in SALARY:
        s = compute_salary(conn, n, rate)
        if s:
            payroll_total += s["total"]
            payroll_paid += s["paid"]
    for _n, _e, _p, _s in _piece_rate_payroll(conn, ym):
        payroll_total += _e
        payroll_paid += _p
    studio_exp = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS s FROM studio_expenses WHERE edate LIKE ?",
        (ym + "%",)).fetchone()["s"] or 0
    # Haqiqiy naqd chiqimi — cash_date bo'yicha (qaysi oyning maoshi ekanidan
    # qat'i nazar, pul QACHON qo'ldan chiqqan bo'lsa shu oyga tushadi). Masalan
    # avgust maoshi sentabrda to'lansa — bu summa sentabr naqd holatiga kiradi,
    # payrollPaid/payrollRemaining (yuqorida, pdate bo'yicha) esa avgustga tegishli.
    cash_payroll_out = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS s FROM payments WHERE cash_date LIKE ?",
        (ym + "%",)).fetchone()["s"] or 0
    conn.close()

    income_received = media_received + studio_paid
    income_expected = media_expected + studio_total
    expenses_total = payroll_total + studio_exp
    payroll_remaining = max(payroll_total - payroll_paid, 0)

    # --- Bo'linma P&L (double-count YO'Q: studio operator studioда, media qolganда) ---
    studio_costs = studio_op + studio_exp
    studio_net = studio_total - studio_costs
    media_cost = payroll_total - studio_op          # jamoa maoshi (studio operatorдан tashqari)
    media_net = media_expected - media_cost
    company_net = studio_net + media_net            # = income − studio_exp − payroll (2 marta emas)

    # --- Naqd holat (cash-flow) --- cash_payroll_out (cash_date) ishlatiladi,
    # payroll_paid (pdate) emas — shunda eski oy maoshi bugun to'lansa ham
    # naqd holat to'g'ri kamayadi.
    cash_out = studio_exp + cash_payroll_out        # ketgan pul (xarajat + to'langan maosh)
    cash_now = income_received - cash_out           # hozir qo'lда
    to_collect = media_outstanding + studio_unpaid  # yig'ilishi kerak
    need_for_salary = max(payroll_remaining - cash_now, 0)  # maoshга yetishi uchun yig'ilishi shart

    return {
        "month": ym,
        "clients": clients,
        "mediaExpected": media_expected,
        "mediaReceived": media_received,
        "mediaOutstanding": media_outstanding,
        "studioTotal": studio_total,
        "studioPaid": studio_paid,
        "studioUnpaid": studio_unpaid,
        "studioOperator": studio_op,
        "payrollTotal": payroll_total,
        "payrollPaid": payroll_paid,
        "payrollRemaining": payroll_remaining,
        "studioExpenses": studio_exp,
        "expensesTotal": expenses_total,
        "incomeReceived": income_received,
        "incomeExpected": income_expected,
        "netReceived": income_received - expenses_total,
        "netExpected": income_expected - expenses_total,
        # Bo'linma P&L
        "studioPL": {"income": studio_total, "operator": studio_op, "expenses": studio_exp,
                     "net": studio_net, "breakeven": studio_costs},
        "mediaPL": {"income": media_expected, "cost": media_cost, "net": media_net},
        "companyNet": company_net,
        "rate": rate,
        # Naqd holat
        "cashPayrollOut": cash_payroll_out,  # shu oy naqd chiqqan maosh (cash_date bo'yicha)
        "cashNow": cash_now,
        "toCollect": to_collect,
        "needForSalary": need_for_salary,
    }


def som(n):
    """Pul summasini o'qishли ko'rinishда: 14 450 000 so'm."""
    return "{:,}".format(int(round(n or 0))).replace(",", " ") + " so'm"


def api_advisor(user):
    """MOLIYACHI — CEO uchun avtomatik moliyaviy tahlilchi.
    Har kuni yangilanadigan holat (minus/xavf/musbat) + ogohlantirishlar +
    o'tgan oy bilan trend + oy oxiri prognoz. api_cashflow raqamlaridan foydalanadi."""
    cf = api_cashflow(user)
    ym = cf["month"]
    company_net = cf["companyNet"]
    studio = cf["studioPL"]
    media = cf["mediaPL"]
    cash_now = cf["cashNow"]
    need_salary = cf["needForSalary"]
    to_collect = cf["toCollect"]
    payroll_remaining = cf["payrollRemaining"]
    payroll_total = cf["payrollTotal"]
    studio_exp = cf["studioExpenses"]

    # --- Oy bo'yicha kunlar (prognoz uchun) ---
    from calendar import monthrange
    today = uz_now()
    dim = monthrange(today.year, today.month)[1]
    day = today.day
    frac = day / dim if dim else 1.0

    # --- O'tgan oy arxivi bilan trend ---
    py, pm = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    prev_ym = "%04d-%02d" % (py, pm)
    conn = get_db()
    prow = conn.execute("SELECT data FROM monthly_archive WHERE ym=?", (prev_ym,)).fetchone()
    conn.close()
    last = None
    if prow:
        try:
            last = json.loads(prow["data"])
        except (ValueError, TypeError):
            last = None

    alerts = []  # {level: critical|warn|good|info, icon, title, text}

    # 1) Kompaniya sof foyda — minus/musbat
    if company_net < 0:
        alerts.append({"level": "critical", "icon": "🔴",
            "title": "Kompaniya MINUSда",
            "text": "Bu oy sof natija manfiy: " + som(company_net) +
                    ". Zudlik bilan xarajatni kamaytiring yoki tushumni oshiring."})
    else:
        alerts.append({"level": "good", "icon": "🟢",
            "title": "Kompaniya foydада",
            "text": "Bu oy sof foyda: +" + som(company_net) + " (Studio " +
                    som(studio["net"]) + " + Media " + som(media["net"]) + ")."})

    # 2) Naqd — maoshга yetadimi
    if need_salary > 0:
        alerts.append({"level": "warn", "icon": "💸",
            "title": "Maoshга naqd yetmaydi",
            "text": "Qolgan maosh " + som(payroll_remaining) + ", hozir qo'lда " +
                    som(cash_now) + ". Yana kamida " + som(need_salary) +
                    " yig'ish kerak (qarzda " + som(to_collect) + ")."})
    else:
        alerts.append({"level": "good", "icon": "💵",
            "title": "Maoshга naqd yetarli",
            "text": "Qo'lда " + som(cash_now) + " — qolgan maosh " +
                    som(payroll_remaining) + " uchun yetarli."})

    # 3) Studio marjasi (yupqa foyda / zarar)
    st_inc = studio["income"] or 0
    st_net = studio["net"]
    margin = (st_net / st_inc) if st_inc else 0
    if st_net < 0:
        alerts.append({"level": "critical", "icon": "🎥",
            "title": "Kadr Studio ZARARда",
            "text": "Studio xarajati (" + som(studio["expenses"] + studio["operator"]) +
                    ") tushumдан (" + som(st_inc) + ") oshди. Sof: " + som(st_net) + "."})
    elif margin < 0.15:
        alerts.append({"level": "warn", "icon": "🎥",
            "title": "Studio foydası juda yupqa",
            "text": "Marja atigi " + str(round(margin * 100)) + "% (sof " + som(st_net) +
                    "). Xarajat/ijara yuqori — break-even " + som(studio["breakeven"]) + "."})

    # 4) Yig'ilmagan qarz katta
    if to_collect > 0 and to_collect >= payroll_remaining and payroll_remaining > 0:
        alerts.append({"level": "warn", "icon": "📥",
            "title": "Katta qarz yig'ilmagan",
            "text": som(to_collect) + " hali yig'ilmagan (mijoz + studio). " +
                    "Inkassatsiya qilinса naqd muammosi yopiladi."})

    # 5) Xarajat trendi — o'tgan oy bilan
    trend = None
    if last:
        last_payroll = last.get("payrollTotal", 0) or 0
        last_st_exp = (last.get("studio") or {}).get("expenses", 0) or 0
        # Maosh fondi (to'liq oylik) — to'g'ridan-to'g'ri taqqoslanadi
        if payroll_total > last_payroll * 1.03:
            alerts.append({"level": "warn", "icon": "📈",
                "title": "Maosh fondi oshди",
                "text": "Bu oy " + som(payroll_total) + " (o'tган oy " + som(last_payroll) +
                        ", +" + som(payroll_total - last_payroll) + ")."})
        # Studio xarajati hali oshib boradi — oy oxirigача prognoz
        proj_st_exp = round(studio_exp / frac) if frac > 0 else studio_exp
        if studio_exp > last_st_exp:
            alerts.append({"level": "warn", "icon": "📈",
                "title": "Studio xarajati o'tган oydан oshди",
                "text": "Bu oy allaqачон " + som(studio_exp) + " (o'tган oy jami " +
                        som(last_st_exp) + "). Xarajatни nazorat qiling."})
        elif proj_st_exp > last_st_exp * 1.1:
            alerts.append({"level": "info", "icon": "📊",
                "title": "Studio xarajati oshib ketishi mumkin",
                "text": "Hozircha " + som(studio_exp) + ", shu suръатда oy oxiri ~" +
                        som(proj_st_exp) + " (o'tган oy " + som(last_st_exp) + ")."})
        trend = {"prevYm": prev_ym, "prevNet": last.get("companyNet", 0),
                 "prevPayroll": last_payroll, "prevStudioExp": last_st_exp}

    # --- Oy oxiri prognoz (barcha kutilган tushum yig'ilса, xarajat shu holда) ---
    forecast_net = cf["netExpected"]

    # --- Umumiy holat ---
    if company_net < 0:
        status, status_label = "minus", "MINUSда"
    elif need_salary > 0 or st_net < 0:
        status, status_label = "xavf", "Ehtiyot bo'ling"
    else:
        status, status_label = "musbat", "Barqaror"

    # Ogohlantirishlarни jiddiylik bo'yicha tartiblash
    order = {"critical": 0, "warn": 1, "info": 2, "good": 3}
    alerts.sort(key=lambda a: order.get(a["level"], 9))

    return {
        "month": ym,
        "status": status,
        "statusLabel": status_label,
        "day": day, "daysInMonth": dim,
        "companyNet": company_net,
        "forecastNet": forecast_net,
        "payrollTotal": payroll_total,
        "cashNow": cash_now,
        "needForSalary": need_salary,
        "toCollect": to_collect,
        "studioPL": studio, "mediaPL": media,
        "alerts": alerts,
        "trend": trend,
        "hasPrev": last is not None,
    }


# ============================================================
#  KASSA — kunlik moliya yopish (sanoq + rasm) + AI moliyachi (rasmdan o'qish)
# ============================================================
def can_cash(user):
    return bool(user) and (user["role"] == "ceo" or user["name"] in ("Dilshod Khamraev", "Gulmira"))


def _ai_read_amount(data_url):
    """Rasmdan (chek/karta skrini) pul summasini o'qiydi (vision API).
    Kalit yo'q bo'lsa None (AI o'chirilgan — sanoq+math baribir ishlaydi)."""
    if not OPENAI_API_KEY or not data_url or not data_url.startswith("data:image"):
        return None
    try:
        payload = json.dumps({
            "model": OPENAI_VISION_MODEL,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": "Bu chek yoki karta balans skrini. Undagi asosiy pul summasini FAQAT butun raqamda qaytar (probel, vergul, valyuta belgisisiz). Topa olmasang 0 qaytar."},
                {"type": "image_url", "image_url": {"url": data_url}}]}],
            "max_tokens": 20, "temperature": 0,
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions", data=payload,
            headers={"Authorization": "Bearer " + OPENAI_API_KEY, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode())
        txt = resp["choices"][0]["message"]["content"]
        digits = "".join(ch for ch in txt if ch.isdigit())
        return int(digits) if digits else 0
    except Exception:
        return None


def _save_fin_image(conn, data_url, kind, ai_amount, by):
    if not data_url:
        return None
    sql = "INSERT INTO finance_images (data, kind, ai_amount, created_by, created_at) VALUES (?,?,?,?,?)"
    params = (data_url, kind, ai_amount, by, now_local())
    if IS_PG:
        return conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    return conn.execute(sql, params).lastrowid


def _ai_match_note(entered, ai_amount):
    """AI o'qigan summa kiritilgan bilan mos yoki yo'qligi haqida izoh."""
    if ai_amount is None:
        return ""
    if ai_amount == 0:
        return "🤖 AI rasmdan summani aniq o'qiy olmadi — qo'lda tekshiring"
    tol = max(1000, int(entered * 0.02))  # 2% yoki 1000 so'm chidamlilik
    if abs(ai_amount - entered) <= tol:
        return f"🤖✅ AI rasmdan {ai_amount:,} so'm o'qidi — mos".replace(",", " ")
    return f"🤖⚠️ AI rasmdan {ai_amount:,} so'm o'qidi — kiritilgan {entered:,} bilan MOS EMAS!".replace(",", " ")


def _cash_sums(conn, day):
    """Berilgan kun uchun kirim (income_ledger) va chiqim (studio xarajat + maosh + kassa xarajati)."""
    like = day + "%"
    income = conn.execute("SELECT COALESCE(SUM(amount),0) s FROM income_ledger WHERE CAST(pdate AS TEXT) LIKE ?", (like,)).fetchone()["s"] or 0
    e_studio = conn.execute("SELECT COALESCE(SUM(amount),0) s FROM studio_expenses WHERE CAST(edate AS TEXT) LIKE ?", (like,)).fetchone()["s"] or 0
    e_pay = conn.execute("SELECT COALESCE(SUM(amount),0) s FROM payments WHERE CAST(cash_date AS TEXT) LIKE ?", (like,)).fetchone()["s"] or 0
    e_cash = conn.execute("SELECT COALESCE(SUM(amount),0) s FROM cash_expense WHERE CAST(edate AS TEXT) LIKE ?", (like,)).fetchone()["s"] or 0
    return income, e_studio + e_pay + e_cash, {"studio": e_studio, "salary": e_pay, "cash": e_cash}


def api_cash_today(user):
    """Kassa — bugungi kirim/chiqim/kutilgan qoldiq + bugungi rasmli xarajatlar + yopilgan/yopilmagani."""
    conn = get_db()
    today = uz_today().isoformat()
    income, expense, br = _cash_sums(conn, today)
    last = conn.execute(
        "SELECT actual FROM daily_finance WHERE fdate<? ORDER BY fdate DESC, id DESC LIMIT 1", (today,)).fetchone()
    opening = (last["actual"] if last else 0) or 0
    expected = opening + income - expense
    closed = conn.execute("SELECT * FROM daily_finance WHERE fdate=? ORDER BY id DESC LIMIT 1", (today,)).fetchone()
    exps = [dict(r) for r in conn.execute(
        "SELECT id, amount, category, paid_to, method, paid_by, note, img, ai_note, created_by FROM cash_expense WHERE CAST(edate AS TEXT) LIKE ? ORDER BY id DESC",
        (today + "%",)).fetchall()]
    conn.close()
    stale = bool(closed) and ((closed["income"] or 0) != income or (closed["expense"] or 0) != expense)
    return {
        "date": today, "opening": opening, "income": income, "expense": expense,
        "breakdown": br, "expected": expected,
        "todayExpenses": exps, "aiOn": bool(OPENAI_API_KEY),
        "closed": dict(closed) if closed else None, "staleClose": stale,
        "canCash": can_cash(user),
    }


def api_cash_expense(user, b):
    """Kassa xarajati — MAJBURIY rasm (chek/naqt fotosi). AI rasmdan summani tekshiradi."""
    if not can_cash(user):
        return {"error": "Ruxsat yo'q"}, 403
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    if amount <= 0:
        return {"error": "Summani kiriting"}, 400
    img = b.get("image") or ""
    if not img:
        return {"error": "Chek yoki naqt pul rasmini yuklang (majburiy)"}, 400
    method = b.get("method") if b.get("method") in ("naqt", "plastik") else "naqt"
    paid_by = b.get("paid_by") if b.get("paid_by") in ("Dilshod Khamraev", "Gulmira") else user["name"]
    edate = b.get("edate") or uz_today().isoformat()
    conn = get_db()
    ai_amount = _ai_read_amount(img)
    ai_note = _ai_match_note(amount, ai_amount)
    img_id = _save_fin_image(conn, img, "expense", ai_amount, user["name"])
    conn.execute(
        "INSERT INTO cash_expense (edate, amount, category, paid_to, method, paid_by, note, img, ai_amount, ai_note, created_by, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (edate, amount, (b.get("category") or "").strip(), (b.get("paid_to") or "").strip(), method, paid_by,
         (b.get("note") or "").strip(), img_id, ai_amount, ai_note, user["name"], now_local()))
    log_audit(conn, user["name"], "kassa xarajat", f"{amount} so'm · {b.get('category') or ''} · {method}")
    _flag_stale_close(conn, edate)
    conn.commit()
    conn.close()
    send_telegram(f"💸 <b>Kassa xarajat</b>\n{amount:,} so'm · {b.get('category') or '—'}\n👤 {paid_by} · {'💳' if method=='plastik' else '💵'}\n👮 {user['name']}".replace(",", " "))
    return {"ok": True, "aiNote": ai_note}


def api_cash_expense_update(user, eid, b):
    """Kassa xarajatini tahrirlaydi — xato kiritilgan summa/kategoriya/rasm tuzatiladi."""
    if not can_cash(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM cash_expense WHERE id=?", (eid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if (row["category"] or "") == SAFARI_WALLET_CATEGORY:
        conn.close()
        return {"error": "Bu yozuv kashelyokdan boshqariladi (CEO kashelyok bo'limida o'zgartiriladi)"}, 400
    try:
        amount = int(b.get("amount")) if b.get("amount") not in (None, "") else row["amount"]
    except (ValueError, TypeError):
        amount = row["amount"]
    if amount <= 0:
        conn.close()
        return {"error": "Summani kiriting"}, 400
    method = b.get("method") if b.get("method") in ("naqt", "plastik") else row["method"]
    paid_by = b.get("paid_by") if b.get("paid_by") in ("Dilshod Khamraev", "Gulmira") else row["paid_by"]
    category = (b.get("category") if "category" in b else row["category"]) or ""
    paid_to = (b.get("paid_to") if "paid_to" in b else row["paid_to"]) or ""
    note = (b.get("note") if "note" in b else row["note"]) or ""
    edate = b.get("edate") or row["edate"]
    img_id, ai_amount, ai_note = row["img"], row["ai_amount"], row["ai_note"]
    new_img = b.get("image") or ""
    if new_img:
        ai_amount = _ai_read_amount(new_img)
        ai_note = _ai_match_note(amount, ai_amount)
        img_id = _save_fin_image(conn, new_img, "expense", ai_amount, user["name"])
    conn.execute(
        "UPDATE cash_expense SET edate=?, amount=?, category=?, paid_to=?, method=?, paid_by=?, note=?, img=?, ai_amount=?, ai_note=? WHERE id=?",
        (edate, amount, category.strip(), paid_to.strip(), method, paid_by, note.strip(), img_id, ai_amount, ai_note, eid))
    log_audit(conn, user["name"], "kassa xarajatini tahrirladi",
              f"#{eid} {row['amount']}->{amount} so'm · {category}")
    _flag_stale_close(conn, edate)
    if row["edate"] != edate:
        _flag_stale_close(conn, row["edate"])
    conn.commit()
    conn.close()
    return {"ok": True, "aiNote": ai_note}


def api_cash_expense_delete(user, eid):
    """Xato kiritilgan Kassa xarajatini o'chiradi."""
    if not can_cash(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM cash_expense WHERE id=?", (eid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if (row["category"] or "") == SAFARI_WALLET_CATEGORY:
        conn.close()
        return {"error": "Bu yozuv kashelyokdan boshqariladi (CEO kashelyok bo'limida o'chiriladi)"}, 400
    conn.execute("DELETE FROM cash_expense WHERE id=?", (eid,))
    log_audit(conn, user["name"], "kassa xarajatini o'chirdi",
              f"#{eid} {row['amount']} so'm · {row['category'] or ''}")
    _flag_stale_close(conn, row["edate"])
    conn.commit()
    conn.close()
    return {"ok": True}


def api_cash_close(user, b):
    """Kun moliya yopish — naqt sanog'i + karta balansi + rasm dalil → kutilgan bilan solishtiradi."""
    if not can_cash(user):
        return {"error": "Ruxsat yo'q"}, 403
    day = b.get("date") or uz_today().isoformat()

    def iv(k):
        try:
            return int(b.get(k) or 0)
        except (ValueError, TypeError):
            return 0
    cash_counted = iv("cash_counted")
    card_balance = iv("card_balance")
    cash_url = b.get("cash_img") or ""
    card_url = b.get("card_img") or ""
    if not card_url and not cash_url:
        return {"error": "Kamida bitta dalil rasm yuklang (naqt fotosi yoki karta skrini)"}, 400
    conn = get_db()
    income, expense, br = _cash_sums(conn, day)
    last = conn.execute("SELECT actual FROM daily_finance WHERE fdate<? ORDER BY fdate DESC, id DESC LIMIT 1", (day,)).fetchone()
    opening = (last["actual"] if last else 0) or 0
    actual = cash_counted + card_balance
    # HAR DOIM haqiqiy formula: kutilgan = ochilish + tushum − xarajat (birinchi
    # yopish uchun ham — ochilish o'zi 0 bo'ladi, shuning uchun alohida "bazaviy"
    # istisno kerak emas; bunday istisno haqiqiy farqni yashirib qo'yar edi).
    expected = opening + income - expense
    diff = actual - expected
    # AI: karta skrinidan balansni tekshirish
    ai_card = _ai_read_amount(card_url) if card_url else None
    card_note = _ai_match_note(card_balance, ai_card) if card_url else ""
    cash_id = _save_fin_image(conn, cash_url, "cash_count", None, user["name"]) if cash_url else None
    card_id = _save_fin_image(conn, card_url, "card_balance", ai_card, user["name"]) if card_url else None
    note = ((b.get("note") or "").strip() + (" " + card_note if card_note else "")).strip()
    ex = conn.execute("SELECT id FROM daily_finance WHERE fdate=?", (day,)).fetchone()
    if ex:
        conn.execute("""UPDATE daily_finance SET opening=?, income=?, expense=?, expected=?, cash_counted=?,
            card_balance=?, actual=?, diff=?, cash_img=?, card_img=?, note=?, closed_by=?, closed_at=? WHERE id=?""",
            (opening, income, expense, expected, cash_counted, card_balance, actual, diff, cash_id, card_id, note, user["name"], now_local(), ex["id"]))
    else:
        conn.execute("""INSERT INTO daily_finance (fdate, opening, income, expense, expected, cash_counted,
            card_balance, actual, diff, cash_img, card_img, note, closed_by, closed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (day, opening, income, expense, expected, cash_counted, card_balance, actual, diff, cash_id, card_id, note, user["name"], now_local()))
    log_audit(conn, user["name"], "kun moliya QAYTA yopdi (yangilandi)" if ex else "kun moliya yopdi",
              f"{day} · haqiqiy {actual} · farq {diff}")
    conn.commit()
    conn.close()
    icon = "✅" if diff == 0 else "⚠️"
    title = "Kun QAYTA yopildi" if ex else "Kun moliya yopildi"
    send_telegram(
        f"{icon} <b>{title}</b> ({day})\n"
        f"{'✅ Mos keldi' if diff==0 else '⚠️ Farq aniqlandi — CEO/Gulmira tekshiradi'}\n"
        f"👮 {user['name']}"
        # Summalar Telegram'ga YOZILMAYDI — jamoa guruhida hamma ko'radi, moliyaviy
        # raqamlar faqat Kassa sahifasida (can_cash huquqiga ega kishilarga) ko'rinadi.
    )
    return {"ok": True, "expected": expected, "actual": actual, "diff": diff, "cardNote": card_note}


def _flag_stale_close(conn, day):
    """Agar shu kun uchun Kassa ALLAQACHON yopilgan bo'lsa-yu, unga yangi pul
    harakati (tushum/xarajat) kirsa — ogohlantiradi: kun QAYTA yopilishi kerak,
    aks holda 'Umumiy kassa' eski (yopilgandagi) raqamda qolib ketadi."""
    if conn.execute("SELECT 1 FROM daily_finance WHERE fdate=?", (day,)).fetchone():
        send_telegram(
            f"⚠️ <b>Kassa: {day} allaqachon yopilgan edi</b>\n"
            f"Shu kunga yangi pul harakati kirdi — Kassa sahifasida shu kunni "
            f"<b>qayta yoping</b> (aks holda 'Umumiy kassa' eski raqamda qolib ketadi)."
        )


def api_cash_day(user, date):
    """Kassa — berilgan (o'tgan) kun uchun joriy (live) tushum/xarajat/kutilgan —
    qayta yopish uchun. api_cash_today bilan bir xil shakl, lekin istalgan sanaga."""
    if not can_cash(user):
        return {"error": "Ruxsat yo'q"}, 403
    if not date:
        return {"error": "Sana kerak"}, 400
    conn = get_db()
    income, expense, br = _cash_sums(conn, date)
    last = conn.execute(
        "SELECT actual FROM daily_finance WHERE fdate<? ORDER BY fdate DESC, id DESC LIMIT 1", (date,)).fetchone()
    opening = (last["actual"] if last else 0) or 0
    expected = opening + income - expense
    closed = conn.execute("SELECT * FROM daily_finance WHERE fdate=? ORDER BY id DESC LIMIT 1", (date,)).fetchone()
    conn.close()
    return {
        "date": date, "opening": opening, "income": income, "expense": expense,
        "breakdown": br, "expected": expected, "aiOn": bool(OPENAI_API_KEY),
        "closed": dict(closed) if closed else None,
    }


def api_cash_day_detail(day):
    """Kassa — berilgan kunning har bir kirim/chiqim yozuvi alohida-alohida
    (naqt/plastik va yozib qo'yilgan bo'lsa qaysi ustundan ekani bilan) —
    kun yopilganda haqiqiy pul mos kelmasa, sababini topish uchun."""
    conn = get_db()
    like = day + "%"
    income_rows = [dict(r) for r in conn.execute(
        "SELECT id, source_type, source_label, amount, received_by, method, pdate, note FROM income_ledger "
        "WHERE CAST(pdate AS TEXT) LIKE ? ORDER BY id", (like,)).fetchall()]
    studio_rows = [dict(r) for r in conn.execute(
        "SELECT id, amount, name, note, edate FROM studio_expenses WHERE CAST(edate AS TEXT) LIKE ? ORDER BY id",
        (like,)).fetchall()]
    pay_rows = [dict(r) for r in conn.execute(
        "SELECT id, editor, amount, method, paid_from, pdate FROM payments WHERE CAST(pdate AS TEXT) LIKE ? ORDER BY id",
        (like,)).fetchall()]
    cash_rows = [dict(r) for r in conn.execute(
        "SELECT id, amount, category, paid_to, method, paid_by, note, edate FROM cash_expense WHERE CAST(edate AS TEXT) LIKE ? ORDER BY id",
        (like,)).fetchall()]
    conn.close()
    return {"income_ledger": income_rows, "studio_expenses": studio_rows,
            "payments": pay_rows, "cash_expense": cash_rows}


def api_cash_history(user):
    """Kassa — oxirgi kunlik yopishlar (farq bilan). Har biri uchun JORIY (live)
    tushum/xarajatni ham qayta hisoblab, saqlangan qiymat bilan solishtiradi —
    farqli bo'lsa 'stale' (kun keyinroq yangi pul olib, qayta yopilishi kerak)."""
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT fdate, opening, income, expense, expected, cash_counted, card_balance, actual, diff, note, closed_by FROM daily_finance ORDER BY fdate DESC LIMIT 45").fetchall()]
    for r in rows:
        live_income, live_expense, _ = _cash_sums(conn, r["fdate"])
        r["liveIncome"] = live_income
        r["liveExpense"] = live_expense
        r["stale"] = (live_income != (r["income"] or 0)) or (live_expense != (r["expense"] or 0))
    conn.close()
    return {"days": rows}


def api_finance_image(user, iid):
    conn = get_db()
    row = conn.execute("SELECT data FROM finance_images WHERE id=?", (iid,)).fetchone()
    conn.close()
    return {"data": row["data"]} if row else {"error": "Topilmadi"}


def _has_payment_amount(b):
    """Kiritilgan tanadagi summa maydonlaridan birortasi haqiqiy pul bormi
    (naqt/plastik/dollar/amount) — 'yangi to'lov qo'shish' bilan 'bekor qilish'ni
    ajratish uchun."""
    for k in ("naqt", "plastik", "amount"):
        try:
            if max(int(b.get(k) or 0), 0) > 0:
                return True
        except (ValueError, TypeError):
            pass
    try:
        if max(float(b.get("usd_amount") or 0), 0) > 0:
            return True
    except (ValueError, TypeError):
        pass
    return False


def api_mark_client_payment(user, b):
    """CEO loyiha uchun shu oy mijoz to'lovini kiritadi. Summa berilgan bo'lsa —
    ESKI to'lovlar TEGILMAYDI, YANGI to'lov ularning USTIGA qo'shiladi (bir necha
    qisman to'lov bir oy ichida to'planishi mumkin). Summa berilmasa (bare
    {project}) — shu oy uchun barcha to'lovlar bekor qilinadi (xato tuzatish)."""
    project = (b.get("project") or "").strip()
    if not project:
        return {"error": "Loyiha kerak"}, 400
    ym = (b.get("ym") or uz_now().strftime("%Y-%m")).strip()
    conn = get_db()
    if not _has_payment_amount(b):
        # Bekor qilish — shu oy uchun kiritilgan barcha to'lovlarni o'chiradi
        rows = conn.execute("SELECT id FROM client_payments WHERE project=? AND ym=?", (project, ym)).fetchall()
        for ex in rows:
            conn.execute("DELETE FROM income_ledger WHERE source_type='client' AND source_id=?", (ex["id"],))
            conn.execute("DELETE FROM client_payments WHERE id=?", (ex["id"],))
        conn.commit()
        conn.close()
        return {"ok": True, "paid": False}
    prow = conn.execute("SELECT monthly_fee FROM projects WHERE name=?", (project,)).fetchone()
    # to'lov summasi: naqt+plastik (split, so'mda) yoki dollar (kursga qarab so'mga
    # aylantiriladi) yoki amount yoki loyiha oylik to'lovi
    def _iamt(k):
        try:
            return max(int(b.get(k) or 0), 0)
        except (ValueError, TypeError):
            return 0
    usd_note = ""
    total = _iamt("naqt") + _iamt("plastik")
    if total == 0:
        try:
            usd_amt = max(float(b.get("usd_amount") or 0), 0)
        except (ValueError, TypeError):
            usd_amt = 0
        if usd_amt > 0:
            rate = get_usd_rate()
            total = int(round(usd_amt * rate))
            usd_fmt = ("{:g}".format(usd_amt))
            rate_fmt = "{:,}".format(rate).replace(",", " ")
            usd_note = f" (${usd_fmt} × {rate_fmt} kurs)"
            method = (b.get("method") or "naqt").strip().lower()
            b = dict(b, naqt=(total if method != "plastik" else 0),
                     plastik=(total if method == "plastik" else 0))
        else:
            total = _iamt("amount") or ((prow["monthly_fee"] if prow else 0) or 0)
    sql = "INSERT INTO client_payments (project, ym, amount, pdate, note, created_by) VALUES (?,?,?,?,?,?)"
    params = (project, ym, int(total), uz_today().isoformat(), (b.get("note") or ""), user["name"])
    if IS_PG:
        cpid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        cpid = conn.execute(sql, params).lastrowid
    # daftarga naqt/plastik bo'lib yoziladi, client_payment idga bog'lanadi
    _add_income_split(conn, "client", cpid, project, b, user,
                      note="Mijoz oylik to'lovi" + usd_note, default_amount=total)
    conn.commit()
    conn.close()
    return {"ok": True, "paid": True, "amount": int(total)}


def api_client_payments(user, project):
    """CEO — shu loyihaga shu oy kiritilgan to'lovlar ro'yxati (xato kiritilganini
    topib, alohida o'chirish uchun)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    project = (project or "").strip()
    if not project:
        return {"error": "Loyiha kerak"}, 400
    ym = uz_now().strftime("%Y-%m")
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT id, amount, pdate, note, created_by FROM client_payments "
        "WHERE project=? AND ym=? ORDER BY id DESC", (project, ym)).fetchall()]
    conn.close()
    return {"payments": rows}


def api_delete_client_payment(user, cpid):
    """CEO — xato kiritilgan loyiha (mijoz) to'lovini o'chiradi: client_payments
    qatori va unga bog'liq income_ledger yozuvlari ham o'chadi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT project, amount, pdate FROM client_payments WHERE id=?", (cpid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    conn.execute("DELETE FROM income_ledger WHERE source_type='client' AND source_id=?", (cpid,))
    conn.execute("DELETE FROM client_payments WHERE id=?", (cpid,))
    _flag_stale_close(conn, row["pdate"])
    log_audit(conn, user["name"], "loyiha to'lovini o'chirdi", f"#{cpid} {row['project']} −{row['amount']}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_pay_script_debt(user, b):
    """CEO — loyihaning hali to'lanmagan ssenariy qarzini (mijoz to'laganda)
    yopadi: barcha 'client_paid=0' ssenariylarni bitta to'lov sifatida kompaniya
    kirim daftariga yozadi va 'to'landi' deb belgilaydi. Ssenaristning o'z puli
    bunga bog'liq emas — u ssenariy kiritilgan zahoti allaqachon hisoblangan."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    project = (b.get("project") or "").strip()
    if not project:
        return {"error": "Loyiha kerak"}, 400
    conn = get_db()
    key = project.lower()
    all_rows = conn.execute(
        "SELECT id, project, client_amount FROM scenarist_scripts WHERE client_amount>0 "
        "AND client_paid=0 AND (status IS NULL OR status<>'bekor_qilindi')").fetchall()
    rows = [r for r in all_rows if (r["project"] or "").strip().lower() == key]
    debt = sum(r["client_amount"] or 0 for r in rows)
    if debt <= 0:
        conn.close()
        return {"error": "Bu loyihada to'lanmagan ssenariy qarzi yo'q"}, 400
    total = _add_income_split(conn, "script", 0, project, b, user,
                              note=f"Ssenariy qarzi to'landi ({len(rows)} ta)", default_amount=debt)
    ids = [r["id"] for r in rows]
    placeholders = ",".join("?" * len(ids))
    conn.execute(f"UPDATE scenarist_scripts SET client_paid=1 WHERE id IN ({placeholders})", ids)
    log_audit(conn, user["name"], "ssenariy qarzini yopdi", f"{project} · {total} so'm ({len(rows)} ta ssenariy)")
    conn.commit()
    conn.close()
    return {"ok": True, "amount": total, "count": len(ids)}


def api_tiers():
    return TIERS


def api_ranks():
    """Lavozim tizimi: ketma-ketlik, narxlar va o'tish sharti — frontend ko'rsatishi uchun."""
    return {"ranks": RANKS, "prices": RANK_PRICES, "step": RANK_STEP}


# ------------------------------------------------------------
#  KADR STUDIO — syomka bronlari va xona daromadi
# ------------------------------------------------------------
def can_view_studio(user):
    """Studio kalendarini ko'rish — barcha loyiha rahbarlari, koordinator va CEO."""
    return bool(user) and user["role"] in ("ceo", "coordinator", "lead")


def can_edit_studio(user):
    """Studio broni kiritish/o'zgartirish — faqat Dilshod va Gulmira."""
    return bool(user) and user["name"] in STUDIO_EDIT_USERS


def can_crm(user):
    """CRM (lid) bo'limiga kirish — faqat CEO va sotuv operatorlari (CRM_USERS)."""
    return bool(user) and (user["role"] == "ceo" or user["name"] in CRM_USERS)


def _op_pay(operator, shoot_type):
    """Operator belgilangan bo'lsa — syomka turi va OPERATORGA qarab operator puli.
    Shaxsiy stavka (OPERATOR_RATES, masalan shogird Umid) bo'lsa o'sha, aks holda to'liq."""
    if not operator:
        return 0
    st = shoot_type if shoot_type in SHOOT_TYPES else "reels"
    rates = OPERATOR_RATES.get(operator)
    if rates and st in rates:
        return rates[st]
    return OPERATOR_PAY.get(st, 0)


def _promo_unpaid_shoot(operator, label, date_str):
    """Safari tanlovi: Umid'ning Kadr Studio/Media (ichki) syomkasi uchun operator puli hisoblanmaydi."""
    return bool(operator in PROMO_UNPAID_OPERATORS and _internal_kind(label)
                and (date_str or "") >= PROMO_START)


def _external_video_rate(operator):
    """Tashqi syomkada bitta video uchun operator puli (shogird — yarim)."""
    return EXTERNAL_VIDEO_PAY_TRAINEE if operator in OPERATOR_RATES else EXTERNAL_VIDEO_PAY


def _shoot_op_pay(operator, room, shoot_type, video_count):
    """Syomka operator puli.
    TASHQI (boshqa joy) + REELS — har video uchun (video_count × stavka).
    Boshqa hollarda (studio, yoki tashqi podcast/youtube/vebinar) — turga qarab flat (_op_pay)."""
    if not operator:
        return 0
    if room == "tashqi" and shoot_type == "reels":
        return int(video_count or 0) * _external_video_rate(operator)
    return _op_pay(operator, shoot_type)


def _zero_promo_unpaid_shoots(conn):
    """PROMO_UNPAID_OPERATORS ning tanlov davridagi (PROMO_START dan) Kadr Studio/Media ichki syomkalari
    uchun avval hisoblangan operator pulini 0 ga tushiradi (idempotent)."""
    for op in PROMO_UNPAID_OPERATORS:
        for r in conn.execute("SELECT id, project, sdate FROM shoots WHERE operator=? AND operator_pay>0 AND sdate>=?",
                              (op, PROMO_START)).fetchall():
            if _promo_unpaid_shoot(op, r["project"], r["sdate"]):
                conn.execute("UPDATE shoots SET operator_pay=0 WHERE id=?", (r["id"],))
                log_audit(conn, "Tizim", "ichki syomka operator puli 0 ga tushirildi (tanlov qoidasi)", f"#{r['id']} {op} · {r['project']} · {r['sdate']}")
        for r in conn.execute("SELECT id, client_name, bdate FROM studio_bookings WHERE operator=? AND operator_pay>0 AND bdate>=?",
                              (op, PROMO_START)).fetchall():
            if _promo_unpaid_shoot(op, r["client_name"], r["bdate"]):
                conn.execute("UPDATE studio_bookings SET operator_pay=0 WHERE id=?", (r["id"],))


def _backfill_operator_pay(conn):
    """Operator stavkasi (shaxsga bog'liq) o'zgargach — maxsus stavkali operatorlarning
    mavjud bron/syomkalaridagi operator_pay ni joriy _op_pay bo'yicha qayta hisoblaydi.
    Idempotent: har boshlanishda kanonik qiymatga keltiradi."""
    for op in OPERATOR_RATES:
        for r in conn.execute("SELECT id, shoot_type, client_name, bdate FROM studio_bookings WHERE operator=?", (op,)).fetchall():
            pay = 0 if _promo_unpaid_shoot(op, r["client_name"], r["bdate"]) else _op_pay(op, r["shoot_type"])
            conn.execute("UPDATE studio_bookings SET operator_pay=? WHERE id=?", (pay, r["id"]))
        # Faqat studio (white/black) syomkalar — tashqi (per-video) pulga TEGMAYMIZ
        for r in conn.execute("SELECT id, shoot_type, project, sdate FROM shoots WHERE operator=? AND room IN ('white','black')", (op,)).fetchall():
            pay = 0 if _promo_unpaid_shoot(op, r["project"], r["sdate"]) else _op_pay(op, r["shoot_type"])
            conn.execute("UPDATE shoots SET operator_pay=? WHERE id=?", (pay, r["id"]))


def _apply_vebinar_rate_change(conn):
    """Vebinar operator puli o'zgargach (VEBINAR_RATE_CHANGE_DATE) — shu sanadan keyingi, avval
    eski summada yozilgan vebinar bron/syomkalarini joriy _op_pay bo'yicha yangilaydi.
    Operator belgilanmagan yoki puli 0 (Safari ichki syomka) bo'lganlarga tegmaydi. Idempotent."""
    for r in conn.execute("SELECT id, operator FROM studio_bookings WHERE shoot_type='vebinar' AND operator<>'' "
                          "AND operator_pay>0 AND bdate>=?", (VEBINAR_RATE_CHANGE_DATE,)).fetchall():
        conn.execute("UPDATE studio_bookings SET operator_pay=? WHERE id=?", (_op_pay(r["operator"], "vebinar"), r["id"]))
    for r in conn.execute("SELECT id, operator FROM shoots WHERE shoot_type='vebinar' AND operator<>'' "
                          "AND operator_pay>0 AND room IN ('white','black') AND sdate>=?", (VEBINAR_RATE_CHANGE_DATE,)).fetchall():
        conn.execute("UPDATE shoots SET operator_pay=? WHERE id=?", (_op_pay(r["operator"], "vebinar"), r["id"]))


def _calc_hours(start, end):
    """HH:MM dan HH:MM gacha soatlar (yarim soat aniqlikda)."""
    try:
        sh, sm = (int(x) for x in start.split(":")[:2])
        eh, em = (int(x) for x in end.split(":")[:2])
        mins = (eh * 60 + em) - (sh * 60 + sm)
        if mins <= 0:
            mins += 24 * 60  # yarim tunni kesib o'tsa
        return round(mins / 60, 2)
    except (ValueError, AttributeError):
        return 0


def _mins(t):
    """'HH:MM' -> daqiqa. Noto'g'ri bo'lsa None."""
    try:
        h, m = (int(x) for x in (t or "").split(":")[:2])
        return h * 60 + m
    except (ValueError, AttributeError):
        return None


def _overlap(s1, e1, s2, e2):
    """Ikki vaqt oralig'i (HH:MM) kesishadimi. Har qanday ustma-ustlik = True."""
    a1, b1, a2, b2 = _mins(s1), _mins(e1), _mins(s2), _mins(e2)
    if None in (a1, b1, a2, b2):
        return False
    return a1 < b2 and a2 < b1


def _room_conflict(conn, room, sdate, start, end, exc_studio=None, exc_shoot=None):
    """Xona (white/black) shu sana+vaqtda band bo'lsa — bandlik ma'lumotini qaytaradi
    (ham studio_bookings, ham shoots). Tashqi/vaqtsiz bo'lsa — None (cheklov yo'q)."""
    if room not in ("white", "black") or not start or not end:
        return None
    for r in conn.execute(
            "SELECT id, client_name, start_time, end_time FROM studio_bookings "
            "WHERE room=? AND bdate=? AND (status IS NULL OR status<>'bekor_qilindi')",
            (room, sdate)).fetchall():
        if exc_studio and r["id"] == exc_studio:
            continue
        if _overlap(start, end, r["start_time"], r["end_time"]):
            return {"who": r["client_name"] or "Kadr Studio broni", "start": r["start_time"],
                    "end": r["end_time"], "src": "Kadr Studio"}
    for r in conn.execute(
            "SELECT id, project, start_time, end_time FROM shoots "
            "WHERE room=? AND sdate=? AND (status IS NULL OR status<>'bekor_qilindi')",
            (room, sdate)).fetchall():
        if exc_shoot and r["id"] == exc_shoot:
            continue
        if _overlap(start, end, r["start_time"], r["end_time"]):
            return {"who": r["project"] or "Kadr Media syomkasi", "start": r["start_time"],
                    "end": r["end_time"], "src": "Kadr Media"}
    return None


def _conflict_msg(c):
    return (f"⛔ Bu xona shu vaqtda band: {c['src']} · {c['who']} "
            f"({(c['start'] or '')[:5]}–{(c['end'] or '')[:5]}). Boshqa vaqt yoki xona tanlang.")


def api_studio(user):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM studio_bookings ORDER BY bdate DESC, start_time"
    ).fetchall()
    # Har bronning to'lov yozuvlari (daftardan — kim/naqt-plastik/sana)
    pays = {}
    for p in conn.execute(
            "SELECT id, source_id, amount, received_by, method, pdate, note FROM income_ledger "
            "WHERE source_type='studio' ORDER BY id").fetchall():
        pays.setdefault(p["source_id"], []).append(dict(p))
    # Kadr Media syomkalari — XONA (white/black) ishlatilganlari studio kalendarida ham
    # ko'rinadi (source='media', ko'k). Tashqi ("boshqa joy") bu yerda ko'rinmaydi.
    media_rows = conn.execute(
        "SELECT * FROM shoots WHERE room IN ('white','black') ORDER BY sdate DESC, start_time").fetchall()
    conn.close()
    bookings = []
    for r in rows:
        d = dict(r)
        d["ledger"] = pays.get(d["id"], [])
        d["source"] = "studio"
        bookings.append(d)
    for r in media_rows:
        s = dict(r)
        bookings.append({
            "id": s["id"], "source": "media", "bdate": s.get("sdate"), "sdate": s.get("sdate"),
            "start_time": s.get("start_time") or "", "end_time": s.get("end_time") or "",
            "room": s.get("room") or "", "operator": s.get("operator") or "",
            "shoot_type": s.get("shoot_type") or "reels", "client_name": s.get("project") or "",
            "project": s.get("project") or "", "operator_pay": s.get("operator_pay") or 0,
            "status": s.get("status") or "active", "note": s.get("note") or "",
            "amount": 0, "paid": 1, "paid_amount": 0, "ledger": [],
        })
    return {
        "rooms": STUDIO_ROOMS,
        "operators": list(STUDIO_OPERATORS),
        "shootTypes": SHOOT_TYPES,
        "operatorPay": OPERATOR_PAY,
        "operatorRates": OPERATOR_RATES,
        "methods": list(INCOME_METHODS),
        "receivers": list(INCOME_RECEIVERS),
        "canFinance": can_edit_studio(user),
        "canEdit": can_edit_studio(user),
        "me": user["name"],
        "bookings": bookings,
    }


def api_delete_income(user, lid):
    """Daftardagi bitta to'lov yozuvini o'chirish — manba bronning paid'i qayta hisoblanadi."""
    if not can_edit_studio(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT source_type, source_id, pdate FROM income_ledger WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    conn.execute("DELETE FROM income_ledger WHERE id=?", (lid,))
    if row["source_type"] == "studio" and row["source_id"]:
        _recalc_studio_paid(conn, row["source_id"])
    _flag_stale_close(conn, row["pdate"])
    log_audit(conn, user["name"], "to'lov yozuvi o'chirdi", f"ledger #{lid}")
    conn.commit()
    conn.close()
    return {"ok": True}


# ============================================================
#  CRM — SOTUV LIDLARI (Nodira, sotuv operatori)
# ============================================================
def api_create_lead(user, b):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    name = (b.get("name") or "").strip()
    if not name:
        return {"error": "Ism/kompaniya nomi kerak"}, 400
    source = b.get("source") if b.get("source") in LEAD_SOURCES else "boshqa"
    try:
        value_estimate = max(int(b.get("value_estimate") or 0), 0)
    except (ValueError, TypeError):
        value_estimate = 0
    # CEO uchun standart: o'ziga emas, sotuv operatoriga biriktiriladi (CEO odatda
    # lidni O'ZI yuritmaydi, sotuvchiga topshiradi) — agar aniq belgilamasa.
    default_assignee = CRM_USERS[0] if CRM_USERS else user["name"]
    assigned_to = user["name"] if user["role"] != "ceo" else ((b.get("assigned_to") or "").strip() or default_assignee)
    conn = get_db()
    now = now_local()
    sql = ("INSERT INTO leads (name, phone, source, stage, value_estimate, assigned_to, created_by, created_at, updated_at) "
           "VALUES (?,?,?,?,?,?,?,?,?)")
    params = (name, (b.get("phone") or "").strip(), source, "yangi", value_estimate, assigned_to, user["name"], now, now)
    if IS_PG:
        lid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        lid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "yangi lid qo'shdi", name)
    conn.commit()
    row = dict(conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone())
    conn.close()
    thread_id = int(CRM_TOPIC_ID) if CRM_TOPIC_ID.isdigit() else None
    send_telegram(
        f"🆕 <b>Yangi lid qo'shildi</b>\n👤 {name}\n📍 {LEAD_SOURCES.get(source, source)}\n"
        f"{_telegram_mention(assigned_to)} — CRM'da ko'ring.",
        thread_id=thread_id)
    return row


# ============================================================
#  OCHIQ LID FORMA — premium landing sayt (auth yo'q)
# ============================================================
PUBLIC_BUDGETS = {
    "lt500":  ("$500 dan kam", 0),
    "1500":   ("$1 500 – 2 000", 1500),
    "4000":   ("$4 000+", 4000),
}
PUBLIC_WHEN = {"now": "Darhol", "month": "1 oy ichida", "later": "Keyinroq / o'rganyapman"}
PUBLIC_TYPES = {"personal": "Shaxsiy brend", "company": "Kompaniya brendi"}
_PUBLIC_HITS = {}


def api_public_lead(b, ip):
    """Saytdagi formadan lid. Spam himoyasi: honeypot + IP bo'yicha limit (10 daqiqada 3 ta)."""
    if (b.get("website") or "").strip():          # honeypot — bot to'ldirgan
        return {"ok": True}
    now_t = time.time()
    hits = [t for t in _PUBLIC_HITS.get(ip, []) if now_t - t < 600]
    if len(hits) >= 3:
        return {"error": "Juda ko'p urinish. Birozdan keyin qayta yuboring."}, 429
    clip = lambda k, n=120: (str(b.get(k) or "")).strip()[:n]
    name, phone = clip("name", 80), clip("phone", 30)
    digits = re.sub(r"\D", "", phone)
    if len(name) < 2 or len(digits) < 9:
        return {"error": "Ism va telefon raqamini to'g'ri kiriting."}, 400
    hits.append(now_t)
    _PUBLIC_HITS[ip] = hits
    if b.get("kind") == "akademiya":
        return _public_lead_akademiya(name, phone, clip("interest", 60), clip("utm", 200))
    budget_label, value = PUBLIC_BUDGETS.get(b.get("budget"), ("—", 0))
    when = PUBLIC_WHEN.get(b.get("when"), "—")
    btype = PUBLIC_TYPES.get(b.get("brand_type"), "—")
    field, insta = clip("field"), clip("instagram")
    utm = clip("utm", 200)
    hot = b.get("budget") in ("1500", "4000") and b.get("when") in ("now", "month")
    low = b.get("budget") == "lt500"
    tag = "🔥 ISSIQ" if hot else ("⚪️ past byudjet" if low else "🟡 o'rta")
    assigned_to = CRM_USERS[0] if CRM_USERS else "Dilshod Khamraev"
    conn = get_db()
    now = now_local()
    sql = ("INSERT INTO leads (name, phone, source, stage, value_estimate, assigned_to, created_by, created_at, updated_at) "
           "VALUES (?,?,?,?,?,?,?,?,?)")
    params = (name, phone, "sayt", "yangi", value, assigned_to, "Sayt", now, now)
    if IS_PG:
        lid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        lid = conn.execute(sql, params).lastrowid
    note = (f"{tag}\nBrend turi: {btype}\nSoha: {field or '—'}\nInstagram: {insta or '—'}\n"
            f"Oylik byudjet: {budget_label}\nQachon: {when}" + (f"\nUTM: {utm}" if utm else ""))
    conn.execute("INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                 (lid, "note", note, "Sayt", now))
    log_audit(conn, "Sayt", "saytdan yangi lid", name)
    conn.commit()
    conn.close()
    thread_id = int(CRM_TOPIC_ID) if CRM_TOPIC_ID.isdigit() else None
    esc_ = lambda x: html.escape(x or "—")
    send_telegram(
        f"🆕 <b>Saytdan yangi lid</b> {tag}\n👤 {esc_(name)}\n📞 {esc_(phone)}\n"
        f"🏷 {esc_(btype)} · {esc_(field)}\n📸 {esc_(insta)}\n💰 {esc_(budget_label)} · ⏱ {esc_(when)}\n"
        f"{_telegram_mention(assigned_to)} — CRM'da ko'ring.",
        thread_id=thread_id)
    return {"ok": True}


AKADEMIYA_PRICE = 5_000_000
AKADEMIYA_TOPIC_ID = os.environ.get("AKADEMIYA_TOPIC_ID", "24567").strip()   # Telegram "LID AKADEMIYA" topigi


def _public_lead_akademiya(name, phone, interest, utm):
    """Kadr Akademiya kurs saytidan lid (kind=akademiya). Madina keyin shu lidni raqami bo'yicha topadi."""
    assigned_to = AKADEMIYA_LEAD_USER
    conn = get_db()
    now = now_local()
    sql = ("INSERT INTO leads (name, phone, source, stage, value_estimate, assigned_to, created_by, created_at, updated_at) "
           "VALUES (?,?,?,?,?,?,?,?,?)")
    params = (name, phone, "akademiya", "yangi", AKADEMIYA_PRICE, assigned_to, "Akademiya sayti", now, now)
    if IS_PG:
        lid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        lid = conn.execute(sql, params).lastrowid
    note = (f"🎓 Kadr Akademiya kursi (5 mln, 1-dekabr)\nQiziqqan yo'nalish: {interest or '—'}"
            + (f"\nUTM: {utm}" if utm else ""))
    conn.execute("INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                 (lid, "note", note, "Akademiya sayti", now))
    log_audit(conn, "Akademiya sayti", "kurs saytidan yangi lid", name)
    conn.commit()
    conn.close()
    thread_id = int(AKADEMIYA_TOPIC_ID) if AKADEMIYA_TOPIC_ID.isdigit() else None
    esc_ = lambda x: html.escape(x or "—")
    send_telegram(
        f"🎓 <b>Kadr Akademiya — yangi lid</b>\n👤 {esc_(name)}\n📞 {esc_(phone)}\n"
        f"🎯 {esc_(interest)}\n{_telegram_mention(assigned_to)} — CRM'da ko'ring.",
        thread_id=thread_id)
    return {"ok": True}


# ------------------------------------------------------------
#  Kadr Studio — Meta (Instagram) lid-forma → Make.com → shu yer
# ------------------------------------------------------------
DASHBOARD_PUBLIC_URL = os.environ.get("DASHBOARD_PUBLIC_URL", "https://kadr-media.onrender.com").strip().rstrip("/")
STUDIO_LEAD_TOKEN = os.environ.get("STUDIO_LEAD_TOKEN", "").strip()
# Token o'zi emas, faqat sha256 xeshi (env bo'lmasa ham ishlaydi; tokenni tiklab bo'lmaydi)
STUDIO_LEAD_TOKEN_SHA256 = os.environ.get("STUDIO_LEAD_TOKEN_SHA256", "a6a0e3af993e024a86dbd99aaab0e4914c746faa076015cc336063c93e5e865d").strip()
STUDIO_TOPIC_ID = os.environ.get("STUDIO_TOPIC_ID", "22143").strip()   # Telegram "kadr studio lid" topigi
STUDIO_PRICE_USD = 300
_STUDIO_SKIP = {"name", "phone", "k", "token", "full_name", "phone_number"}


def api_studio_lead(tok, b):
    """Make.com Meta lid-formadan yuboradi: name, phone + forma javoblari (istalgan kalitlar).
    IP limit yo'q (Make IP'lari umumiy) — o'rniga STUDIO_LEAD_TOKEN. Bir raqam 3 kunda faqat 1 marta."""
    t = str(tok or "")
    ok = bool(STUDIO_LEAD_TOKEN) and hmac.compare_digest(t, STUDIO_LEAD_TOKEN)
    if not ok and len(t) >= 24 and STUDIO_LEAD_TOKEN_SHA256:
        ok = hmac.compare_digest(hashlib.sha256(t.encode()).hexdigest(), STUDIO_LEAD_TOKEN_SHA256)
    if not ok:
        return {"error": "token"}, 403
    if str(b.get("kind") or "").strip().lower() == "akademiya":
        return _meta_lead_akademiya(b)
    clip = lambda v, n=200: str(v or "").strip()[:n]
    name = clip(b.get("name") or b.get("full_name"), 80) or "Instagram lid"
    phone = clip(b.get("phone") or b.get("phone_number"), 30)
    digits = re.sub(r"\D", "", phone)
    extras = [(clip(k, 60), clip(v)) for k, v in b.items()
              if k not in _STUDIO_SKIP and clip(v)][:12]
    thread = int(STUDIO_TOPIC_ID) if STUDIO_TOPIC_ID.isdigit() else None
    # Meta Lead Ads Testing Tool: "<test lead: dummy data for ...>" — CRM'ga yozmaymiz, faqat zanjir ishlashini ko'rsatamiz
    if "dummy data" in (name + phone).lower() or "test lead" in (name + phone).lower():
        send_telegram("🧪 <b>Kadr Studio — Meta test lidi keldi</b>\nZanjir ishlayapti: Instagram forma → Make → Dashboard. "
                      "CRM'ga yozilmadi (test).", thread_id=thread)
        return {"ok": True, "test": True}
    # Diqqat: 4xx qaytarmaymiz — Make xatoda ssenariyni o'chirib qo'yadi. G'alati raqamli lid ham saqlanadi.
    bad_phone = len(digits) < 9
    conn = get_db()
    now = now_local()
    tail = digits[-9:]
    since = (uz_now() - datetime.timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")
    dup = conn.execute("SELECT id, phone FROM leads WHERE source='kadr_studio' AND created_at >= ?",
                       (since,)).fetchall()
    if not bad_phone and any(re.sub(r"\D", "", r["phone"] or "")[-9:] == tail for r in dup):
        conn.close()
        return {"ok": True, "duplicate": True}
    assigned_to = CRM_USERS[0] if CRM_USERS else "Dilshod Khamraev"
    value = STUDIO_PRICE_USD * get_usd_rate()
    sql = ("INSERT INTO leads (name, phone, source, stage, value_estimate, assigned_to, created_by, created_at, updated_at) "
           "VALUES (?,?,?,?,?,?,?,?,?)")
    params = (name, phone, "kadr_studio", "yangi", value, assigned_to, "Instagram forma", now, now)
    if IS_PG:
        lid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        lid = conn.execute(sql, params).lastrowid
    note = "🎬 Kadr Studio — Instagram yuritish ($300/oy)\n" + "\n".join(f"{k}: {v}" for k, v in extras)
    conn.execute("INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                 (lid, "note", note, "Instagram forma", now))
    log_audit(conn, "Instagram forma", "Kadr Studio yangi lid", name)
    conn.commit()
    conn.close()
    esc_ = lambda x: html.escape(x or "—")
    lines = "".join(f"\n▫️ {esc_(k)}: <b>{esc_(v)}</b>" for k, v in extras)
    send_telegram(
        f"🎬 <b>Kadr Studio — yangi lid keldi!</b>\n👤 {esc_(name)}\n📞 {esc_(phone)}"
        f"{' ⚠️ <i>raqam to‘liq emas</i>' if bad_phone else ''}{lines}\n\n"
        f"@musfira_25 — lid keldi, tezroq qo'ng'iroq qiling 📲",
        thread_id=thread,
        buttons=[("📋 CRMda ochish", f"{DASHBOARD_PUBLIC_URL}/#crm-{lid}")], fallback=True)
    return {"ok": True}


def _meta_lead_akademiya(b):
    """Kadr Akademiya — Meta lid-forma → Make.com (kind=akademiya, Studio tokeni bilan).
    Hakimaga biriktiriladi, Telegram "LID AKADEMIYA" topigiga. Bir raqam 3 kunda 1 marta."""
    clip = lambda v, n=200: str(v or "").strip()[:n]
    name = clip(b.get("name") or b.get("full_name"), 80) or "Instagram lid"
    phone = clip(b.get("phone") or b.get("phone_number"), 30)
    digits = re.sub(r"\D", "", phone)
    extras = [(clip(k, 60), clip(v)) for k, v in b.items()
              if k not in _STUDIO_SKIP and k != "kind" and clip(v)][:12]
    thread = int(AKADEMIYA_TOPIC_ID) if AKADEMIYA_TOPIC_ID.isdigit() else None
    if "dummy data" in (name + phone).lower() or "test lead" in (name + phone).lower():
        send_telegram("🧪 <b>Kadr Akademiya — Meta test lidi keldi</b>\nZanjir ishlayapti: Instagram forma → Make → Dashboard. "
                      "CRM'ga yozilmadi (test).", thread_id=thread)
        return {"ok": True, "test": True}
    bad_phone = len(digits) < 9
    conn = get_db()
    now = now_local()
    since = (uz_now() - datetime.timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")
    dup = conn.execute("SELECT id, phone FROM leads WHERE source='akademiya' AND created_at >= ?",
                       (since,)).fetchall()
    if not bad_phone and any(re.sub(r"\D", "", r["phone"] or "")[-9:] == digits[-9:] for r in dup):
        conn.close()
        return {"ok": True, "duplicate": True}
    assigned_to = AKADEMIYA_LEAD_USER
    sql = ("INSERT INTO leads (name, phone, source, stage, value_estimate, assigned_to, created_by, created_at, updated_at) "
           "VALUES (?,?,?,?,?,?,?,?,?)")
    params = (name, phone, "akademiya", "yangi", AKADEMIYA_PRICE, assigned_to, "Instagram forma", now, now)
    if IS_PG:
        lid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        lid = conn.execute(sql, params).lastrowid
    note = "🎓 Kadr Akademiya — AI kursi (Meta reklama formasi)" + "".join(f"\n{k}: {v}" for k, v in extras)
    conn.execute("INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                 (lid, "note", note, "Instagram forma", now))
    log_audit(conn, "Instagram forma", "Kadr Akademiya yangi lid", name)
    conn.commit()
    conn.close()
    esc_ = lambda x: html.escape(x or "—")
    lines = "".join(f"\n▫️ {esc_(k)}: <b>{esc_(v)}</b>" for k, v in extras)
    send_telegram(
        f"🎓 <b>Kadr Akademiya — yangi lid keldi!</b>\n👤 {esc_(name)}\n📞 {esc_(phone)}"
        f"{' ⚠️ <i>raqam to‘liq emas</i>' if bad_phone else ''}{lines}\n\n"
        f"@Hakima_Anvarovna — lid keldi, tezroq qo'ng'iroq qiling 📲",
        thread_id=thread,
        buttons=[("📋 CRMda ochish", f"{DASHBOARD_PUBLIC_URL}/#crm-{lid}")], fallback=True)
    return {"ok": True}


# ------------------------------------------------------------
#  AI operator "Madina" (ElevenLabs Agents) — CRM ulanishi
# ------------------------------------------------------------
AI_OPERATOR_TOKEN = os.environ.get("AI_OPERATOR_TOKEN", "").strip()
ELEVENLABS_WEBHOOK_SECRET = os.environ.get("ELEVENLABS_WEBHOOK_SECRET", "").strip()
AI_OPERATOR_NAME = "Madina AI"
# Madina qo'yadigan natija → CRM bosqichi. "mijoz" ni HECH QACHON AI qo'ymaydi (faqat to'lovdan keyin Gulro).
AI_OUTCOME_STAGE = {
    "javob_yoq": None, "boglanildi": "boglanildi", "qayta_qongiroq": "boglanildi",
    "qiziqdi": "qiziqdi", "tolovga_tayyor": "taklif", "rad": "rad", "bezovta_qilmang": "rad",
}
AI_OUTCOME_LABEL = {
    "javob_yoq": "📵 Javob yo'q", "boglanildi": "📞 Gaplashildi", "qayta_qongiroq": "⏰ Qayta qo'ng'iroq",
    "qiziqdi": "🔥 Qiziqdi", "tolovga_tayyor": "💰 To'lovga tayyor", "rad": "❌ Rad etdi",
    "bezovta_qilmang": "⛔️ Bezovta qilmang",
}
_STAGE_RANK = {"yangi": 0, "boglanildi": 1, "qiziqdi": 2, "taklif": 3, "mijoz": 4}


def _ai_token_ok(tok):
    return bool(AI_OPERATOR_TOKEN) and hmac.compare_digest(str(tok or ""), AI_OPERATOR_TOKEN)


def _ai_find_or_create_lead(conn, phone, name, now):
    """Telefonning oxirgi 9 raqami bo'yicha lidni topadi, bo'lmasa yaratadi. (lid_dict, yangi_mi)"""
    tail = re.sub(r"\D", "", phone or "")[-9:]
    if len(tail) == 9:
        for r in conn.execute("SELECT * FROM leads WHERE phone<>'' ORDER BY id DESC").fetchall():
            if re.sub(r"\D", "", r["phone"] or "")[-9:] == tail:
                return dict(r), False
    assigned_to = CRM_USERS[0] if CRM_USERS else "Dilshod Khamraev"
    sql = ("INSERT INTO leads (name, phone, source, stage, value_estimate, assigned_to, created_by, created_at, updated_at) "
           "VALUES (?,?,?,?,?,?,?,?,?)")
    params = ((name or "Noma'lum (AI qo'ng'iroq)")[:80], (phone or "")[:30], "boshqa", "yangi", 5000000,
              assigned_to, AI_OPERATOR_NAME, now, now)
    if IS_PG:
        lid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        lid = conn.execute(sql, params).lastrowid
    row = conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
    return dict(row), True


def api_ai_operator_tool(token, b):
    """Madina suhbat oxirida chaqiradigan 'crm_yozish' asbobi."""
    if not _ai_token_ok(token):
        return {"error": "Ruxsat yo'q"}, 403
    clip = lambda k, n=300: (str(b.get(k) or "")).strip()[:n]
    phone, name = clip("phone", 30), clip("name", 80)
    outcome = clip("outcome", 30)
    if outcome not in AI_OUTCOME_STAGE:
        outcome = "boglanildi"
    if len(re.sub(r"\D", "", phone)) < 9:
        return {"error": "Telefon raqami kerak"}, 400
    conn = get_db()
    now = now_local()
    lead, created = _ai_find_or_create_lead(conn, phone, name, now)
    lid = lead["id"]
    # Bosqich faqat oldinga siljiydi; "mijoz" bo'lgan lidga tegilmaydi.
    new_stage = AI_OUTCOME_STAGE[outcome]
    cur = lead.get("stage") or "yangi"
    if new_stage and cur != "mijoz":
        if new_stage == "rad" or cur == "rad" or _STAGE_RANK.get(new_stage, 0) > _STAGE_RANK.get(cur, 0):
            conn.execute("UPDATE leads SET stage=?, updated_at=? WHERE id=?", (new_stage, now, lid))
            if new_stage == "rad":
                conn.execute("UPDATE leads SET lost_reason=? WHERE id=?",
                             (clip("objection", 200) or AI_OUTCOME_LABEL[outcome], lid))
    if name and (lead.get("name") or "").startswith("Noma'lum"):
        conn.execute("UPDATE leads SET name=? WHERE id=?", (name, lid))
    lines = [f"🤖 Madina AI qo'ng'irog'i — {AI_OUTCOME_LABEL[outcome]}"]
    for k, lbl in (("interest", "Qiziqishi"), ("objection", "E'tiroz"), ("note", "Izoh"),
                   ("callback_at", "Qayta qo'ng'iroq"), ("conversation_id", "Suhbat ID")):
        v = clip(k, 600)
        if v:
            lines.append(f"{lbl}: {v}")
    conn.execute("INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                 (lid, "call", "\n".join(lines), AI_OPERATOR_NAME, now))
    cb = clip("callback_at", 25).replace("T", " ")
    if re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}", cb):
        conn.execute("INSERT INTO lead_followups (lead_id, due_at, note, created_by, created_at) VALUES (?,?,?,?,?)",
                     (lid, cb[:16], "Madina AI: qayta qo'ng'iroq — " + (clip("note", 200) or "kelishilgan"),
                      AI_OPERATOR_NAME, now))
    log_audit(conn, AI_OPERATOR_NAME, f"AI qo'ng'iroq: {outcome}", f"{name or lead.get('name')} {phone}")
    conn.commit()
    conn.close()
    if outcome in ("tolovga_tayyor", "qiziqdi") or created:
        thread_id = int(CRM_TOPIC_ID) if CRM_TOPIC_ID.isdigit() else None
        esc_ = lambda x: html.escape(x or "—")
        who = lead.get("assigned_to") or (CRM_USERS[0] if CRM_USERS else "")
        send_telegram(
            f"🤖 <b>Madina AI</b> — {AI_OUTCOME_LABEL[outcome]}\n👤 {esc_(name or lead.get('name'))}\n📞 {esc_(phone)}\n"
            f"💬 {esc_(clip('note', 300))}\n"
            + (f"⏰ {esc_(cb)}\n" if cb else "")
            + f"{_telegram_mention(who)} — " + ("<b>to'lov uchun darhol bog'laning!</b>" if outcome == "tolovga_tayyor"
                                               else "CRM'da ko'ring."),
            thread_id=thread_id)
    return {"ok": True, "lead_id": lid, "message": "CRM'ga yozildi"}


def _elevenlabs_sig_ok(raw, header):
    """ElevenLabs-Signature: 't=<unix>,v0=<hex sha256 HMAC of "<t>.<body>">'. 30 daqiqadan eski — rad."""
    if not ELEVENLABS_WEBHOOK_SECRET or not header:
        return False
    parts = dict(p.split("=", 1) for p in header.split(",") if "=" in p)
    t, v0 = parts.get("t", ""), parts.get("v0", "")
    if not t.isdigit() or abs(time.time() - int(t)) > 1800:
        return False
    mac = hmac.new(ELEVENLABS_WEBHOOK_SECRET.encode(), f"{t}.".encode() + raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, v0)


def api_ai_operator_post_call(raw, sig_header):
    """ElevenLabs post-call webhook: suhbat xulosasi + transkript parchasini lidga yozadi."""
    if not _elevenlabs_sig_ok(raw, sig_header):
        return {"error": "Imzo noto'g'ri"}, 401
    try:
        ev = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {"error": "JSON noto'g'ri"}, 400
    if ev.get("type") != "post_call_transcription":
        return {"ok": True, "skipped": ev.get("type")}
    d = ev.get("data") or {}
    dyn = ((d.get("conversation_initiation_client_data") or {}).get("dynamic_variables") or {})
    phone = str(dyn.get("lead_phone") or dyn.get("system__caller_id") or dyn.get("system__called_number") or "")
    ana = d.get("analysis") or {}
    summary = (ana.get("transcript_summary") or "").strip()
    dc = {k: (v or {}).get("value") for k, v in (ana.get("data_collection_results") or {}).items()}
    turns = d.get("transcript") or []
    excerpt = "\n".join(f"{'Madina' if t.get('role') == 'agent' else 'Mijoz'}: {(t.get('message') or '').strip()}"
                        for t in turns if (t.get("message") or "").strip())[:3500]
    dur = (d.get("metadata") or {}).get("call_duration_secs")
    if len(re.sub(r"\D", "", phone)) < 9:
        return {"ok": True, "skipped": "telefon yo'q"}
    conn = get_db()
    now = now_local()
    lead, _ = _ai_find_or_create_lead(conn, phone, str(dc.get("ism") or ""), now)
    text = (f"🎧 Madina AI — suhbat yakuni" + (f" ({int(dur)} s)" if dur else "") + "\n"
            + (f"Xulosa: {summary}\n" if summary else "")
            + "".join(f"{k}: {v}\n" for k, v in dc.items() if v not in (None, ""))
            + (f"— Transkript —\n{excerpt}" if excerpt else "")
            + f"\nSuhbat ID: {d.get('conversation_id') or '—'}")
    conn.execute("INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                 (lead["id"], "call", text[:6000], AI_OPERATOR_NAME, now))
    conn.commit()
    conn.close()
    return {"ok": True, "lead_id": lead["id"]}


def api_list_leads(user, stage=None):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    q = "SELECT * FROM leads"
    cond, params = [], []
    if user["role"] != "ceo":
        cond.append("assigned_to=?")
        params.append(user["name"])
    if stage and stage in LEAD_STAGES:
        cond.append("stage=?")
        params.append(stage)
    if cond:
        q += " WHERE " + " AND ".join(cond)
    q += " ORDER BY id DESC"
    rows = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return rows


def api_get_lead(user, lid):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return None
    row = dict(row)
    if user["role"] != "ceo" and row["assigned_to"] != user["name"]:
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    row["notes"] = [dict(r) for r in conn.execute(
        "SELECT * FROM lead_notes WHERE lead_id=? ORDER BY id DESC", (lid,)).fetchall()]
    row["followups"] = [dict(r) for r in conn.execute(
        "SELECT * FROM lead_followups WHERE lead_id=? ORDER BY due_at", (lid,)).fetchall()]
    conn.close()
    return row


def api_update_lead(user, lid, b):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return None
    row = dict(row)
    if user["role"] != "ceo" and row["assigned_to"] != user["name"]:
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    fields = {}
    if "name" in b:
        fields["name"] = (b.get("name") or "").strip() or row["name"]
    if "phone" in b:
        fields["phone"] = (b.get("phone") or "").strip()
    if "source" in b and b.get("source") in LEAD_SOURCES:
        fields["source"] = b["source"]
    if "value_estimate" in b:
        try:
            fields["value_estimate"] = max(int(b.get("value_estimate") or 0), 0)
        except (ValueError, TypeError):
            pass
    if "lost_reason" in b:
        fields["lost_reason"] = (b.get("lost_reason") or "").strip()
    if "assigned_to" in b and user["role"] == "ceo":
        new_assignee = (b.get("assigned_to") or "").strip()
        if new_assignee:
            fields["assigned_to"] = new_assignee
    new_stage = b.get("stage")
    if new_stage and new_stage in LEAD_STAGES and new_stage != row["stage"]:
        fields["stage"] = new_stage
    if fields:
        fields["updated_at"] = now_local()
        set_sql = ", ".join(f"{k}=?" for k in fields)
        conn.execute(f"UPDATE leads SET {set_sql} WHERE id=?", list(fields.values()) + [lid])
        log_audit(conn, user["name"], "lidni tahrirladi", row["name"])
        conn.commit()
    convert_error = None
    if fields.get("stage") == "mijoz" and not row.get("converted_project"):
        dup = conn.execute("SELECT id FROM projects WHERE name=?", (row["name"],)).fetchone()
        if dup:
            convert_error = f"'{row['name']}' nomli loyiha allaqachon mavjud — CEO qo'lda bog'lasin"
        else:
            proj = api_create_project({"name": row["name"], "monthly_fee": row["value_estimate"]})
            conn.execute("UPDATE leads SET converted_project=? WHERE id=?", (proj["name"], lid))
            log_audit(conn, user["name"], "lidni mijozga aylantirdi", f"{row['name']} -> loyiha #{proj['id']}")
            conn.commit()
    out = dict(conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone())
    conn.close()
    if convert_error:
        out["convertError"] = convert_error
    return out


def api_delete_lead(user, lid):
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT name FROM leads WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    conn.execute("DELETE FROM lead_notes WHERE lead_id=?", (lid,))
    conn.execute("DELETE FROM lead_followups WHERE lead_id=?", (lid,))
    conn.execute("DELETE FROM leads WHERE id=?", (lid,))
    log_audit(conn, user["name"], "lidni o'chirdi", row["name"])
    conn.commit()
    conn.close()
    return {"ok": True}


def api_create_lead_note(user, lid, b):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    text = (b.get("text") or "").strip()
    if not text:
        return {"error": "Matn kerak"}, 400
    conn = get_db()
    row = conn.execute("SELECT assigned_to FROM leads WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if user["role"] != "ceo" and row["assigned_to"] != user["name"]:
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    conn.execute(
        "INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
        (lid, "note", text, user["name"], now_local()))
    conn.commit()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM lead_notes WHERE lead_id=? ORDER BY id DESC", (lid,)).fetchall()]
    conn.close()
    return {"notes": rows}


def api_create_lead_followup(user, lid, b):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    due_at = (b.get("due_at") or "").strip()
    if not due_at:
        return {"error": "Sana/vaqt kerak"}, 400
    conn = get_db()
    row = conn.execute("SELECT assigned_to FROM leads WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if user["role"] != "ceo" and row["assigned_to"] != user["name"]:
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    conn.execute(
        "INSERT INTO lead_followups (lead_id, due_at, note, created_by, created_at) VALUES (?,?,?,?,?)",
        (lid, due_at, (b.get("note") or "").strip(), user["name"], now_local()))
    conn.commit()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM lead_followups WHERE lead_id=? ORDER BY due_at", (lid,)).fetchall()]
    conn.close()
    return {"followups": rows}


def api_done_lead_followup(user, fid):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute(
        "SELECT lead_followups.id AS fid, leads.assigned_to AS lead_assigned FROM lead_followups "
        "JOIN leads ON leads.id = lead_followups.lead_id WHERE lead_followups.id=?", (fid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if user["role"] != "ceo" and row["lead_assigned"] != user["name"]:
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    conn.execute("UPDATE lead_followups SET done=1, done_at=? WHERE id=?", (now_local(), fid))
    conn.commit()
    conn.close()
    return {"ok": True}


def api_cron_crm_followup_check():
    """Tashqi cron (cron-job.org) tez-tez chaqiradi: muddati kelgan follow-up'lar
    uchun Telegram "LID" topic'ga bir martalik eslatma yuboradi."""
    now = now_local()
    thread_id = int(CRM_TOPIC_ID) if CRM_TOPIC_ID.isdigit() else None
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT lead_followups.id AS fid, lead_followups.note AS fnote, leads.name AS lead_name "
        "FROM lead_followups JOIN leads ON leads.id = lead_followups.lead_id "
        "WHERE lead_followups.done=0 AND lead_followups.warned=0 AND lead_followups.due_at<=?",
        (now,)).fetchall()]
    warned = []
    for r in rows:
        send_telegram(
            f"⏰ <b>{r['lead_name']}</b> — follow-up vaqti keldi!\n{r.get('fnote') or ''}",
            thread_id=thread_id)
        conn.execute("UPDATE lead_followups SET warned=1 WHERE id=?", (r["fid"],))
        warned.append(r["fid"])
    conn.commit()
    conn.close()
    return {"ok": True, "warned": warned}


def _multipart_encode(fields, file_field, filename, file_bytes, content_type):
    """stdlib bilan multipart/form-data body quradi (OpenAI audio API JSON
    emas, fayl form-data kutadi — vision API'dan farqli)."""
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{filename}\"\r\n"
         f"Content-Type: {content_type}\r\n\r\n").encode() + file_bytes + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _ai_transcribe_audio(audio_bytes, filename="call.m4a", content_type="audio/mp4"):
    """Audio baytlarni matnga aylantiradi (OpenAI Whisper, o'zbekcha).
    Kalit yo'q yoki xato bo'lsa None qaytaradi."""
    if not OPENAI_API_KEY or not audio_bytes:
        return None
    try:
        body, mp_content_type = _multipart_encode(
            {"model": OPENAI_TRANSCRIBE_MODEL, "language": "uz"},
            "file", filename, audio_bytes, content_type)
        req = urllib.request.Request(
            "https://api.openai.com/v1/audio/transcriptions", data=body,
            headers={"Authorization": "Bearer " + OPENAI_API_KEY, "Content-Type": mp_content_type})
        with urllib.request.urlopen(req, timeout=120) as r:
            resp = json.loads(r.read().decode())
        return resp.get("text") or ""
    except Exception:
        return None


def _ai_analyze_call(transcript):
    """Sotuv qo'ng'irog'i transkriptini tahlil qiladi: yaxshi/xato tomonlar + baho."""
    if not OPENAI_API_KEY or not transcript:
        return None
    prompt = (
        "Quyidagi o'zbek tilidagi sotuv qo'ng'irog'i transkriptini professional sotuv "
        "murabbiyi sifatida tahlil qil. Javobni aniq shu tuzilishda ber:\n"
        "BAHO: (10 balldan necha ball)\n"
        "YAXSHI TOMONLAR:\n- ...\n"
        "YAXSHILASH KERAK:\n- ...\n\n"
        f"Transkript:\n{transcript}"
    )
    try:
        payload = json.dumps({
            "model": OPENAI_VISION_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 700, "temperature": 0.3,
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions", data=payload,
            headers={"Authorization": "Bearer " + OPENAI_API_KEY, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.loads(r.read().decode())
        return resp["choices"][0]["message"]["content"]
    except Exception:
        return None


_WHISPER_EXTS = {"flac", "m4a", "mp3", "mp4", "mpeg", "mpga", "oga", "ogg", "wav", "webm"}


def _audio_upload_meta(data_url):
    """`data:audio/<subtype>;base64,...` prefiksidan haqiqiy audio turini
    ajratib, OpenAI transkripsiya API uchun mos (filename, content_type)
    qaytaradi. Prefiks yo'q/notanish bo'lsa xavfsiz standartga qaytadi —
    hech qachon exception ko'tarmaydi."""
    subtype = ""
    try:
        header = data_url.split(",", 1)[0]      # "data:audio/webm;base64"
        mime = header.split(";", 1)[0]          # "data:audio/webm"
        subtype = mime.split("audio/", 1)[1].strip().lower()
        subtype = "".join(ch for ch in subtype if ch.isalnum() or ch == "-")
        if subtype.startswith("x-"):
            subtype = subtype[2:]
        subtype = "".join(ch for ch in subtype if ch.isalnum())
    except Exception:
        subtype = ""
    if subtype not in _WHISPER_EXTS:
        return "call.m4a", "audio/mp4"
    return f"call.{subtype}", f"audio/{subtype}"


def api_lead_call_upload(user, lid, b):
    if not can_crm(user):
        return {"error": "Ruxsat yo'q"}, 403
    if not OPENAI_API_KEY:
        return {"error": "AI o'chirilgan (OPENAI_API_KEY sozlanmagan)"}, 400
    data_url = b.get("audio") or ""
    if not data_url.startswith("data:audio"):
        return {"error": "Audio fayl kerak"}, 400
    filename, content_type = _audio_upload_meta(data_url)
    conn = get_db()
    row = conn.execute("SELECT assigned_to FROM leads WHERE id=?", (lid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if user["role"] != "ceo" and row["assigned_to"] != user["name"]:
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    conn.close()
    try:
        _header, b64data = data_url.split(",", 1)
    except Exception:
        return {"error": "Audio fayl noto'g'ri formatda"}, 400
    if len(b64data) > 34 * 1024 * 1024:
        return {"error": "Audio fayl juda katta (25MB dan oshmasin) — siqib qayta yuklang"}, 400
    try:
        audio_bytes = base64.b64decode(b64data)
    except Exception:
        return {"error": "Audio fayl noto'g'ri formatda"}, 400
    if len(audio_bytes) > 25 * 1024 * 1024:
        return {"error": "Audio fayl juda katta (25MB dan oshmasin) — siqib qayta yuklang"}, 400

    def _process():
        transcript = _ai_transcribe_audio(audio_bytes, filename=filename, content_type=content_type)
        if not transcript:
            c = get_db()
            c.execute(
                "INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
                (lid, "ai_call", "⚠️ Audio tahlil qilib bo'lmadi — fayl formatini tekshirib qayta yuklang.",
                 "AI", now_local()))
            c.commit()
            c.close()
            return
        analysis = _ai_analyze_call(transcript)
        text = f"📞 Qo'ng'iroq transkripti:\n{transcript}"
        if analysis:
            text += f"\n\n🤖 AI tahlili:\n{analysis}"
        c = get_db()
        c.execute(
            "INSERT INTO lead_notes (lead_id, kind, text, created_by, created_at) VALUES (?,?,?,?,?)",
            (lid, "ai_call", text, "AI", now_local()))
        c.commit()
        c.close()

    threading.Thread(target=_process, daemon=True).start()
    return {"ok": True, "processing": True}


def api_crm_stats(user):
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT stage, source FROM leads").fetchall()]
    conn.close()
    by_stage = {s: 0 for s in LEAD_STAGES}
    by_source = {s: 0 for s in LEAD_SOURCES}
    for r in rows:
        if r["stage"] in by_stage:
            by_stage[r["stage"]] += 1
        if r["source"] in by_source:
            by_source[r["source"]] += 1
    return {
        "total": len(rows),
        "won": by_stage.get("mijoz", 0),
        "byStage": by_stage,
        "bySource": by_source,
    }


def api_create_studio_booking(user, b):
    room = b.get("room") if b.get("room") in STUDIO_ROOMS else "white"
    start = b.get("start_time") or "10:00"
    end = b.get("end_time") or "11:00"
    hours = _calc_hours(start, end)
    operator = b.get("operator") if b.get("operator") in STUDIO_OPERATORS else ""
    shoot_type = b.get("shoot_type") if b.get("shoot_type") in SHOOT_TYPES else "reels"
    operator_pay = _op_pay(operator, shoot_type)
    if _promo_unpaid_shoot(operator, b.get("client_name"), b.get("bdate") or uz_today().isoformat()):
        operator_pay = 0   # Safari tanlovi ichki syomka — operator puli yo'q
    # Umumiy to'lov va to'langan (avans) qo'lda kiritiladi
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    try:
        paid_amount = int(b.get("paid_amount") or 0)
    except (ValueError, TypeError):
        paid_amount = 0
    # Kadr Media (ichki) — studio tushumiga pul hisoblanmaydi (faqat xona/vaqt + operator puli)
    if shoot_type in STUDIO_NO_INCOME_TYPES:
        amount = 0
        paid_amount = 0
        b = {k: v for k, v in b.items() if k not in ("naqt", "plastik", "amount", "method")}
    bdate = b.get("bdate") or uz_today().isoformat()
    conn = get_db()
    # Bir xil xona + vaqt = band (Kadr Studio + Kadr Media birga tekshiriladi)
    conflict = _room_conflict(conn, room, bdate, start, end)
    if conflict:
        conn.close()
        return {"error": _conflict_msg(conflict)}, 409
    # paid/paid_amount daftardan hisoblanadi — dastlab 0, keyin _recalc
    sql = """INSERT INTO studio_bookings
             (room, client_name, phone, bdate, start_time, end_time, hours, amount,
              paid, paid_amount, operator, shoot_type, operator_pay, status, note, created_by)
             VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
    params = (
        room, b.get("client_name") or "Mijoz", b.get("phone") or "", bdate,
        start, end, hours, amount, 0, 0,
        operator, shoot_type, operator_pay, "active",
        b.get("note") or "", user["name"],
    )
    if IS_PG:
        bid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        bid = conn.execute(sql, params).lastrowid
    _add_income_split(conn, "studio", bid, b.get("client_name") or "Studio", b, user,
                      note="Studio avans", default_amount=paid_amount)
    paid_amount = _recalc_studio_paid(conn, bid)
    fully_paid = 1 if (amount > 0 and paid_amount >= amount) else 0
    log_audit(conn, user["name"], "studio bron qildi",
              f"#{bid} {b.get('client_name')} · {STUDIO_ROOMS[room]['label']} · {SHOOT_TYPES[shoot_type]}"
              + (f" · operator {operator} (+{operator_pay})" if operator else ""))
    conn.commit()
    row = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone()
    conn.close()
    send_telegram(
        f"🎥 <b>Studio bron</b>\n{b.get('client_name') or 'Mijoz'}\n"
        f"🏠 {STUDIO_ROOMS[room]['label']} · 🎬 {SHOOT_TYPES[shoot_type]}\n"
        + (f"👤 Operator: {operator} (+{operator_pay:,} so'm)\n".replace(",", " ") if operator else "")
        + f"📅 {bdate}  {start}–{end}  ({hours} soat)\n"
        f"💰 Umumiy: {amount:,} so'm · To'langan: {paid_amount:,} so'm".replace(",", " ")
        + ("\n✅ <b>To'liq to'landi</b>" if fully_paid else "")
    )
    return dict(row)


def _norm_pay_source(b, user):
    """Xarajat uchun: qayerdan pul chiqdi — usul (naqt/plastik) + kim to'ladi (Dilshod/Gulmira)."""
    method = (b.get("method") or "naqt").strip().lower()
    if method not in INCOME_METHODS:
        method = "naqt"
    paid_by = (b.get("paid_by") or "").strip()
    if paid_by not in INCOME_RECEIVERS:
        paid_by = user["name"] if user["name"] in INCOME_RECEIVERS else INCOME_RECEIVERS[0]
    return method, paid_by


def _add_income(conn, source_type, source_id, label, amount, b, user, note=""):
    """Kelib tushgan pulni shaffoflik daftariga yozadi (kim qabul qildi + naqt/plastik)."""
    if not amount or amount <= 0:
        return
    received_by = (b.get("received_by") or "").strip()
    if received_by not in INCOME_RECEIVERS:
        received_by = user["name"] if user["name"] in INCOME_RECEIVERS else INCOME_RECEIVERS[0]
    method = (b.get("method") or "").strip().lower()
    if method not in INCOME_METHODS:
        method = "naqt"
    pdate = b.get("pdate") or uz_today().isoformat()
    conn.execute(
        "INSERT INTO income_ledger (source_type, source_id, source_label, amount, received_by, method, pdate, note, created_by) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (source_type, source_id, label, int(amount), received_by, method, pdate, note, user["name"]))
    _flag_stale_close(conn, pdate)


def _add_income_split(conn, source_type, source_id, label, b, user, note="", default_amount=0):
    """To'lovni naqt/plastik bo'lib daftarga yozadi — har qismga ALOHIDA yozuv.
    b'da naqt/plastik summalari bo'lsa — shu; aks holda default_amount (usul: b['method'] yoki naqt).
    Jami to'langan summani qaytaradi."""
    def _iamt(k):
        try:
            return max(int(b.get(k) or 0), 0)
        except (ValueError, TypeError):
            return 0
    naqt = _iamt("naqt")
    plastik = _iamt("plastik")
    if naqt == 0 and plastik == 0:      # orqaga moslik: bitta summa + usul
        amt = max(int(default_amount or 0), 0)
        m = (b.get("method") or "naqt").strip().lower()
        if m == "plastik":
            plastik = amt
        else:
            naqt = amt
    received_by = (b.get("received_by") or "").strip()
    if received_by not in INCOME_RECEIVERS:
        received_by = user["name"] if user["name"] in INCOME_RECEIVERS else INCOME_RECEIVERS[0]
    pdate = b.get("pdate") or uz_today().isoformat()
    total = 0
    for method, amt in (("naqt", naqt), ("plastik", plastik)):
        if amt > 0:
            conn.execute(
                "INSERT INTO income_ledger (source_type, source_id, source_label, amount, received_by, method, pdate, note, created_by) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (source_type, source_id, label, amt, received_by, method, pdate, note, user["name"]))
            total += amt
    if total > 0:
        _flag_stale_close(conn, pdate)
    return total


def _backfill_studio_ledger(conn):
    """MIGRATSIYA (bir marta): daftar joriy etilishidan oldingi bronlar paid_amount>0
    lekin daftarda yozuvsiz — har biriga bitta yozuv qo'shadi (aks holda _recalc ularni nolga tushiradi)."""
    try:
        rows = conn.execute(
            "SELECT id, client_name, paid_amount, bdate, created_by FROM studio_bookings "
            "WHERE COALESCE(paid_amount,0) > 0").fetchall()
    except Exception:
        return
    for r in rows:
        has = conn.execute(
            "SELECT 1 FROM income_ledger WHERE source_type='studio' AND source_id=? LIMIT 1", (r["id"],)).fetchone()
        if has:
            continue
        recv = r["created_by"] if r["created_by"] in INCOME_RECEIVERS else INCOME_RECEIVERS[0]
        conn.execute(
            "INSERT INTO income_ledger (source_type, source_id, source_label, amount, received_by, method, pdate, note, created_by) "
            "VALUES ('studio',?,?,?,?,?,?,?,?)",
            (r["id"], r["client_name"] or "Studio", r["paid_amount"], recv, "naqt",
             r["bdate"] or uz_today().isoformat(), "eski to'lov (migratsiya)", "Tizim"))


def _ledger_paid(conn, source_type, source_id):
    """Manba (studio bron) uchun daftardan jami to'langan — YAGONA HAQIQAT."""
    return conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS s FROM income_ledger WHERE source_type=? AND source_id=?",
        (source_type, source_id)).fetchone()["s"] or 0


def _recalc_studio_paid(conn, bid):
    """Bronning paid_amount/paid ustunini daftardagi to'lovlardan qayta hisoblaydi (kesh)."""
    paid = _ledger_paid(conn, "studio", bid)
    row = conn.execute("SELECT amount FROM studio_bookings WHERE id=?", (bid,)).fetchone()
    total = (row["amount"] or 0) if row else 0
    conn.execute("UPDATE studio_bookings SET paid_amount=?, paid=? WHERE id=?",
                 (paid, 1 if (total > 0 and paid >= total) else 0, bid))
    return paid


def api_income_ledger(user):
    """CEO — barcha kelib tushgan pullar: kim qabul qildi, naqt/plastik, qayerdan. Shaffof."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    ym = uz_now().strftime("%Y-%m")
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM income_ledger ORDER BY pdate DESC, id DESC LIMIT 300").fetchall()]
    conn.close()
    month_rows = [r for r in rows if (r.get("pdate") or "").startswith(ym)]
    by_receiver = {}
    by_method = {}
    for r in month_rows:
        by_receiver[r["received_by"]] = by_receiver.get(r["received_by"], 0) + (r["amount"] or 0)
        by_method[r["method"]] = by_method.get(r["method"], 0) + (r["amount"] or 0)
    return {
        "month": ym,
        "rows": rows,
        "monthTotal": sum(r["amount"] or 0 for r in month_rows),
        "byReceiver": by_receiver,
        "byMethod": by_method,
        "receivers": list(INCOME_RECEIVERS),
        "methods": list(INCOME_METHODS),
    }


def api_studio_pay(user, bid, b):
    """Bronga to'lov qo'shish (naqt/plastik bo'lib ham). To'liq to'lansa — guruhga xabar."""
    conn = get_db()
    ex = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    total = ex.get("amount") or 0
    was_full = ex.get("paid") or 0
    # To'lov faqat daftarga yoziladi (naqt/plastik bo'lib); paid_amount daftardan hisoblanadi
    add = _add_income_split(conn, "studio", bid, ex.get("client_name") or "Studio", b, user,
                            note="Studio to'lov", default_amount=b.get("amount") or 0)
    new_paid = _recalc_studio_paid(conn, bid)
    fully = 1 if (total > 0 and new_paid >= total) else 0
    log_audit(conn, user["name"], "studio to'lov qo'shdi", f"#{bid} +{add} so'm (jami {new_paid}/{total})")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone())
    conn.close()
    if fully and not was_full:
        send_telegram(
            f"✅ <b>Studio to'lov yakunlandi</b>\n{ex['client_name']}\n"
            f"💰 To'liq to'landi: {new_paid:,} so'm\n👤 {user['name']}".replace(",", " ")
        )
    return row


def api_cancel_studio_booking(user, bid):
    """Syomkani bekor qilish — o'chirilmaydi, tarixda qizil 'bekor qilindi' bo'lib qoladi.
    Bekor bo'lganda operatorga pul hisoblanmaydi (hisobotdan chiqadi)."""
    conn = get_db()
    ex = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    conn.execute("UPDATE studio_bookings SET status='bekor_qilindi' WHERE id=?", (bid,))
    # Bekor bo'lganda kelib tushgan pul ham hisobdan chiqadi (daftardan olib tashlanadi)
    conn.execute("DELETE FROM income_ledger WHERE source_type='studio' AND source_id=?", (bid,))
    _recalc_studio_paid(conn, bid)
    log_audit(conn, user["name"], "studio bron bekor qildi", f"#{bid} {ex['client_name']}")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone())
    conn.close()
    send_telegram(f"🚫 <b>Studio bron bekor qilindi</b>\n{ex['client_name']}\n👮 {user['name']}")
    return row


def api_delete_studio_booking(user, bid):
    conn = get_db()
    conn.execute("DELETE FROM studio_bookings WHERE id=?", (bid,))
    # Bron o'chsa — uning to'lov yozuvlari ham daftardan ketadi (kirim to'g'rilanadi)
    conn.execute("DELETE FROM income_ledger WHERE source_type='studio' AND source_id=?", (bid,))
    log_audit(conn, user["name"], "studio bron o'chirdi", f"#{bid}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_update_studio_booking(user, bid, b):
    """Mavjud bronni tahrirlash (Dilshod+Gulmira)."""
    conn = get_db()
    ex = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    room = b.get("room") if b.get("room") in STUDIO_ROOMS else (ex.get("room") or "white")
    start = b.get("start_time") or ex.get("start_time") or "10:00"
    end = b.get("end_time") or ex.get("end_time") or "11:00"
    hours = _calc_hours(start, end)
    operator = (b.get("operator") if "operator" in b else ex.get("operator")) or ""
    if operator not in STUDIO_OPERATORS:
        operator = ""
    shoot_type = b.get("shoot_type") if b.get("shoot_type") in SHOOT_TYPES else (ex.get("shoot_type") or "reels")
    operator_pay = _op_pay(operator, shoot_type)
    if _promo_unpaid_shoot(operator, b.get("client_name") or ex.get("client_name"), b.get("bdate") or ex.get("bdate")):
        operator_pay = 0

    def iv(key, default):
        v = b.get(key)
        if v is None or v == "":
            return default
        try:
            return int(v)
        except (ValueError, TypeError):
            return default
    amount = iv("amount", ex.get("amount") or 0)
    if shoot_type in STUDIO_NO_INCOME_TYPES:
        amount = 0  # Kadr Media (ichki) — studio tushumiga hisoblanmaydi
    bdate = b.get("bdate") or ex.get("bdate")
    # Xona bandligi (o'zidan tashqari)
    conflict = _room_conflict(conn, room, bdate, start, end, exc_studio=bid)
    if conflict:
        conn.close()
        return {"error": _conflict_msg(conflict)}, 409
    # paid/paid_amount TAHRIR QILINMAYDI — u daftardan hisoblanadi (to'lov qo'shish/o'chirish orqali)
    conn.execute(
        """UPDATE studio_bookings SET room=?, client_name=?, phone=?, bdate=?, start_time=?, end_time=?,
           hours=?, amount=?, operator=?, shoot_type=?, operator_pay=?, note=? WHERE id=?""",
        (room, b.get("client_name") or ex.get("client_name"),
         (b.get("phone") if "phone" in b else ex.get("phone")) or "", bdate, start, end,
         hours, amount, operator, shoot_type, operator_pay,
         (b.get("note") if "note" in b else ex.get("note")) or "", bid))
    _recalc_studio_paid(conn, bid)  # summa o'zgargan bo'lsa — paid flag qayta hisoblanadi
    log_audit(conn, user["name"], "studio bron tahrirladi",
              f"#{bid} {b.get('client_name') or ex.get('client_name')} · {bdate}")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM studio_bookings WHERE id=?", (bid,)).fetchone())
    conn.close()
    return row


def api_studio_finance(user):
    """Dilshod+Gulmira — oyma-oy tushum, operator puli, xarajat, sof foyda.
    Bekor qilingan bronlar hisobga OLINMAYDI. Sof foyda = tushum − operator puli − xarajatlar."""
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT * FROM studio_bookings").fetchall()]
    exps = [dict(r) for r in conn.execute("SELECT * FROM studio_expenses").fetchall()]
    # Gulmira (studio hisobidan) to'lagan jamoa maoshlari — studio pulidan chiqim
    team_pays = [dict(r) for r in conn.execute(
        "SELECT editor, amount, pdate, method FROM payments WHERE paid_from='Gulmira'").fetchall()]
    conn.close()
    active = [r for r in rows if (r.get("status") or "active") != "bekor_qilindi"]
    months = {}

    def M(ym):
        return months.setdefault(ym or "—", {
            "month": ym or "—", "total": 0, "operatorPay": 0, "expenses": 0, "net": 0,
            "paid": 0, "debt": 0, "count": 0, "white": 0, "black": 0, "teamSalary": 0,
            "bookings": [], "expensesList": [], "teamSalaryList": [],
        })

    for r in active:
        m = M((r.get("bdate") or "")[:7])
        amt = r["amount"] or 0
        pa = r.get("paid_amount") or 0
        m["total"] += amt
        m["operatorPay"] += r.get("operator_pay") or 0
        m["paid"] += pa
        m["debt"] += max(amt - pa, 0)
        m["count"] += 1
        if r["room"] in ("white", "black"):
            m[r["room"]] += amt
        m["bookings"].append({
            "client": r.get("client_name"), "bdate": r.get("bdate"),
            "shoot_type": r.get("shoot_type"), "operator": r.get("operator") or "",
            "amount": amt, "paid": pa, "debt": max(amt - pa, 0),
            "operator_pay": r.get("operator_pay") or 0,
        })
    for e in exps:
        m = M((e.get("edate") or "")[:7])
        m["expenses"] += e.get("amount") or 0
        m["expensesList"].append({"name": e.get("name"), "amount": e.get("amount") or 0,
                                  "edate": e.get("edate"), "note": e.get("note") or "",
                                  "method": e.get("method") or "naqt", "paid_by": e.get("paid_by") or ""})
    for p in team_pays:
        m = M((p.get("pdate") or "")[:7])
        m["teamSalary"] += p.get("amount") or 0
        m["teamSalaryList"].append({"name": p.get("editor"), "amount": p.get("amount") or 0,
                                    "method": p.get("method") or "naqt"})
    for m in months.values():
        m["bookings"].sort(key=lambda x: (x.get("bdate") or ""))
    for m in months.values():
        m["net"] = m["total"] - m["operatorPay"] - m["expenses"]
        # Studio real naqd qoldiq = tushgan pul − xarajat − Gulmira to'lagan maosh
        m["cash"] = m["paid"] - m["expenses"] - m["teamSalary"]

    total_all = sum(r["amount"] or 0 for r in active)
    op_all = sum(r.get("operator_pay") or 0 for r in active)
    paid_all = sum(r.get("paid_amount") or 0 for r in active)
    exp_all = sum(e.get("amount") or 0 for e in exps)
    team_all = sum(p.get("amount") or 0 for p in team_pays)
    return {
        "rooms": STUDIO_ROOMS,
        "months": sorted(months.values(), key=lambda x: x["month"], reverse=True),
        "totalAll": total_all,
        "operatorPayAll": op_all,
        "expensesAll": exp_all,
        "netAll": total_all - op_all - exp_all,
        "paidAll": paid_all,
        "debtAll": max(total_all - paid_all, 0),
        "teamSalaryAll": team_all,
        "cashAll": paid_all - exp_all - team_all,
        "count": len(active),
    }


def api_studio_expenses(user):
    """Kadr Studio xarajatlari — Dilshod+Gulmira ko'radi va kiritadi."""
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT * FROM studio_expenses ORDER BY edate DESC, id DESC").fetchall()]
    conn.close()
    by_month = {}
    for r in rows:
        ym = (r.get("edate") or "")[:7] or "—"
        by_month[ym] = by_month.get(ym, 0) + (r.get("amount") or 0)
    return {
        "names": STUDIO_EXPENSE_NAMES,
        "expenses": rows,
        "totalAll": sum(r.get("amount") or 0 for r in rows),
        "byMonth": [{"month": k, "total": v} for k, v in sorted(by_month.items(), reverse=True)],
    }


def api_create_studio_expense(user, b):
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    name = (b.get("name") or "Boshqa").strip() or "Boshqa"
    edate = b.get("edate") or uz_today().isoformat()
    method, paid_by = _norm_pay_source(b, user)
    conn = get_db()
    sql = "INSERT INTO studio_expenses (name, amount, edate, note, created_by, method, paid_by) VALUES (?,?,?,?,?,?,?)"
    params = (name, amount, edate, b.get("note") or "", user["name"], method, paid_by)
    if IS_PG:
        eid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        eid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "studio xarajat kiritdi", f"#{eid} {name} · {amount} so'm · {paid_by} {method}")
    _flag_stale_close(conn, edate)
    conn.commit()
    row = dict(conn.execute("SELECT * FROM studio_expenses WHERE id=?", (eid,)).fetchone())
    conn.close()
    return row


def api_delete_studio_expense(user, eid):
    conn = get_db()
    conn.execute("DELETE FROM studio_expenses WHERE id=?", (eid,))
    log_audit(conn, user["name"], "studio xarajat o'chirdi", f"#{eid}")
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  BUDJET — kategoriya bo'yicha oylik budjet + mas'ul kishi
#  Xarajatlar studio_expenses jadvalida (name = kategoriya) saqlanadi.
# ------------------------------------------------------------
def _category_responsible(conn, category):
    row = conn.execute("SELECT responsible FROM budgets WHERE category=?", (category,)).fetchone()
    return (row["responsible"] if row else "") or ""


def can_spend_category(user, category):
    """Kategoriyaga xarajat yozish huquqi: CEO yoki shu kategoriya mas'uli."""
    if user["role"] == "ceo":
        return True
    conn = get_db()
    resp = _category_responsible(conn, category)
    conn.close()
    return resp == user["name"]


def api_budget(user):
    ym = uz_now().strftime("%Y-%m")
    conn = get_db()
    buds = {r["category"]: dict(r) for r in conn.execute("SELECT * FROM budgets ORDER BY category").fetchall()}
    spent = {}
    for r in conn.execute(
        "SELECT name, COALESCE(SUM(amount),0) AS s FROM studio_expenses WHERE edate LIKE ? GROUP BY name",
        (ym + "%",),
    ).fetchall():
        spent[r["name"]] = r["s"] or 0
    # Bu oydagi xarajatlar ro'yxati (kategoriya bo'yicha)
    exp_rows = [dict(r) for r in conn.execute(
        "SELECT * FROM studio_expenses WHERE edate LIKE ? ORDER BY edate DESC, id DESC", (ym + "%",)).fetchall()]
    conn.close()
    is_ceo = user["role"] == "ceo"
    cats = list(dict.fromkeys(list(buds.keys()) + STUDIO_EXPENSE_NAMES + list(spent.keys())))
    result = []
    for c in cats:
        b = buds.get(c, {})
        monthly = b.get("monthly", 0) or 0
        sp = spent.get(c, 0) or 0
        resp = b.get("responsible", "") or ""
        mine = resp == user["name"]
        if not (is_ceo or mine or c in buds or sp):
            # boshqalar uchun faqat o'zi mas'ul yoki budjetli/sarflangan kategoriyalar
            pass
        result.append({
            "category": c, "monthly": monthly, "responsible": resp,
            "spent": sp, "remaining": monthly - sp,
            "pct": (round(sp / monthly * 100) if monthly else 0),
            "canSpend": is_ceo or mine,
        })
    # Mas'ul bo'lmagan oddiy foydalanuvchi — faqat o'zi mas'ul kategoriyalari
    if not is_ceo:
        result = [r for r in result if r["responsible"] == user["name"]]
    return {
        "ym": ym, "isCeo": is_ceo,
        "categories": result,
        "totalBudget": sum(r["monthly"] for r in result),
        "totalSpent": sum(r["spent"] for r in result),
        "expenses": exp_rows if is_ceo else [e for e in exp_rows if _cat_is_mine(buds, e.get("name"), user["name"])],
    }


def _cat_is_mine(buds, category, name):
    b = buds.get(category, {})
    return (b.get("responsible") or "") == name


def api_set_budget(user, b):
    """CEO — kategoriya oylik budjeti va mas'ulini o'rnatadi."""
    category = (b.get("category") or "").strip()
    if not category:
        return {"error": "Kategoriya nomi kerak"}
    try:
        monthly = int(b.get("monthly") or 0)
    except (ValueError, TypeError):
        monthly = 0
    responsible = (b.get("responsible") or "").strip()
    conn = get_db()
    conn.execute("DELETE FROM budgets WHERE category=?", (category,))
    conn.execute("INSERT INTO budgets (category, monthly, responsible) VALUES (?,?,?)",
                 (category, monthly, responsible))
    log_audit(conn, user["name"], "budjet o'rnatdi", f"{category}: {monthly} so'm · mas'ul {responsible or '—'}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_delete_budget(user, b):
    category = (b.get("category") or "").strip()
    conn = get_db()
    conn.execute("DELETE FROM budgets WHERE category=?", (category,))
    log_audit(conn, user["name"], "budjet o'chirdi", category)
    conn.commit()
    conn.close()
    return {"ok": True}


def api_budget_spend(user, b):
    """Kategoriyaga xarajat yozish (CEO yoki mas'ul). studio_expenses'ga tushadi."""
    category = (b.get("category") or "").strip()
    if not category:
        return {"error": "Kategoriya kerak"}
    if not can_spend_category(user, category):
        return {"error": "Bu kategoriyaga ruxsat yo'q"}
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    if amount <= 0:
        return {"error": "Summani kiriting"}
    edate = b.get("edate") or uz_today().isoformat()
    method, paid_by = _norm_pay_source(b, user)
    conn = get_db()
    conn.execute("INSERT INTO studio_expenses (name, amount, edate, note, created_by, method, paid_by) VALUES (?,?,?,?,?,?,?)",
                 (category, amount, edate, b.get("note") or "", user["name"], method, paid_by))
    log_audit(conn, user["name"], "budjet xarajat", f"{category}: {amount} so'm · {paid_by} {method}")
    _flag_stale_close(conn, edate)
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  KADR MEDIA SYOMKALARI (loyiha syomkalari, operator puli bilan)
# ------------------------------------------------------------
def api_shoots(user, show_all=False):
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT * FROM shoots ORDER BY sdate DESC, id DESC").fetchall()]
    conn.close()
    # Gulmira — Kadr Studio kabi, loyihasidan qat'iy nazar HAMMA syomkani ko'radi
    # (backstage tugmasi uchun har qanday syomkaga kira olishi kerak).
    if user["role"] == "lead" and not show_all and user["name"] != BACKSTAGE_PERSON:
        names = lead_project_names(user["name"])
        rows = [r for r in rows if r.get("project") in names]
    # Operator daromadi (bekor qilinganlar hisobga olinmaydi)
    op_totals = {}
    for r in rows:
        r["source"] = "media"
        if (r.get("status") or "active") != "bekor_qilindi" and r.get("operator"):
            op_totals[r["operator"]] = op_totals.get(r["operator"], 0) + (r.get("operator_pay") or 0)
    # Kadr Studio bronlari (tilla) — media kalendarida ham ko'rinadi (umumiy xona-jadval).
    # To'liq qator + daftar (klik qilinganda studio tafsiloti to'liq ochilishi uchun).
    conn2 = get_db()
    st_rows = [dict(r) for r in conn2.execute(
        "SELECT * FROM studio_bookings ORDER BY bdate DESC, start_time").fetchall()]
    pays2 = {}
    for p in conn2.execute(
            "SELECT id, source_id, amount, received_by, method, pdate, note FROM income_ledger "
            "WHERE source_type='studio' ORDER BY id").fetchall():
        pays2.setdefault(p["source_id"], []).append(dict(p))
    conn2.close()
    studio_bookings = []
    for s in st_rows:
        s["source"] = "studio"
        s["ledger"] = pays2.get(s["id"], [])
        studio_bookings.append(s)
    return {
        "operators": list(STUDIO_OPERATORS),
        "shootTypes": SHOOT_TYPES,
        "operatorPay": OPERATOR_PAY,
        "operatorRates": OPERATOR_RATES,
        "rooms": STUDIO_ROOMS,
        "operatorTotals": op_totals,
        "shoots": rows,
        "studioBookings": studio_bookings,
    }


def api_create_shoot(user, b):
    """Loyiha rahbari loyihaga syomka belgilaydi — operator va turga qarab operator puli avtomatik."""
    shoot_type = b.get("shoot_type") if b.get("shoot_type") in SHOOT_TYPES else "reels"
    operator = b.get("operator") if b.get("operator") in STUDIO_OPERATORS else ""
    sdate = b.get("sdate") or uz_today().isoformat()
    start_time = (b.get("start_time") or "").strip()
    end_time = (b.get("end_time") or "").strip()
    room = b.get("room") if b.get("room") in ("white", "black", "tashqi") else "tashqi"  # lokatsiya
    # Tashqi syomka — operator puli video soniga qarab (dastlab 0, rahbar keyin kiritadi)
    video_count = int(b.get("video_count") or 0)
    operator_pay = _shoot_op_pay(operator, room, shoot_type, video_count)
    if _promo_unpaid_shoot(operator, b.get("project"), sdate):
        operator_pay = 0   # Safari tanlovi ichki syomka — operator puli yo'q
    conn = get_db()
    # Xona bandligi (white/black) — Kadr Studio + Kadr Media birga
    conflict = _room_conflict(conn, room, sdate, start_time, end_time)
    if conflict:
        conn.close()
        return {"error": _conflict_msg(conflict)}, 409
    sql = """INSERT INTO shoots (project_id, project, shoot_type, operator, operator_pay, sdate, start_time, end_time, room, video_count, status, note, created_by)
             VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)"""
    params = (b.get("project_id"), b.get("project") or "", shoot_type, operator,
              operator_pay, sdate, start_time, end_time, room, video_count, "active", b.get("note") or "", user["name"])
    if IS_PG:
        sid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        sid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "syomka belgiladi",
              f"#{sid} {b.get('project')} · {SHOOT_TYPES[shoot_type]}"
              + (f" · {operator} (+{operator_pay})" if operator else ""))
    conn.commit()
    row = dict(conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone())
    conn.close()
    time_str = (f" {start_time}–{end_time}" if start_time and end_time else (f" {start_time}" if start_time else ""))
    loc_lbl = {"white": "1-xona", "black": "2-xona"}.get(room, "Boshqa joy (tashqi)")
    if operator and room == "tashqi" and shoot_type == "reels":
        op_line = f"\n👤 Operator: {operator} (har video {_external_video_rate(operator):,} so'm — video soni keyin kiritiladi)".replace(",", " ")
    elif operator:
        op_line = f"\n👤 Operator: {operator} (+{operator_pay:,} so'm)".replace(",", " ")
    else:
        op_line = ""
    send_telegram(
        f"🎬 <b>Syomka belgilandi</b>\n📁 {b.get('project') or '—'}\n📍 {loc_lbl}\n🎥 {SHOOT_TYPES[shoot_type]}"
        + op_line
        + f"\n📅 {sdate}{time_str}\n👮 {user['name']}"
    )
    return row


def api_shoot_videos(user, sid, b):
    """Loyiha rahbari (yoki CEO/koordinator) TASHQI syomka video sonini kiritadi →
    operator puli = video soni × stavka (Said 20k / Umid 10k)."""
    conn = get_db()
    ex = conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    role = user["role"]
    is_lead_of = role == "lead" and ex.get("project") in lead_project_names(user["name"])
    if role not in ("ceo", "coordinator") and not is_lead_of:
        conn.close()
        return {"error": "Faqat loyiha rahbari yoki CEO video sonini kirita oladi"}, 403
    try:
        count = max(0, int(b.get("video_count") or 0))
    except (ValueError, TypeError):
        count = 0
    room = ex.get("room") or "tashqi"
    pay = _shoot_op_pay(ex.get("operator"), room, ex.get("shoot_type"), count)
    if _promo_unpaid_shoot(ex.get("operator"), ex.get("project"), ex.get("sdate")):
        pay = 0
    conn.execute("UPDATE shoots SET video_count=?, operator_pay=? WHERE id=?", (count, pay, sid))
    log_audit(conn, user["name"], "syomka video soni kiritdi",
              f"#{sid} {ex.get('project')} · {count} video · {pay} so'm ({ex.get('operator')})")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone())
    conn.close()
    return row


def api_cancel_shoot(user, sid):
    """Syomkani bekor qilish — operator puli hisoblanmaydi, tarixda qizil qoladi."""
    conn = get_db()
    ex = conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    conn.execute("UPDATE shoots SET status='bekor_qilindi' WHERE id=?", (sid,))
    log_audit(conn, user["name"], "syomka bekor qildi", f"#{sid} {ex['project']}")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone())
    conn.close()
    send_telegram(f"🚫 <b>Syomka bekor qilindi</b>\n📁 {ex['project']}\n👮 {user['name']}")
    return row


def api_shoot_backstage_ready(user, sid):
    """Gulmira (yoki CEO) syomka uchun backstage tayyorlangani belgilaydi —
    BACKSTAGE_DEADLINE'gacha bosilmasa, jarima avtomatik yoziladi (cron)."""
    if user["role"] != "ceo" and user["name"] != BACKSTAGE_PERSON:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    ex = conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    conn.execute("UPDATE shoots SET backstage_ready=1, backstage_by=?, backstage_at=? WHERE id=?",
                 (user["name"], now_local(), sid))
    log_audit(conn, user["name"], "backstage tayyor deb belgiladi", f"#{sid} {dict(ex).get('project')}")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM shoots WHERE id=?", (sid,)).fetchone())
    conn.close()
    return row


def api_studio_backstage_ready(user, sid):
    """Gulmira (yoki CEO) — Kadr Studio broni uchun backstage tayyorlangani
    belgilaydi (2-bosqich: shoots bilan bir xil, faqat studio_bookings uchun)."""
    if user["role"] != "ceo" and user["name"] != BACKSTAGE_PERSON:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    ex = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    conn.execute("UPDATE studio_bookings SET backstage_ready=1, backstage_by=?, backstage_at=? WHERE id=?",
                 (user["name"], now_local(), sid))
    log_audit(conn, user["name"], "backstage tayyor deb belgiladi (studio)", f"#{sid} {dict(ex).get('client_name')}")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM studio_bookings WHERE id=?", (sid,)).fetchone())
    conn.close()
    return row


def api_studio_service_ready(user, sid):
    """Gulmira (yoki CEO) — Kadr Studio broni uchun mijozga servis (choy/qahva/suv/
    shirinlik) berilganini belgilaydi. SERVICE_DEADLINE'gacha bosilmasa, jarima
    avtomatik yoziladi (cron, backstage bilan bir xil andoza)."""
    if user["role"] != "ceo" and user["name"] != SERVICE_PERSON:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    ex = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (sid,)).fetchone()
    if not ex:
        conn.close()
        return None
    conn.execute("UPDATE studio_bookings SET service_ready=1, service_by=?, service_at=? WHERE id=?",
                 (user["name"], now_local(), sid))
    log_audit(conn, user["name"], "servis berildi deb belgiladi (studio)", f"#{sid} {dict(ex).get('client_name')}")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM studio_bookings WHERE id=?", (sid,)).fetchone())
    conn.close()
    return row


def api_studio_timelapse_pending(token):
    """Kadr Jarvis OS (mini PC) — tugagan, hali taymlaps yuborilmagan bronlar
    ro'yxatini so'raydi. Faqat oxirgi 3 kun ichida tugaganlar (Frigate'ning
    uzluksiz yozuvi ~5 kun saqlanadi, undan keyin kesib bo'lmaydi)."""
    if token != STUDIO_TIMELAPSE_TOKEN:
        return {"error": "Ruxsat yo'q"}, 403
    now = uz_now()
    today = now.date()
    cutoff = (today - datetime.timedelta(days=3)).isoformat()
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT id, room, client_name, bdate, start_time, end_time FROM studio_bookings "
        "WHERE (status IS NULL OR status<>'bekor_qilindi') AND (timelapse_sent IS NULL OR timelapse_sent=0) "
        "AND bdate>=? AND bdate<=? ORDER BY bdate, start_time",
        (cutoff, today.isoformat())).fetchall()]
    conn.close()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    pending = [r for r in rows if f"{r['bdate']} {r['end_time'] or '23:59'}:00" <= now_str]
    return {"ok": True, "bookings": pending}


def api_studio_timelapse_done(token, b):
    """Kadr Jarvis OS (mini PC) — taymlaps tayyorlanib Telegramga yuborilgandan
    keyin shu bronni 'bajarildi' deb belgilaydi (qayta ishlanmasin)."""
    if token != STUDIO_TIMELAPSE_TOKEN:
        return {"error": "Ruxsat yo'q"}, 403
    sid = b.get("id")
    if not sid:
        return {"error": "id kerak"}, 400
    conn = get_db()
    conn.execute("UPDATE studio_bookings SET timelapse_sent=1 WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return {"ok": True}


def api_studio_timelapse_upload(token, b):
    """Kadr Jarvis OS (mini PC) — tayyor (tezlashtirilgan) taymlaps videoni
    yuboradi (`video`: data:video/mp4;base64,...). Dashboard o'zining
    TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID'i bilan Telegramga jo'natadi (mini
    PC'da bu kredensiallarni saqlash shart emas) va muvaffaqiyatli bo'lsa
    bronni 'bajarildi' deb belgilaydi.
    `id` berilmasa (bronsiz, qo'lda/ad-hoc so'rov) — `caption` to'g'ridan-to'g'ri
    ishlatiladi, bron jadvaliga tegilmaydi."""
    if token != STUDIO_TIMELAPSE_TOKEN:
        return {"error": "Ruxsat yo'q"}, 403
    sid = b.get("id")
    data_url = b.get("video") or ""
    if not data_url.startswith("data:video"):
        return {"error": "video kerak"}, 400
    try:
        _header, b64data = data_url.split(",", 1)
    except ValueError:
        return {"error": "Video fayl noto'g'ri formatda"}, 400
    if len(b64data) > 70 * 1024 * 1024:
        return {"error": "Video juda katta (50MB dan oshmasin)"}, 400
    try:
        video_bytes = base64.b64decode(b64data)
    except Exception:
        return {"error": "Video fayl noto'g'ri formatda"}, 400
    if not sid:
        caption = (b.get("caption") or "🎥 Taymlaps tayyor").strip()
        ok = send_telegram_video(video_bytes, caption)
        return {"ok": True} if ok else ({"error": "Telegramga yuborishda xato"}, 502)
    conn = get_db()
    row = conn.execute("SELECT * FROM studio_bookings WHERE id=?", (sid,)).fetchone()
    conn.close()
    if not row:
        return {"error": "Bron topilmadi"}, 404
    row = dict(row)
    room_label = STUDIO_ROOMS.get(row.get("room"), {}).get("label", row.get("room"))
    caption = (
        f"🎥 <b>{row.get('client_name') or 'Mijoz'}</b> uchun taymlaps tayyor\n"
        f"📍 {room_label} · {row.get('bdate')}"
    )
    ok = send_telegram_video(video_bytes, caption)
    if ok:
        conn = get_db()
        conn.execute("UPDATE studio_bookings SET timelapse_sent=1 WHERE id=?", (sid,))
        conn.commit()
        conn.close()
        return {"ok": True}
    return {"error": "Telegramga yuborishda xato"}, 502


def api_delete_shoot(user, sid):
    conn = get_db()
    conn.execute("DELETE FROM shoots WHERE id=?", (sid,))
    log_audit(conn, user["name"], "syomka o'chirdi", f"#{sid}")
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  SSENARIST KABINETI (tasdiqlangan ssenariy uchun pul)
# ------------------------------------------------------------
def is_scenarist(user):
    return bool(user) and user["name"] in SCENARIST_PAY


def api_scenarist(user):
    """Ssenaristning o'z kabineti — tasdiqlangan ssenariylar va hisoblangan pul."""
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM scenarist_scripts WHERE author=? ORDER BY id DESC", (user["name"],)
    ).fetchall()]
    conn.close()
    active = [r for r in rows if (r.get("status") or "active") != "bekor_qilindi"]
    rate = SCENARIST_PAY.get(user["name"], 0)
    return {
        "rate": rate,
        "count": len(active),
        "earned": sum(r.get("amount") or 0 for r in active),
        "scripts": rows,
    }


def api_create_scenarist_script(user, b):
    rate = SCENARIST_PAY.get(user["name"], 0)
    sdate = b.get("sdate") or uz_today().isoformat()
    try:
        client_amount = max(int(b.get("client_amount") or 0), 0)
    except (ValueError, TypeError):
        client_amount = 0
    conn = get_db()
    sql = """INSERT INTO scenarist_scripts (author, project, client, title, amount, client_amount, status, sdate, note)
             VALUES (?,?,?,?,?,?,?,?,?)"""
    params = (user["name"], b.get("project") or "", b.get("client") or "",
              b.get("title") or "Nomsiz ssenariy", rate, client_amount, "active", sdate, b.get("note") or "")
    if IS_PG:
        sid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        sid = conn.execute(sql, params).lastrowid
    # Mijozdan ALOHIDA to'lov olinadigan bo'lsa (loyiha oylik puliga kirmagan) —
    # bu HALI kompaniya kirimiga YOZILMAYDI (mijoz hali to'lamagan!). Faqat
    # o'sha loyihaning "ssenariy qarzi" sifatida qayd etiladi (client_paid=0) —
    # mijoz haqiqatan to'laganda, alohida "qarzni yopish" amali orqali daftarga
    # tushadi. Ssenaristning o'z puli (yuqoridagi `amount`) esa bunga bog'liq
    # emas — darhol uning maoshiga qo'shiladi (montajchi/operator kabi).
    log_audit(conn, user["name"], "ssenariy kiritdi", f"#{sid} {b.get('title')} (+{rate})"
              + (f" · mijoz qarzi {client_amount}" if client_amount else ""))
    conn.commit()
    row = dict(conn.execute("SELECT * FROM scenarist_scripts WHERE id=?", (sid,)).fetchone())
    conn.close()
    send_telegram(
        f"✍️ <b>Ssenariy kiritildi</b>\n{b.get('title') or ''}\n"
        f"👤 {user['name']} — qabul qilindi"
        + (f"\n📁 {b.get('project')}" if b.get("project") else "")
        + (f"\n💰 Mijoz qarzi (hali to'lanmagan): {client_amount:,} so'm".replace(",", " ") if client_amount else "")
    )
    return row


def api_cancel_scenarist_script(user, sid):
    """Mijoz bekor qilsa — pul kabinetdan minus bo'ladi (bekor qilindi holati)."""
    conn = get_db()
    ex = conn.execute("SELECT * FROM scenarist_scripts WHERE id=? AND author=?", (sid, user["name"])).fetchone()
    if not ex:
        conn.close()
        return None
    ex = dict(ex)
    conn.execute("UPDATE scenarist_scripts SET status='bekor_qilindi' WHERE id=?", (sid,))
    log_audit(conn, user["name"], "ssenariy bekor qildi", f"#{sid} {ex['title']} (−{ex['amount']})")
    conn.commit()
    row = dict(conn.execute("SELECT * FROM scenarist_scripts WHERE id=?", (sid,)).fetchone())
    conn.close()
    return row


def api_delete_scenarist_script(user, sid):
    conn = get_db()
    conn.execute("DELETE FROM scenarist_scripts WHERE id=? AND author=?", (sid, user["name"]))
    log_audit(conn, user["name"], "ssenariy o'chirdi", f"#{sid}")
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  MAOSH (payroll) — fiksa + rahbarlik + dinamik daromadlar
# ------------------------------------------------------------
def get_usd_rate():
    conn = get_db()
    row = conn.execute("SELECT svalue FROM settings WHERE skey='usd_rate'").fetchone()
    conn.close()
    try:
        return int(row["svalue"]) if row and row["svalue"] else DEFAULT_USD_RATE
    except (ValueError, TypeError):
        return DEFAULT_USD_RATE


def api_set_usd_rate(user, b):
    try:
        v = int(b.get("rate") or 0)
    except (ValueError, TypeError):
        v = 0
    if v <= 0:
        return {"error": "Noto'g'ri kurs"}
    conn = get_db()
    conn.execute("DELETE FROM settings WHERE skey='usd_rate'")
    conn.execute("INSERT INTO settings (skey, svalue) VALUES ('usd_rate', ?)", (str(v),))
    log_audit(conn, user["name"], "USD kursini o'zgartirdi", f"1$ = {v} so'm")
    conn.commit()
    conn.close()
    return {"ok": True, "rate": v}


# Piece-work daromadlari — FAQAT shu oy (maosh oylik bo'lishi uchun; sana bo'yicha filtr).
def _op_earn(conn, name, ym=None):
    ym = ym or uz_now().strftime("%Y-%m")
    like = ym + "%"
    a = conn.execute("SELECT COALESCE(SUM(operator_pay),0) AS s FROM studio_bookings WHERE operator=? AND bdate LIKE ? AND (status IS NULL OR status<>'bekor_qilindi') AND (backstage_penalized IS NULL OR backstage_penalized=0)", (name, like)).fetchone()["s"] or 0
    b = conn.execute("SELECT COALESCE(SUM(operator_pay),0) AS s FROM shoots WHERE operator=? AND sdate LIKE ? AND (status IS NULL OR status<>'bekor_qilindi') AND (backstage_penalized IS NULL OR backstage_penalized=0)", (name, like)).fetchone()["s"] or 0
    return a + b


def _scenarist_earn(conn, name, ym=None):
    ym = ym or uz_now().strftime("%Y-%m")
    return conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM scenarist_scripts WHERE author=? AND sdate LIKE ? AND (status IS NULL OR status<>'bekor_qilindi')", (name, ym + "%")).fetchone()["s"] or 0


def _montaj_earn(conn, name, ym=None):
    ym = ym or uz_now().strftime("%Y-%m")
    return conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM videos WHERE editor=? AND approved_at LIKE ? AND status IN ('qabul_qilindi','joylandi')", (name, ym + "%")).fetchone()["s"] or 0


# PROJECT_STAGES — loyiha bosqichlari (eski LEAD_STAGES, CRM uchun LEAD_STAGES dict qo'shildi)
PROJECT_STAGES = ("ssenariy", "syomka", "montaj", "tasdiq", "joylash")


def _norm_name(s):
    """Loyiha nomini taqqoslash uchun soddalashtiradi (registrsiz, umumiy so'zlarsiz)."""
    s = (s or "").lower().strip()
    for w in ("loyihasi", "loyiha", "treding", "trading", "(", ")"):
        s = s.replace(w, " ")
    return " ".join(s.split())


def _find_project(projects, cfg_name):
    """Config nomiga mos loyihani topadi (aniq yoki kuchli so'z mosligi bo'yicha)."""
    key = _norm_name(cfg_name)
    ktok = set(key.split())
    for p in projects:
        pn = _norm_name(p["name"])
        if pn == key:
            return p
        common = ktok & set(pn.split())
        if any(len(w) > 3 for w in common):  # kamida bitta uzun so'z umumiy
            return p
    return None


# ---- O'tgan oy uchun loyiha holatini tiklash -------------------------------------------------
# «Loyihalar»dagi hisoblagichlar oy almashganda yangi davrga o'tkaziladi (done − prev_done = 0), shuning
# uchun o'tgan oyning Rahbarlik puli va Kechikish jarimasini JONLI holatdan hisoblasak noto'g'ri chiqadi
# (Rahbarlik nolga tushadi, jarima esa bekorga paydo bo'ladi). O'tgan oy uchun yopilgan davrlar jurnalidan
# (project_period_log) foydalanamiz: unda har davr natijasi yozib qo'yilgan.
def _txt(v):
    """Postgres sana ustunlarini (datetime) ham, SQLite matnini ham bir xil matn ko'rinishiga keltiradi."""
    return "" if v is None else str(v)


# O'tgan oy hisobini tiklashdagi bilinadigan tuzatishlar (CEO bilan tasdiqlangan; joriy ma'lumot o'sha oydan keyin
# o'zgargan holatlar uchun): har oy bo'yicha — loyiha o'sha oyda kimga tegishli edi va qaysi loyiha rahbarlik pulidan
# chiqariladi. Noyabr 2026: Estelife 5-dekabrda Umidga o'tkazilgan (noyabrda Samandarniki edi); KADR AKADEMIYA
# rejasi 1-dekabrdan boshlangan (noyabrda hisoblanmagan — Shodiyaning to'langan 3 151 534 so'mi bilan tasdiqlangan).
PAST_MONTH_FIXES = {
    "2026-11": {
        "responsible": {"Estelife klinika": "Samandar"},
        "exclude_projects": ("KADR AKADEMIYA",),
    },
}


def _past_fix(ym):
    return PAST_MONTH_FIXES.get(ym) or {}


def _is_past_month(ym):
    return ym < uz_today().strftime("%Y-%m")


def _mid_month(d_from, d_to):
    """Ikki sana (ISO) oralig'ining o'rtasi tushgan oy 'YYYY-MM'."""
    a = datetime.date.fromisoformat(d_from)
    b = datetime.date.fromisoformat(d_to)
    return (a + (b - a) / 2).strftime("%Y-%m")


def _log_period_month(l):
    pto = _txt(l["period_to"])[:10]
    pfrom = _txt(l["period_from"])[:10]
    if not pto:
        return None
    try:
        if pfrom:
            return _mid_month(pfrom, pto)
        return (datetime.date.fromisoformat(pto) - datetime.timedelta(days=15)).strftime("%Y-%m")
    except ValueError:
        return None


def _project_state_for_month(conn, p, ym):
    """Loyiha `ym` oyida qanday holatda bo'lgan: {plan, done{col: n}, self_post, self_script, known}.
    1) shu oyga tushgan yopilgan davrlar (jurnal); 2) hali yopilmagan joriy davr shu oyga tushsa — jonli hisoblagich;
    Shu oyga tegishli ma'lumot topilmasa (known=False) — loyiha jarima/rahbarlik hisobiga kirmaydi."""
    cols = DONE_COLS
    st = {"plan": 0, "done": {c: 0 for c in cols}, "self_post": bool(p.get("self_post")),
          "self_script": bool(p.get("self_script")), "known": False}
    rows = [l for l in conn.execute(
        "SELECT * FROM project_period_log WHERE project_id=? ORDER BY id", (p["id"],)).fetchall()
        if _log_period_month(l) == ym]
    for l in rows:
        st["known"] = True
        st["plan"] = l["plan"] or 0
        st["self_post"] = bool(l["self_post"])
        st["self_script"] = bool(l["self_script"])
        for c in cols:
            st["done"][c] += l[c] or 0
    if st["known"]:
        return st
    start = _txt(p.get("prev_period"))[:10]
    today = uz_today()
    try:
        open_month = _mid_month(start, today.isoformat()) if start else today.strftime("%Y-%m")
    except ValueError:
        open_month = today.strftime("%Y-%m")
    if open_month == ym:
        st["known"] = True
        st["plan"] = p.get("plan") or 0
        for c in cols:
            st["done"][c] = max((p.get(c) or 0) - (p.get("prev_" + c) or 0), 0)
    return st


def _frozen_in_month(p, ym):
    """Muzlatilgan va muzlatilgan sana shu oydan keyin emas (keyingi oyda muzlatilgan bo'lsa, shu oyda faol edi)."""
    return bool(p.get("frozen")) and (_txt(p.get("frozen_at"))[:7] or "0000-00") <= ym


def _leadership_pay(conn, name, rate, ym=None):
    """Rahbarlik puli: rahbar MAS'UL (responsible) bo'lgan har loyiha uchun.
    Har loyihaning o'z stavkasi (lead_usd: 30$, 50$ yoki 70$) × reja bajarilishi foizi (cap 100%).
    Reja kiritilmagan bo'lsa — bosqichlar bajarilish ulushiga proportsional,
    FAQAT o'sha bosqich shu OYDA tayyor bo'lgan bo'lsa (activity jurnali orqali)."""
    ym = ym or uz_now().strftime("%Y-%m")
    past = _is_past_month(ym)
    if past:
        fx = _past_fix(ym)
        resp_fix = fx.get("responsible") or {}
        projects = [dict(r) for r in conn.execute("SELECT * FROM projects").fetchall()]
        projects = [p for p in projects if resp_fix.get(p["name"], p.get("responsible")) == name
                    and p["name"] not in (fx.get("exclude_projects") or ())]
    else:
        projects = [dict(r) for r in conn.execute(
            "SELECT * FROM projects WHERE responsible=?", (name,)).fetchall()]
    total, details = 0, []
    for p in projects:
        if past and _txt(p.get("created_at"))[:7] > ym:
            continue   # loyiha shu oyda hali yo'q edi
        frozen_now = _frozen_in_month(p, ym) if past else p.get("frozen")
        if frozen_now:
            # Muzlatilgan — hech qanday pul hisoblanmaydi, faqat ko'rinish uchun
            details.append({"project": p["name"], "matched": p["name"], "usd": 0,
                            "pct": 0, "byPlan": False, "full": False, "rate": p.get("lead_usd") or 0,
                            "frozen": True})
            continue
        self_post = bool(p.get("self_post"))
        self_script = bool(p.get("self_script"))
        plan = p.get("plan") or 0
        hist = None
        if past:
            hist = _project_state_for_month(conn, p, ym)
            self_post, self_script, plan = hist["self_post"], hist["self_script"], hist["plan"]
        done_cols = [c for c in DONE_COLS if not (self_post and c == "done_joylash")
                     and not (self_script and c == "done_ssenariy")]
        if plan > 0 and done_cols:
            # JORIY davr uchun: umrbod jamlanuvchi son (done_X) minus oxirgi
            # muzlatish chegarasi (prev_done_X) — muzlatilgan qism qayta hisoblanmaydi.
            if hist is not None:
                done_total = sum(hist["done"][c] for c in done_cols)
            else:
                done_total = sum(max((p.get(c) or 0) - (p.get("prev_" + c) or 0), 0) for c in done_cols)
            denom = plan * len(done_cols)
            pct = min(done_total / denom, 1.0) if denom else 0.0
            by_plan = True
        else:
            # Reja yo'q (bir martalik loyiha) — bosqichlar bajarilish ULUSHIGA
            # proportsional (0 bosqich tayyor = 0%, hammasi tayyor = 100%), VA
            # har bosqich FAQAT haqiqatan "tayyor" bo'lgan OYIDA hisoblanadi
            # (activity jurnali, created_at). Aks holda tugagan bir martalik
            # loyiha uchun keyingi HAR OY qayta-qayta pul to'lanaverar edi.
            stages = [s for s in PROJECT_STAGES if not (self_post and s == "joylash")
                      and not (self_script and s == "ssenariy")]
            done_n = 0
            for st in stages:
                if not past and (p.get(st) or "") != "tayyor":
                    continue   # (o'tgan oyda holat keyin 'kutilmoqda'ga qaytarilgan — faqat faollik jurnali)
                row = conn.execute(
                    "SELECT 1 FROM activity WHERE project_id=? AND stage=? AND status='tayyor' "
                    "AND created_at LIKE ? LIMIT 1",
                    (p["id"], st, ym + "%")).fetchone()
                if row:
                    done_n += 1
            pct = (done_n / len(stages)) if stages else 0.0
            by_plan = False
        base_usd = p.get("lead_usd") or LEADERSHIP_USD_FULL
        usd = int(round(base_usd * pct))
        total += usd * rate
        details.append({"project": p["name"], "matched": p["name"], "usd": usd,
                        "pct": int(round(pct * 100)), "byPlan": by_plan, "full": pct >= 1.0,
                        "rate": base_usd})
    return total, details


def _creative_counts(conn, ym):
    """{loyiha: {accepted, used, pending, rejected}} — shu oy uchun. Qabul qilinganlar
    QAROR sanasi (decided_at) bo'yicha, kutilayotganlar yaratilgan sana bo'yicha."""
    out = {}
    for r in conn.execute(
            "SELECT project, status, created_at, decided_at FROM creative_ideas").fetchall():
        d = out.setdefault(r["project"], {"accepted": 0, "used": 0, "pending": 0, "rejected": 0})
        st = r["status"]
        if st in ("qabul", "ishlatildi") and (r["decided_at"] or "").startswith(ym):
            d["accepted"] += 1
            if st == "ishlatildi":
                d["used"] += 1
        elif st == "taklif" and (r["created_at"] or "").startswith(ym):
            d["pending"] += 1
        elif st == "rad" and (r["decided_at"] or "").startswith(ym):
            d["rejected"] += 1
    return out


def _creative_pay(conn, name, rate, ym=None):
    """Kreativ strateg puli: har loyiha uchun stavka ($) × (qabul qilingan g'oyalar /
    talab, cap 100%). Muzlatilgan yoki topilmagan loyiha = $0 (rahbarlik puli kabi).
    Qaytaradi: (jami so'm, [loyiha tafsilotlari])."""
    ym = ym or uz_now().strftime("%Y-%m")
    if name != CREATIVE_STRATEGIST or ym < CREATIVE_START_MONTH:
        return 0, []
    counts = _creative_counts(conn, ym)
    projs = {r["name"]: dict(r) for r in conn.execute("SELECT name, frozen FROM projects").fetchall()}
    total, details = 0, []
    for pname, pc in CREATIVE_PROJECTS.items():
        need = pc["ideas"]
        c = counts.get(pname, {})
        acc, used = c.get("accepted", 0), c.get("used", 0)
        info = projs.get(pname)
        if info is None or info.get("frozen"):
            details.append({"project": pname, "matched": pname, "usd": 0, "pct": 0, "rate": pc["usd"],
                            "accepted": acc, "used": used, "need": need, "frozen": True})
            continue
        acc_pct = min(acc / need, 1.0) if need else 0.0
        used_pct = min(used / need, 1.0) if need else 0.0
        w = CREATIVE_EXEC_WEIGHT
        pct = (1 - w) * acc_pct + w * used_pct
        usd = int(round(pc["usd"] * pct))
        total += usd * rate
        details.append({"project": pname, "matched": pname, "usd": usd, "pct": int(round(pct * 100)),
                        "rate": pc["usd"], "accepted": acc, "used": used, "need": need,
                        "byPlan": True, "full": pct >= 1.0})
    return total, details


def _creative_pay_final(conn, name, rate, ym, today):
    """Kreativ strateg YAKUNIY haqi: faqat qabul qilingan g'oyalar bo'yicha haq.
    2026-10-14: kun yopishga BOG'LANMAGAN (avval yopilgan kunlar ulushiga ko'paytirilardi) —
    qabul qilingan g'oya puli to'liq hisoblanadi. Qaytaradi: (summa, tafsilot, None, None)."""
    cp, det = _creative_pay(conn, name, rate, ym)
    return cp, det, None, None


def _studio_client_bonus(conn):
    n = conn.execute("SELECT COUNT(*) AS n FROM studio_bookings WHERE (status IS NULL OR status<>'bekor_qilindi')").fetchone()["n"]
    return (n or 0) * STUDIO_CLIENT_BONUS


def _smm_done_count(conn, name, ym):
    """Shu oyda bajarilgan deb belgilangan SMM loyihalari soni."""
    ph = ",".join(["?"] * len(SMM_PROJECTS))
    return conn.execute(
        f"SELECT COUNT(DISTINCT project) AS n FROM smm_done WHERE person=? AND ym=? AND project IN ({ph})",
        tuple([name, ym] + SMM_PROJECTS),
    ).fetchone()["n"] or 0


def is_smm_user(user):
    return bool(user) and (SALARY.get(user["name"], {}).get("usd") or {}).get("SMM") is not None


def api_smm(user):
    ym = uz_now().strftime("%Y-%m")
    conn = get_db()
    done = {r["project"] for r in conn.execute(
        "SELECT project FROM smm_done WHERE person=? AND ym=?", (user["name"], ym)).fetchall()}
    conn.close()
    return {"ym": ym, "projects": [{"name": p, "done": p in done} for p in SMM_PROJECTS]}


def api_smm_toggle(user, b):
    project = b.get("project")
    if project not in SMM_PROJECTS:
        return {"error": "Noto'g'ri loyiha"}
    ym = uz_now().strftime("%Y-%m")
    conn = get_db()
    ex = conn.execute("SELECT id FROM smm_done WHERE person=? AND ym=? AND project=?",
                      (user["name"], ym, project)).fetchone()
    if ex:
        conn.execute("DELETE FROM smm_done WHERE id=?", (ex["id"],))
        done = False
    else:
        conn.execute("INSERT INTO smm_done (person, project, ym) VALUES (?,?,?)", (user["name"], project, ym))
        done = True
    log_audit(conn, user["name"], "SMM loyiha belgiladi", f"{project} · {'bajarildi' if done else 'olib tashlandi'}")
    conn.commit()
    conn.close()
    return {"ok": True, "project": project, "done": done}


def _late_days_this_month(late_since, today):
    """late_since — biror ish birinchi marta 'kechikkan' deb hisoblangan sana
    (deadline+1 kun yoki QC muhlatidan keyingi kun). Faqat JORIY OYGA tegishli
    kechikish kunlarini qaytaradi — oy boshidan oldingi kechikish o'tgan oy
    uchun allaqachon hisoblangan/yopilgan hisoblanadi, yangi oyga o'tmaydi."""
    month_start = datetime.date(today.year, today.month, 1)
    start = max(late_since, month_start)
    return max((today - start).days + 1, 0)


def _pace_days_elapsed_and_total(today):
    """Joriy oyda: bugungacha (bugun kiradi) va butun oydagi KALENDAR kunlari
    soni (yakshanba HAM kiradi — video postlanishi ish kuniga bog'liq emas,
    haftaning istalgan kunida chiqishi mumkin) — pace hisob-kitobi uchun."""
    from calendar import monthrange
    total = monthrange(today.year, today.month)[1]
    elapsed = today.day
    return elapsed, total


def _projects_for_past_month(conn, live_projects, ym):
    """api_projects() ro'yxatini o'tgan oy holatiga keltiradi (davrlar jurnalidan): reja, bajarilgan sonlar,
    muzlatilganlik. Muddat (deadline) o'sha paytda tizim tomonidan oy oxiriga qo'yilgan edi — kechikkan emas."""
    out = []
    for p in live_projects:
        if _txt(p.get("created_at"))[:7] > ym:
            continue
        q = dict(p)
        fx = _past_fix(ym)
        if q.get("name") in (fx.get("exclude_projects") or ()):
            continue
        if q.get("name") in (fx.get("responsible") or {}):
            q["responsible"] = fx["responsible"][q["name"]]
        st = _project_state_for_month(conn, q, ym)
        cols = [c for c in DONE_COLS if not (st["self_post"] and c == "done_joylash")
                and not (st["self_script"] and c == "done_ssenariy")]
        q["plan"] = st["plan"]
        q["selfPost"], q["selfScript"] = st["self_post"], st["self_script"]
        for c in DONE_COLS:
            q["cur_" + c] = st["done"][c]
        q["frozen"] = _frozen_in_month(q, ym)
        q["overdue"] = False
        # «Tayyor» loyiha (barcha bosqich shu oyda tayyor deb belgilangan) jarimaga tushmaydi — holat keyin
        # yangi davrga o'tishda 'kutilmoqda'ga qaytgani uchun, faollik jurnalidan tekshiramiz.
        stages = [x for x in PROJECT_STAGES if not (st["self_post"] and x == "joylash")
                  and not (st["self_script"] and x == "ssenariy")]
        ready = {r["stage"] for r in conn.execute(
            "SELECT DISTINCT stage FROM activity WHERE project_id=? AND status='tayyor' AND created_at LIKE ?",
            (q["id"], ym + "%")).fetchall()}
        q["fullyDone"] = bool(stages and all(x in ready for x in stages)) or bool(
            st["plan"] > 0 and cols and all(st["done"][c] >= st["plan"] for c in cols))
        out.append(q)
    return out


def _lateness_penalty(conn, name, today):
    """Kechikish jarimasi (FAQAT shu oyga tegishli kunlar uchun, so'mda): rahbar
    kechikkan loyihalari (kuniga LATE_PROJECT_PER_DAY) + Said sifat nazorati
    kechikishi (1 kun muhlatdan keyin kuniga LATE_QC_PER_DAY) + reja sur'atidan
    ortda qolish (PACE_PENALTY_PER_UNIT/video, PACE_GRACE_UNITS bo'shliq bilan).
    Fiksaning PENALTY_CAP_PCT ulushida cheklangan. Loyiha/video o'tgan oydan beri
    kechikkan bo'lsa ham, faqat joriy oy kunlari sanaladi (oldingi oy uchun
    jarima o'sha oyda allaqachon hisoblangan/arxivlangan).
    Montaj kechikishi bu yerda YO'Q (u alohida 0/yarim pul bilan jazolangan).
    Qaytaradi: (jarima>=0, {raw, cap, items})."""
    items, raw = [], 0
    all_projects = api_projects()
    if _is_past_month(today.strftime("%Y-%m")):
        all_projects = _projects_for_past_month(conn, all_projects, today.strftime("%Y-%m"))
    # 1) Kechikkan loyihalar — mas'ul rahbar (yagona umumiy deadline)
    for p in all_projects:
        if p.get("responsible") != name or p["fullyDone"] or p.get("frozen") or not p.get("overdue"):
            continue
        try:
            deadline_date = datetime.date.fromisoformat(p["deadline"])
        except (ValueError, TypeError):
            continue
        days = _late_days_this_month(deadline_date + datetime.timedelta(days=1), today)
        if days <= 0:
            continue
        amt = days * LATE_PROJECT_PER_DAY
        raw += amt
        items.append({"type": "project", "name": p["name"], "days": days, "amount": amt})
    # 1b) Pace-asosli kechikish — reja/kun sur'atiga qarab, oy oxirini kutmasdan
    if today.isoformat() >= PACE_START_DATE:
        elapsed, total_wd = _pace_days_elapsed_and_total(today)
        if total_wd:
            for p in all_projects:
                if p.get("responsible") != name or p["fullyDone"] or p.get("frozen"):
                    continue
                plan = p.get("plan") or 0
                if plan <= 0:
                    continue
                expected = plan * elapsed / total_wd
                # Ssenariy — ALOHIDA 10-sana qoidasi bilan (pastda, 1c), bu yerda
                # tekshirilmaydi (ikki xil ssenariy-jarima bir loyihaga tushmasin).
                # Yakuniy bosqich sur'ati — butun jarayon (ssenariydan postgacha)
                final_col = "cur_done_tasdiq" if p.get("selfPost") else "cur_done_joylash"
                cur_final = p.get(final_col) or 0
                behind2 = int(expected) - cur_final - PACE_GRACE_UNITS
                if behind2 > 0:
                    amt2 = behind2 * PACE_PENALTY_PER_UNIT
                    raw += amt2
                    items.append({"type": "pace", "name": p["name"], "stage": "final",
                                  "behind": behind2, "amount": amt2})
    # 1c) Ssenariy — 10-sana qat'iy chegarasi. Shu kundan keyin ham shu oy
    # uchun reja bo'yicha ssenariy TO'LIQ tayyor bo'lmasa, har kun uchun —
    # rahbar VA ssenaristning IKKALASIGA ALOHIDA (ikkisi ham to'liq, bo'lib
    # emas) jarima. self_script (mijoz o'zi beradi) loyihalarda qo'llanmaydi.
    if today.isoformat() >= SSENARIY_DEADLINE_START and today.day > SSENARIY_DEADLINE_DAY:
        days_late = today.day - SSENARIY_DEADLINE_DAY
        for p in all_projects:
            if p.get("fullyDone") or p.get("selfScript") or p.get("frozen"):
                continue
            plan = p.get("plan") or 0
            if plan <= 0:
                continue
            cur_ssen = p.get("cur_done_ssenariy") or 0
            if cur_ssen >= plan:
                continue
            amt = days_late * SSENARIY_PENALTY_PER_DAY
            if p.get("responsible") == name:
                raw += amt
                items.append({"type": "ssenariy_deadline", "role": "rahbar", "name": p["name"],
                              "days": days_late, "amount": amt})
            if p.get("ssenarist") == name:
                raw += amt
                items.append({"type": "ssenariy_deadline", "role": "ssenarist", "name": p["name"],
                              "days": days_late, "amount": amt})
    # 2) Sifat nazorati kechikishi — faqat Said (montaj qilingan, tekshirilmagan videolar)
    if name == "Said":
        rows = conn.execute("SELECT title, montaj_at FROM videos WHERE status='montaj_qilindi'").fetchall()
        for r in rows:
            m = _parse_dt(r["montaj_at"])
            if not m:
                continue
            late_since = m.date() + datetime.timedelta(days=QC_GRACE_DAYS + 1)
            days_late = _late_days_this_month(late_since, today)
            if days_late <= 0:
                continue
            amt = days_late * LATE_QC_PER_DAY
            raw += amt
            items.append({"type": "qc", "name": r["title"], "days": days_late, "amount": amt})
    cfg = SALARY.get(name, {})
    som = cfg.get("som") or {}
    fiksa = som.get("Fiksa") or sum(som.values())
    fiksa = _fiksa_for(name, today.strftime("%Y-%m"), fiksa)
    cap = int(fiksa * PENALTY_CAP_PCT) if fiksa else 0
    capped = min(raw, cap) if cap else raw
    return capped, {"raw": raw, "cap": cap, "items": items}


PENALTY_START_DATE = "2026-08-14"  # davomat jarimasi shu sanadan boshlab qo'llaniladi — undan
                                    # oldingi kechikishlar (tizim hali yo'q edi) hisobga kirmaydi

ABSENCE_WARN_TIME = "22:00"            # shu vaqtgacha dumaloq video tashlanmasa — ogohlantirish
ABSENCE_PENALTY_START_DATE = "2026-09-18"  # kelmaslik shu sanadan boshlab kechikish limitiga qo'shiladi
                                            # (retroaktiv emas — tizim shu kun joriy qilindi)

KASSA_CLOSE_PERSON = "Gulmira"
KASSA_PENALTY_PER_DAY = 50000      # Kassa KASSA_CLOSE_DEADLINE'gacha yopilmasa, shu kun uchun jarima
KASSA_CLOSE_DEADLINE = "22:00"
KASSA_PENALTY_START_DATE = "2026-08-15"  # bu jarima shu sanadan boshlab qo'llaniladi


def _kassa_penalty(conn, name, today):
    """Kassa KASSA_CLOSE_DEADLINE'gacha yopilmagan har bir kun uchun (faqat
    KASSA_CLOSE_PERSON uchun, KASSA_PENALTY_START_DATE'dan buyon) −KASSA_PENALTY_PER_DAY.
    Bugungi kun faqat muddat (22:00) o'tgan bo'lsagina hisobga kiradi."""
    if name != KASSA_CLOSE_PERSON:
        return 0, []
    ym = today.strftime("%Y-%m")
    closed_dates = {r["fdate"] for r in conn.execute(
        "SELECT fdate FROM daily_finance WHERE fdate LIKE ?", (ym + "%",)).fetchall()}
    now_time = uz_now().strftime("%H:%M")
    missed = []
    d = datetime.date(today.year, today.month, 1)
    while d <= today:
        iso = d.isoformat()
        if d.weekday() != 6 and iso >= KASSA_PENALTY_START_DATE and iso not in closed_dates:
            if d < today or now_time >= KASSA_CLOSE_DEADLINE:
                missed.append(iso)
        d += datetime.timedelta(days=1)
    return len(missed) * KASSA_PENALTY_PER_DAY, missed


BACKSTAGE_PERSON = "Gulmira"
BACKSTAGE_PENALTY_PER_SHOOT = 50000   # backstage tayyorlanmagan har syomka uchun Gulmiraga
BACKSTAGE_WARN_MINUTES = 40           # syomka boshlanganidan shuncha daqiqadan keyin ogohlantirish
BACKSTAGE_DEADLINE = "20:00"          # shu vaqtgacha ham tayyor bo'lmasa — jarima
BACKSTAGE_START_DATE = "2026-08-21"   # jarima shu sanadan boshlab qo'llaniladi (retroaktiv emas)


def _backstage_penalty(conn, name, ym):
    """Gulmiraga — shu oyda backstage tayyorlanmay jarimaga tortilgan har syomka
    (Kadr Media + Kadr Studio) uchun −50 000."""
    if name != BACKSTAGE_PERSON:
        return 0, 0
    n1 = conn.execute(
        "SELECT COUNT(*) AS n FROM shoots WHERE backstage_penalized=1 AND sdate LIKE ?",
        (ym + "%",)).fetchone()["n"] or 0
    n2 = conn.execute(
        "SELECT COUNT(*) AS n FROM studio_bookings WHERE backstage_penalized=1 AND bdate LIKE ?",
        (ym + "%",)).fetchone()["n"] or 0
    n = n1 + n2
    return n * BACKSTAGE_PENALTY_PER_SHOOT, n


SERVICE_PERSON = "Gulmira"
SERVICE_PENALTY_PER_SHOOT = 50000   # servis (choy/qahva/suv/shirinlik) berilmagan har bron uchun Gulmiraga
SERVICE_WARN_MINUTES = 30           # bron boshlanganidan shuncha daqiqadan keyin ogohlantirish
SERVICE_DEADLINE = "20:00"          # shu vaqtgacha ham tayyor bo'lmasa — jarima
SERVICE_START_DATE = "2026-09-11"   # jarima shu sanadan boshlab qo'llaniladi (retroaktiv emas)


def _service_penalty(conn, name, ym):
    """Gulmiraga — shu oyda mijozga servis (choy/qahva/suv/shirinlik) berilmay
    jarimaga tortilgan har Kadr Studio broni uchun −50 000."""
    if name != SERVICE_PERSON:
        return 0, 0
    n = conn.execute(
        "SELECT COUNT(*) AS n FROM studio_bookings WHERE service_penalized=1 AND bdate LIKE ?",
        (ym + "%",)).fetchone()["n"] or 0
    return n * SERVICE_PENALTY_PER_SHOOT, n


BRIEF_DEADLINE = "22:00"        # bugun shu vaqtgacha ertangi kun rejasi yuborilishi kerak
BRIEF_REMINDER_TIME = "18:00"   # shu vaqtda hali yozmaganlarga eslatma
BRIEF_START_DATE = "2026-08-20"  # talab shu sanadan boshlab qo'llaniladi (retroaktiv emas)


def _unclosed_days(conn, name, today):
    """CLOSE_GATES_FIKSA xodimlari uchun: shu oyda kun sarhisobi YOPILMAGAN ish kunlari
    (yakshanba/otpusksiz). Joriy oyda bugun hali hisobga kirmaydi (kun oxirida yopiladi);
    o'tgan (arxivlanayotgan) oyda oxirgi kun ham kiradi."""
    if name not in CLOSE_GATES_FIKSA:
        return []
    ym = today.strftime("%Y-%m")
    real = uz_today()
    past_month = ym < real.strftime("%Y-%m")
    closed = _closed_dates(conn, name, ym)
    otpusk = _otpusk_dates_set(conn, name, ym)
    out = []
    d = _effective_month_start(name, today)
    end = _effective_month_end(name, today)
    while d <= end:
        iso = d.isoformat()
        if d.weekday() != 6 and iso not in otpusk and iso not in closed and (past_month or d < real):
            out.append(iso)
        d += datetime.timedelta(days=1)
    return out


def _brief_missing_days(conn, name, today):
    """Shu oyda (bugungacha, yakshanba/otpusksiz) 'ertangi kun rejasi' BRIEF_DEADLINE'gacha
    yuborilmagan kunlar ro'yxati — bu kunlar Fiksa/Intizomga kirmaydi. Bugungi kun faqat
    muddat (20:00) o'tgan bo'lsagina hisobga kiradi."""
    if name not in ATTENDANCE_USERS or name in BRIEF_EXEMPT:
        return []
    ym = today.strftime("%Y-%m")
    otpusk = _otpusk_dates_set(conn, name, ym)
    now_time = uz_now().strftime("%H:%M")
    # Bitta so'rov bilan shu oy uchun barcha yuborilgan brieflarni olamiz (kun-boshiga
    # alohida so'rov yubormaslik uchun — kichik CPU limitli serverda muhim optimallashtirish).
    submitted = {}
    for r in conn.execute(
            "SELECT for_date, submitted_at FROM daily_briefs WHERE person=? AND for_date LIKE ?",
            (name, ym[:4] + "%")).fetchall():
        submitted[r["for_date"]] = r["submitted_at"]
    missed = []
    d = _effective_month_start(name, today)
    end = _effective_month_end(name, today)
    while d <= end:
        iso = d.isoformat()
        if d.weekday() != 6 and iso >= BRIEF_START_DATE and iso not in otpusk \
                and iso > BRIEF_GRACE_UNTIL.get(name, ""):
            if d < today or now_time >= BRIEF_DEADLINE:
                for_date = (d + datetime.timedelta(days=1)).isoformat()
                sub = submitted.get(for_date)
                ok = bool(sub and str(sub)[:10] == iso and str(sub)[11:16] <= BRIEF_DEADLINE)
                if not ok:
                    missed.append(iso)
        d += datetime.timedelta(days=1)
    return missed


TELEGRAM_USERNAME_BY_PERSON = {v: k for k, v in TELEGRAM_ATTEND.items()}


def _telegram_mention(person):
    """Guruhda odamni @username bilan belgilash uchun (bo'lmasa, ismi qalin qilib)."""
    uname = TELEGRAM_USERNAME_BY_PERSON.get(person)
    return f"@{uname}" if uname else f"<b>{person}</b>"


def _get_ceo_chat_id(conn=None):
    """CEOning shaxsiy Telegram chat_id'si (botga birinchi marta yozganda avtomatik saqlanadi)."""
    close = conn is None
    conn = conn or get_db()
    row = conn.execute("SELECT svalue FROM settings WHERE skey='ceo_chat_id'").fetchone()
    if close:
        conn.close()
    return row["svalue"] if row else None


def _set_ceo_chat_id(conn, chat_id):
    conn.execute("DELETE FROM settings WHERE skey='ceo_chat_id'")
    conn.execute("INSERT INTO settings (skey, svalue) VALUES ('ceo_chat_id', ?)", (str(chat_id),))


# Biriktirilgan montaj 3 kun ichida tugatilmasa — montajchiga jarima (2026-11-09).
# Sabab: montajchilar ulgurmasa/qilolmasa biriktirishni bekor qildirib qo'yishardi.
MONTAJ_LATE_DAYS = 3
MONTAJ_LATE_FINE = 10000
MONTAJ_LATE_START = "2026-11-09"   # shu sanadan keyin biriktirilgan videolar uchun (retroaktiv emas)


def _montaj_deadline(v):
    """Montaj muddati: biriktirilgandan 3 kun; qo'lda/rejadagi due_at undan keyin bo'lsa — o'sha."""
    a = _parse_dt(v.get("assigned_at"))
    if not a:
        return None
    dl = a + datetime.timedelta(days=MONTAJ_LATE_DAYS)
    due = _parse_dt(v.get("due_at"))
    return max(dl, due) if due else dl


def _montaj_late_candidates(conn, editor=None, vid=None):
    """Hozirgi holat bo'yicha 3 kunlik muddatni buzgan videolar: [(video_id, editor, ym)].
    Kech: muddatdan keyin birinchi marta montaj qilingan YOKI hali montaj qilinmagan."""
    sql = ("SELECT id, editor, status, assigned_at, due_at, montaj_first_at, montaj_at FROM videos "
           "WHERE assigned_at IS NOT NULL AND assigned_at>=? AND COALESCE(editor,'')<>'' "
           "AND status<>'bekor_qilindi'")
    params = [MONTAJ_LATE_START]
    if editor:
        sql += " AND editor=?"
        params.append(editor)
    if vid:
        sql += " AND id=?"
        params.append(vid)
    now = _parse_dt(now_local())
    out = []
    for r in conn.execute(sql, tuple(params)).fetchall():
        r = dict(r)
        dl = _montaj_deadline(r)
        if not dl:
            continue
        first = _parse_dt(r.get("montaj_first_at") or r.get("montaj_at"))
        late = (first > dl) if first else (r["status"] in ("biriktirildi", "qaytarildi") and now and now > dl)
        if late:
            out.append((r["id"], r["editor"], dl.strftime("%Y-%m")))
    return out


def _montaj_sweep(conn, vid=None):
    """Kechikkan videolar uchun jarimani bazaga YOZIB qo'yadi (bekor qilish/boshqaga o'tkazishdan
    oldin chaqiriladi — keyin dalil yo'qolmasligi uchun). Chaqiruvchi commit qiladi."""
    for v_id, ed, ym in _montaj_late_candidates(conn, vid=vid):
        if not conn.execute("SELECT 1 FROM montaj_late_fines WHERE video_id=? AND editor=?", (v_id, ed)).fetchone():
            conn.execute("INSERT INTO montaj_late_fines (video_id, editor, ym, amount) VALUES (?,?,?,?)",
                         (v_id, ed, ym, MONTAJ_LATE_FINE))


def _montaj_late_penalty(conn, name, ym):
    """Shu oy uchun montajchining 3 kunlik muddat jarimasi: (summa, soni).
    Bazaga yozilgan jarimalar + hali yozilmagan (jonli hisoblangan) kechikishlar."""
    stored = {r["video_id"]: r["amount"] for r in conn.execute(
        "SELECT video_id, amount FROM montaj_late_fines WHERE editor=? AND ym=?", (name, ym)).fetchall()}
    total = sum(stored.values())
    cnt = len(stored)
    for v_id, ed, c_ym in _montaj_late_candidates(conn, editor=name):
        if c_ym == ym and v_id not in stored:
            total += MONTAJ_LATE_FINE
            cnt += 1
    return total, cnt


def _reels_quota_penalty(conn, name, today):
    """Kunlik 2 ta reels normasi (REELS_QUOTA_START_DATE'dan, shu oy uchun).
    Har kun (yakshanba/otpusk/tashqarida-syomka kunlaridan tashqari) uchun
    o'sha kuni muddati (due_at) kelgan reels sonidan oshmagan holda, kamida
    REELS_QUOTA_PER_DAY tugatilishi (montaj_at) kerak. Agar o'sha kuni umuman
    reels biriktirilmagan/kam biriktirilgan bo'lsa — talab shu songa tushadi."""
    if name in REELS_QUOTA_EXEMPT:
        return 0, []
    ym = today.strftime("%Y-%m")
    month_first = datetime.date(today.year, today.month, 1)
    first = max(month_first, datetime.date.fromisoformat(REELS_QUOTA_START_DATE))
    if first > today:
        return 0, []
    otpusk = _otpusk_dates_set(conn, name, ym)
    offsite = _offsite_dates_set(conn, name, ym)
    forgiven = {r["qdate"] for r in conn.execute(
        "SELECT qdate FROM reels_quota_forgiven WHERE editor=? AND qdate LIKE ?", (name, ym + "%")).fetchall()}
    due_by_day, done_by_day = {}, {}
    for r in conn.execute(
            "SELECT due_at FROM videos WHERE editor=? AND vtype='reels' AND due_at IS NOT NULL AND due_at<>''",
            (name,)).fetchall():
        dstr = (r["due_at"] or "")[:10]
        due_by_day[dstr] = due_by_day.get(dstr, 0) + 1
    for r in conn.execute(
            "SELECT montaj_at FROM videos WHERE editor=? AND vtype='reels' AND montaj_at IS NOT NULL AND montaj_at<>''",
            (name,)).fetchall():
        dstr = (r["montaj_at"] or "")[:10]
        done_by_day[dstr] = done_by_day.get(dstr, 0) + 1
    shortfalls = []
    # MUHIM: bugungi (hali tugamagan) kun jarimaga kiritilmaydi — faqat
    # o'tgan, allaqachon yakunlangan kunlar uchun hisoblanadi. Aks holda
    # ertalabdan, kun hali tugamay turib, "norma bajarilmadi" deb jarima
    # yozilib qolar edi (CEO bilan 2026-10-01 kelishilgan tuzatish).
    # MUHIM 2 (2026-10-06): muddatidan OLDIN tugatilgan video ham normani yopadi.
    # Avval faqat o'sha kuni tugatilganlar sanalar edi — shuning uchun oldindan
    # (masalan 30-sentabrda) tugatilgan, muddati 1-2 oktabrdagi videolar uchun
    # ham jarima yozilar edi. Endi ortiqcha tugatilganlar keyingi kunlarga
    # "zaxira" bo'lib o'tadi (qarz esa ko'chmaydi). Bir video ikki marta sanalmaydi.
    all_days = [x for x in list(due_by_day) + list(done_by_day) if x]
    start = first
    if all_days:
        try:
            start = min(first, datetime.date.fromisoformat(min(all_days)))
        except ValueError:
            start = first
    surplus = 0
    d = start
    while d < today:
        iso = d.isoformat()
        avail = surplus + done_by_day.get(iso, 0)
        applicable = d.weekday() != 6 and iso not in otpusk and iso not in offsite and iso not in forgiven
        required = min(REELS_QUOTA_PER_DAY, due_by_day.get(iso, 0)) if applicable else 0
        if required:
            short = max(required - avail, 0)
            surplus = max(avail - required, 0)
            if short > 0 and d >= first:
                shortfalls.append((iso, short))
        else:
            surplus = avail
        d += datetime.timedelta(days=1)
    total_short = sum(s for _, s in shortfalls)
    return total_short * REELS_QUOTA_PENALTY_PER_VIDEO, shortfalls


def _planyorka_penalty(conn, name, ym):
    """Gulmiraga — shu oyda Dushanba/Juma planyorka soat 21:00gacha
    tasdiqlanmagani uchun jarimaga tortilgan har kun uchun −50 000."""
    if name != PLANYORKA_PERSON:
        return 0, 0
    n = conn.execute(
        "SELECT COUNT(*) AS n FROM planyorka_log WHERE penalized=1 AND pdate LIKE ?",
        (ym + "%",)).fetchone()["n"] or 0
    return n * PLANYORKA_PENALTY, n


def _attendance_penalty(conn, name, today):
    """Davomat (check-in) kechikish jarimasi — oyda LATENESS_FREE_LIMIT martagacha
    kechikish/kelmaslik jarimasiz, 4-martadan boshlab HAR bir kun uchun qo'shimcha
    LATENESS_PENALTY_PER_DAY (bu — o'sha kunning yo'qolgan Intizomidan TASHQARI).
    Kech kelgan VA umuman kelmagan (dumaloq video tashlamagan) kunlar BIR XIL
    limitga kiradi — otpusk kunlari bundan mustasno (_month_attendance_days
    o'zi otpuskni alohida ajratadi). Faqat PENALTY_START_DATE'dan boshlab
    (tizim joriy qilingan kundan) sanaladi.
    LATE_SCHEDULE_EXEMPT'dagilar uchun (Xonzoda, Shodiya — institut sababli
    standart ON_TIME_LIMIT'dan doim kech keladi, bu CEO tomonidan tasdiqlangan
    normal jadval) — "kech kelish" jarimaga kirmaydi (dumaloq video ular uchun
    faqat Fiksa/kelganini belgilaydi), lekin UMUMAN kelmagan kunlar baribir
    hisobdorlik uchun jarima limitiga kiradi."""
    if name not in ATTENDANCE_USERS:
        return 0, []
    d = _month_attendance_days(conn, name, today)
    if name in LATE_SCHEDULE_EXEMPT:
        late_ok = []
    else:
        late_ok = [x for x in d["late"] if x >= PENALTY_START_DATE]
    absent_ok = [x for x in d["absent"] if x >= ABSENCE_PENALTY_START_DATE]
    late_counted = sorted(set(late_ok) | set(absent_ok))
    # CEO alohida kechirgan aniq kunlar (attendance_forgiven) — faqat o'sha
    # kunlar uchun, soni ham puli ham hisobdan butunlay chiqadi. Bu — vaqt
    # bo'yicha "shu kungacha kechirilgan" degani: bundan keyingi yangi
    # kechikish/kelmaslik kunlari bunga kirmaydi, qaytadan hisoblanadi
    # (oy davomida abadiy kechirilgan bo'lib QOLMAYDI).
    ym = today.strftime("%Y-%m")
    forgiven = _forgiven_dates_set(conn, name, ym)
    late_counted = [x for x in late_counted if x not in forgiven]
    extra = max(len(late_counted) - LATENESS_FREE_LIMIT, 0)
    return extra * LATENESS_PENALTY_PER_DAY, late_counted


LATENESS_ALERT_COLOR = {1: "🟡", 2: "🟠", 3: "🔴"}  # 4+ → ⚫️ (jarima amalda)


def _lateness_alert(conn, name, today):
    """Kechikish soni (PENALTY_START_DATE'dan buyon, jarimaga sanaladigan)
    asosida rang + ogohlantirish matni. Hali kech kelmagan bo'lsa (None, None).
    LATE_SCHEDULE_EXEMPT'dagilar uchun umuman ko'rsatilmaydi — ularning "kech"
    kelishi normal jadval, real jarima hisob-kitobiga (_attendance_penalty)
    bu tegmaydi, faqat bu ogohlantirish matni chiqmaydi."""
    if name in LATE_SCHEDULE_EXEMPT:
        return None, None
    _, late_counted = _attendance_penalty(conn, name, today)
    n = len(late_counted)
    if n == 0:
        return None, None
    if n > LATENESS_FREE_LIMIT:
        penalty_fmt = "{:,}".format(LATENESS_PENALTY_PER_DAY).replace(",", " ")
        return "⚫️", f"Bu oy {n}-marta kech keldingiz — jarima allaqachon amalda (har kechikkan kun uchun −{penalty_fmt} so'm)."
    color = LATENESS_ALERT_COLOR.get(n, "🟡")
    remaining = LATENESS_FREE_LIMIT - n
    if remaining > 0:
        return color, f"Bu oy {n}-marta kech keldingiz. Yana {remaining} marta kechiksangiz, jarima pul yozila boshlaydi. Iltimos, vaqtida keling!"
    return color, f"Bu oy {n}-marta kech keldingiz. DIQQAT: bu oxirgi jarimasiz kechikishingiz — keyingi safar kechiksangiz, har kuni uchun jarima yoziladi!"


def _perfect_attendance_bonus(conn, name, today):
    """Butun OY (yakshanbadan tashqari) bironta ham kech/kelmagan kun bo'lmasa —
    mukammal davomat bonusi (otpusk kunlari halaqit bermaydi). FAQAT oy
    tugagach (yoki arxivlangan o'tgan oy uchun, unda `today` allaqachon oy
    oxiriga tengligini compute_salary o'zi ta'minlaydi) — oy davomida hali
    erta baholab, to'liq bonusni bermasin."""
    if name not in ATTENDANCE_USERS:
        return 0
    if OFFICE_END.get(name) and OFFICE_END[name][:7] <= today.strftime("%Y-%m"):
        return 0
    from calendar import monthrange
    last_day = monthrange(today.year, today.month)[1]
    if today.day < last_day:
        return 0
    d = _month_attendance_days(conn, name, today)
    if d["late"] or d["absent"]:
        return 0
    if not d["on_time"] and not d["otpusk"]:
        return 0
    return PERFECT_ATTENDANCE_BONUS


def _last_approved_otpusk_end(conn, person):
    """Shu xodimning oxirgi TASDIQLANGAN otpuskining oxirgi kuni (yoki None)."""
    row = conn.execute(
        "SELECT end_date FROM otpusk_requests WHERE person=? AND status='approved' "
        "ORDER BY end_date DESC LIMIT 1", (person,)).fetchone()
    if not row:
        return None
    try:
        return datetime.date.fromisoformat(row["end_date"])
    except (ValueError, TypeError):
        return None


def _otpusk_eligible(conn, person, today=None):
    """Xodim yangi otpusk so'rashi/CEO tasdiqlashi mumkinmi — oxirgi tasdiqlangan
    otpuskdan OTPUSK_COOLDOWN_MONTHS oy o'tganmi. Qaytaradi: (mumkinmi, keyingi sana)."""
    today = today or uz_today()
    last_end = _last_approved_otpusk_end(conn, person)
    if not last_end:
        return True, None
    next_ok = last_end + datetime.timedelta(days=OTPUSK_COOLDOWN_MONTHS * 30)
    return today >= next_ok, next_ok


STORIES_PREFIX = "Stories: "
# Stories puli shu oydan boshlab hisoblanadi (eski oylar qayta hisoblanib o'zgarmasin)
STORIES_SINCE = {"Shodiya": "2026-12"}


def _stories_assigned_projects(conn, name):
    """Shu kishiga 'stories' uchun biriktirilgan loyihalar (checklist_items'da
    'Stories: {loyiha}' shaklidagi faol punktlar orqali qayd etiladi)."""
    rows = conn.execute(
        "SELECT id, text FROM checklist_items WHERE person=? AND active=1 AND text LIKE ?",
        (name, STORIES_PREFIX + "%")).fetchall()
    return [{"item_id": r["id"], "project": r["text"][len(STORIES_PREFIX):].strip()} for r in rows]


def _stories_project_earn(conn, name, ym, rate):
    """Har biriktirilgan 'Stories' loyihasi uchun kunlik hisoblangan pul: oyiga
    STORIES_PROJECT_SOM so'm, WORKDAYS_PER_MONTH kunga bo'lingan holda, faqat
    haqiqatan 'story qo'yildi' deb belgilangan kunlar uchun (0dan boshlab,
    loyiha oyiga hech qachon to'liq summadan oshmaydi)."""
    if ym < STORIES_SINCE.get(name, ""):
        return []
    # O'chirilgan (boshqaga o'tkazilgan) punktda shu oyda ishlangan kunlar bo'lsa,
    # u pul saqlanadi; bir loyihaning qayta qo'shilgan punktlari birga sanaladi.
    rows = conn.execute(
        "SELECT id, text, active FROM checklist_items WHERE person=? AND text LIKE ? ORDER BY sort, id",
        (name, STORIES_PREFIX + "%")).fetchall()
    dates, active = {}, set()
    for r in rows:
        proj = r["text"][len(STORIES_PREFIX):].strip()
        if r["active"]:
            active.add(proj)
        done = conn.execute(
            "SELECT cdate FROM checklist_done WHERE item_id=? AND done=1 AND CAST(cdate AS TEXT) LIKE ?",
            (r["id"], ym + "%")).fetchall()
        dates.setdefault(proj, set()).update(str(d["cdate"])[:10] for d in done)
    items = []
    for proj, dd in dates.items():
        if proj not in active and not dd:
            continue
        days = min(len(dd), WORKDAYS_PER_MONTH)
        items.append({"project": proj, "days": days,
                      "amount": int(round(STORIES_PROJECT_SOM * days / WORKDAYS_PER_MONTH))})
    return items


def _file_archive_earn(conn, name, ym):
    """Video arxiv puli: shu oyda 'fayllar joylandi' deb belgilangan kunlar soni."""
    row = conn.execute(
        "SELECT COUNT(DISTINCT fdate) AS n FROM file_archive_log WHERE person=? AND CAST(fdate AS TEXT) LIKE ?",
        (name, ym + "%")).fetchone()
    return (row["n"] or 0) if row else 0


def api_file_archive_today(user):
    """Bugun video arxiv belgisi qo'yilganmi (shu foydalanuvchi uchun)."""
    if user["name"] not in FILE_ARCHIVE_USERS:
        return {"error": "Sizga tegishli emas"}, 403
    conn = get_db()
    today = uz_today().isoformat()
    row = conn.execute("SELECT id FROM file_archive_log WHERE person=? AND fdate=?", (user["name"], today)).fetchone()
    conn.close()
    return {"marked": bool(row), "date": today}


def api_file_archive_mark(user):
    """Bugun uchun video arxiv belgisini qo'yadi (bir kunga bir marta)."""
    if user["name"] not in FILE_ARCHIVE_USERS:
        return {"error": "Sizga tegishli emas"}, 403
    conn = get_db()
    today = uz_today().isoformat()
    ex = conn.execute("SELECT id FROM file_archive_log WHERE person=? AND fdate=?", (user["name"], today)).fetchone()
    if not ex:
        conn.execute("INSERT INTO file_archive_log (person, fdate, created_at) VALUES (?,?,?)",
                     (user["name"], today, now_local()))
        log_audit(conn, user["name"], "video arxiv belgiladi", today)
        conn.commit()
    conn.close()
    return {"ok": True, "marked": True, "date": today}


def compute_salary(conn, name, rate, ym=None):
    """Xodim maoshini hisoblaydi. ym berilmasa — joriy oy (odatdagi holat, hamma
    joyda shu tarzda chaqiriladi). Arxiv uchun o'tgan oyni qayta tiklashda
    ym='2026-07' beriladi — shunda kun-asosli komponentlar (Intizom, Stories,
    kun yopish jarimasi) ham o'sha oyning oxirgi kuni holatida hisoblanadi
    (real vaqtda oy oxirida qanday ko'rinган bo'lsa, xuddi shunday)."""
    cfg = SALARY.get(name)
    if not cfg:
        return None
    if SALARY_START.get(name) and (ym or uz_today().strftime("%Y-%m")) < SALARY_START[name]:
        return None   # maosh tizimiga o'tishdan oldingi oylar — dona-hisobda
    _ld = LEFT_DATE.get(name)
    if _ld and _ld[:7] < (ym or uz_today().strftime("%Y-%m")):
        return None   # ishdan ketgan oydan KEYINGI oylar — maosh ro'yxatida yo'q
    comps = []
    real_today = uz_today()
    if ym:
        from calendar import monthrange
        yy, mm = (int(x) for x in ym.split("-"))
        if (yy, mm) < (real_today.year, real_today.month):
            # HAQIQATDA o'tgan oy — oxirgi kuni holatida hisoblanadi (arxiv uchun).
            today = datetime.date(yy, mm, monthrange(yy, mm)[1])
        else:
            # Joriy (hali tugamagan) oy — haqiqiy bugungi sana ishlatiladi,
            # aks holda hali kelmagan kunlar ham "brif yozilmagan/kelmagan"
            # deb sanalib, sun'iy ravishda katta jarima chiqadi.
            today = real_today
    else:
        today = real_today
        ym = today.strftime("%Y-%m")
    cl = cfg.get("close_link") or []          # kun yopishga bog'langan komponent(lar)
    close_links = [cl] if isinstance(cl, str) else list(cl)
    is_close = name in DAILY_CLOSE_USERS
    brief_missed = _brief_missing_days(conn, name, today) if name in ATTENDANCE_USERS else []
    remote = bool(OFFICE_END.get(name)) and OFFICE_END[name][:7] < ym
    for label, som in (cfg.get("som") or {}).items():
        if remote and label in ("Fiksa", "Intizom"):
            continue
        amt = int(_fiksa_for(name, ym, som) if label == "Fiksa" else som)
        lbl = label
        kind = "fixed"
        if label == "Fiksa" and name in ATTENDANCE_USERS:
            wd = _workdays_in_month(today.year, today.month)
            # FAQAT brifi yozilgan KELGAN kunlar sanaladi (kelgan kunlar ∩ brifli kunlar).
            # Avval "kelgan kunlar − brifsiz kunlar SONI" edi: kelmagan kunlar ham brifsiz
            # bo'lgani uchun ular ikkinchi marta ayrilib, kelgan kunlar ham yo'qolardi.
            _dd = _month_attendance_days(conn, name, today)
            _miss = set(brief_missed)
            _unclosed = set(_unclosed_days(conn, name, today)) - _miss
            _att = [x for x in _dd["on_time"] + _dd["late"]]
            _counted = {x for x in _att if x not in _miss and x not in _unclosed}
            _restored = {x for x in FIKSA_RESTORE.get(name, ())
                         if x.startswith(today.strftime("%Y-%m")) and x <= today.isoformat() and x not in _counted
                         and datetime.date.fromisoformat(x).weekday() != 6}
            came = len(_counted) + len(_restored)
            lost_brief = len([x for x in _att if x in _miss and x not in _restored])
            lost_close = len([x for x in _att if x in _unclosed and x not in _restored])
            daily = amt / wd if wd else 0
            full_fmt = "{:,}".format(amt).replace(",", " ")
            amt = min(int(round(daily * came)), amt)  # oylikdan hech qachon oshmasin
            lbl = f"Fiksa (oylik {full_fmt}) · {came}/{wd} kun kelgan"
            if lost_brief:
                lbl += f" (brif yozilmagan {lost_brief} kun hisobga kirmadi)"
            if lost_close:
                lbl += f" (kun yopilmagan {lost_close} kun hisobga kirmadi)"
            if _restored:
                lbl += f" (shundan {len(_restored)} kun CEO qarori bilan yozildi)"
            kind = "auto"
        elif label == "Intizom" and name in ATTENDANCE_USERS:
            _dd = _month_attendance_days(conn, name, today)
            _miss = set(brief_missed)
            ot = len([x for x in _dd["on_time"] if x not in _miss])
            lost_brief_ot = len([x for x in _dd["on_time"] if x in _miss])
            amt = min(ot * INTIZOM_PER_DAY, INTIZOM_FULL)
            lbl = f"Intizom · {ot} kun o'z vaqtida"
            if lost_brief_ot:
                lbl += f" (brif yozilmagan {lost_brief_ot} kun hisobga kirmadi)"
            kind = "auto"
        elif label in close_links and is_close:
            amt, closed, wd = _kpi_after_discipline(conn, name, amt, today)
            kind = "auto"
            lbl = f"{label} · {closed}/{wd} kun yopilgan"
        comps.append({"label": lbl, "amount": amt, "kind": kind})
    # Yakshanba bonusi — oddiy dam olish kuni, lekin kelib dumaloq video
    # tashlagan bo'lsa, shu kunlik Fiksa stavkasining 1,5 barobari to'lanadi.
    if name in ATTENDANCE_USERS:
        fiksa_full = int(_fiksa_for(name, ym, (cfg.get("som") or {}).get("Fiksa", 0)))
        if fiksa_full:
            wd = _workdays_in_month(today.year, today.month)
            daily_rate = fiksa_full / wd if wd else 0
            sundays = _sunday_worked_days(conn, name, today)
            if sundays:
                sunday_bonus = int(round(daily_rate * 1.5 * len(sundays)))
                comps.append({"label": f"Yakshanba bonusi ({len(sundays)} kun, kunlik stavka ×1,5)",
                              "amount": sunday_bonus, "kind": "auto"})
    for label, usd in (cfg.get("usd") or {}).items():
        amt = int(usd) * rate
        lbl = f"{label} (${usd})"
        kind = "fixed"
        if label == "SMM":
            # SMM = to'liq × (bajarilgan SMM loyihalar ÷ jami); + kun yopishga bog'liq bo'lsa kunlik ulush
            done = _smm_done_count(conn, name, ym)
            total = len(SMM_PROJECTS) or 1
            amt = int(round(amt * done / total))
            kind = "auto"
            parts = [f"{done}/{total} loyiha"]
            if "SMM" in close_links and is_close:
                amt, closed, wd = _kpi_after_discipline(conn, name, amt, today)
                parts.append(f"{closed}/{wd} kun yopilgan")
            lbl = f"SMM (${usd}) · " + " · ".join(parts)
        elif label in close_links and is_close:
            amt, closed, wd = _kpi_after_discipline(conn, name, amt, today)
            kind = "auto"
            lbl = f"{label} (${usd}) · {closed}/{wd} kun yopilgan"
        comps.append({"label": lbl, "amount": amt, "kind": kind})
    if cfg.get("stories_projects_usd") and ym >= STORIES_SINCE.get(name, ""):
        # Har biriktirilgan loyiha uchun alohida — kun yopish intizomiga EMAS,
        # faqat haqiqatan o'sha loyihaning "Stories: X" punkti belgilangan
        # kunlarga bog'liq (0dan boshlab, oyiga loyiha boshiga maksimal $100).
        items = _stories_project_earn(conn, name, ym, rate)
        if items:
            for it in items:
                comps.append({
                    "label": f"Stories: {it['project']} ({STORIES_PROJECT_SOM:,} so'm/oy) · {it['days']}/{WORKDAYS_PER_MONTH} kun qo'yilgan".replace(",", " "),
                    "amount": it["amount"], "kind": "auto"})
    if cfg.get("file_archive_daily"):
        # Video arxiv mas'uliyati — faqat haqiqatan "fayllar joylandi" deb
        # belgilangan kunlarga bog'liq (0 dan boshlab, real ishga qarab).
        days = _file_archive_earn(conn, name, ym)
        rate_som = cfg["file_archive_daily"]
        rate_fmt = "{:,}".format(rate_som).replace(",", " ")
        comps.append({"label": f"Video arxiv ({rate_fmt} so'm/kun · {days} kun bajarilgan)",
                      "amount": days * rate_som, "kind": "auto"})
    if cfg.get("lead"):
        lp, det = _leadership_pay(conn, name, rate, ym)
        lbl = f"Rahbarlik ({len(det)} loyiha · reja bajarilishiga qarab)"
        comps.append({"label": lbl, "amount": lp, "kind": "lead", "detail": det})
    if cfg.get("creative_strategist"):
        cp, cdet, c_closed, c_wd = _creative_pay_final(conn, name, rate, ym, today)
        lbl = f"Kreativ strateg ({len(cdet)} loyiha · qabul qilingan g'oyalarga qarab)"
        if c_closed is not None:
            lbl += f" · {c_closed}/{c_wd} kun yopilgan"
        comps.append({"label": lbl, "amount": cp, "kind": "creative", "detail": cdet})
    if cfg.get("operator"):
        comps.append({"label": "Operator syomka puli (shu oy)", "amount": _op_earn(conn, name, ym), "kind": "auto"})
    if cfg.get("scenarist"):
        comps.append({"label": "Ssenariy puli (shu oy)", "amount": _scenarist_earn(conn, name, ym), "kind": "auto"})
    if cfg.get("montaj"):
        comps.append({"label": "Montaj puli (shu oy)", "amount": _montaj_earn(conn, name, ym), "kind": "auto"})
        rq_pen, rq_short = _reels_quota_penalty(conn, name, today)
        if rq_pen > 0:
            comps.append({"label": f"Kunlik 2 reels normasi bajarilmadi ({sum(s for _, s in rq_short)} ta video, {len(rq_short)} kun)",
                          "amount": -rq_pen, "kind": "penalty"})
        ml_pen, ml_cnt = _montaj_late_penalty(conn, name, ym)
        if ml_pen > 0:
            comps.append({"label": f"Montaj {MONTAJ_LATE_DAYS} kunda tugatilmadi ({ml_cnt} ta video)",
                          "amount": -ml_pen, "kind": "penalty"})
        if ym >= MONTHLY_VOLUME_BONUS_START_DATE[:7]:
            vb_count = _volume_month_count(conn, name, ym)
            vb_target = _volume_target(conn, name, ym)
            if vb_count >= vb_target:
                comps.append({"label": f"Oylik hajm bonusi ({vb_count}/{vb_target}+ video)",
                              "amount": MONTHLY_VOLUME_BONUS_AMOUNT, "kind": "bonus"})
    if cfg.get("studio_bonus"):
        comps.append({"label": "Studio mijoz bonusi", "amount": _studio_client_bonus(conn), "kind": "auto"})
    # Kechikish jarimasi (rahbar loyihalari + Said QC) — CEO kechirishi mumkin
    pen, pdet = _lateness_penalty(conn, name, today)
    if pen > 0:
        waived = conn.execute("SELECT 1 FROM penalty_waiver WHERE person=? AND ym=?", (name, ym)).fetchone()
        if waived:
            comps.append({"label": "Kechikish jarimasi — CEO kechirdi", "amount": 0,
                          "kind": "penalty", "detail": pdet, "waived": True})
        else:
            comps.append({"label": f"Kechikish jarimasi ({len(pdet['items'])} ta ish)", "amount": -pen,
                          "kind": "penalty", "detail": pdet})
    # Davomat (check-in) kechikish jarimasi — oyda 3 martadan keyin har kuni −20 000
    att_pen, att_late = _attendance_penalty(conn, name, today)
    if att_pen > 0:
        comps.append({"label": f"Davomat jarimasi ({len(att_late)} marta kech/kelmagan, {LATENESS_FREE_LIMIT} tagacha jarimasiz)",
                      "amount": -att_pen, "kind": "penalty"})
    # Mukammal davomat bonusi — butun oy 100% vaqtida kelsa
    perfect_bonus = _perfect_attendance_bonus(conn, name, today)
    if perfect_bonus:
        comps.append({"label": "Mukammal davomat bonusi (bu oy 100% vaqtida)",
                      "amount": perfect_bonus, "kind": "auto"})
    # Kassa vaqtida yopilmagani uchun jarima (faqat Gulmira)
    if cfg.get("kassa_penalty"):
        kassa_pen, kassa_missed = _kassa_penalty(conn, name, today)
        if kassa_pen > 0:
            comps.append({"label": f"Kassa vaqtida yopilmadi ({len(kassa_missed)} kun, {KASSA_CLOSE_DEADLINE}gacha)",
                          "amount": -kassa_pen, "kind": "penalty"})
    # Backstage vaqtida tayyorlanmagani uchun jarima (faqat Gulmira)
    if cfg.get("backstage_penalty"):
        bs_pen, bs_n = _backstage_penalty(conn, name, ym)
        if bs_pen > 0:
            comps.append({"label": f"Backstage tayyorlanmadi ({bs_n} ta syomka, {BACKSTAGE_DEADLINE}gacha)",
                          "amount": -bs_pen, "kind": "penalty"})
    # Servis (choy/qahva/suv/shirinlik) vaqtida berilmagani uchun jarima (faqat Gulmira)
    if cfg.get("backstage_penalty"):
        sv_pen, sv_n = _service_penalty(conn, name, ym)
        if sv_pen > 0:
            comps.append({"label": f"Servis berilmadi ({sv_n} ta bron, {SERVICE_DEADLINE}gacha)",
                          "amount": -sv_pen, "kind": "penalty"})
    # Dushanba/Juma planyorka tasdiqlanmagani uchun jarima (faqat Gulmira)
    if cfg.get("planyorka_penalty"):
        pl_pen, pl_n = _planyorka_penalty(conn, name, ym)
        if pl_pen > 0:
            comps.append({"label": f"Planyorka tasdiqlanmadi ({pl_n} kun, {PLANYORKA_DEADLINE}gacha)",
                          "amount": -pl_pen, "kind": "penalty"})
    # CEO qo'lda kiritgan jarimalar — har biri alohida qator, sababi bilan
    for mp in _manual_penalties(conn, name, ym):
        comps.append({"label": f"Jarima (CEO, {mp['pdate'][5:]}): {mp['reason']}",
                      "amount": -int(mp["amount"] or 0), "kind": "penalty", "manual": True, "pid": mp["id"]})
    total = sum(c["amount"] for c in comps)
    paid = _paid_to(conn, name, ym)
    return {"name": name, "title": cfg.get("title", ""), "components": comps,
            "total": total, "paid": paid, "remaining": total - paid}


def _paid_to(conn, name, ym):
    """Shu oyda xodimga to'langan pul (payments jadvali, pdate shu oy)."""
    return conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS s FROM payments WHERE editor=? AND pdate LIKE ?",
        (name, ym + "%")).fetchone()["s"] or 0


# ------------------------------------------------------------
#  MIJOZ OYLIK HISOBOTI — kelishuv (har oy nima qilinadi) vs qilingan ish
# ------------------------------------------------------------
REPORT_KINDS = [
    ("reels", "Reels video"), ("podcast", "Podcast"), ("youtube", "YouTube video"), ("vsl", "VSL video"),
    ("karusel", "Karusel post"), ("story", "Stories"), ("ssenariy", "Ssenariy"), ("strategiya", "Strategiya"),
    ("kontent_plan", "Kontent plan"), ("syomka", "Syomka"), ("dizayn", "Rasm / dizayn"), ("boshqa", "Boshqa"),
]
# Avtomatik sanash manbalari (qolgani qo'lda "+1" bilan kiritiladi)
REPORT_SOURCES = {
    "": "Qo'lda kiritiladi",
    "video:reels": "Avto: qabul qilingan Reels videolar",
    "video:podcast": "Avto: qabul qilingan Podcast videolar",
    "video:youtube": "Avto: qabul qilingan YouTube videolar",
    "video:all": "Avto: barcha qabul qilingan videolar",
    "script": "Avto: tasdiqlangan ssenariylar",
    "shoot": "Avto: syomkalar",
}
REPORT_ROLES = ("ceo", "coordinator", "lead")


def _report_can_access(conn, user, client):
    """CEO va koordinator — hamma loyiha; loyiha rahbari (lead) — faqat o'zi mas'ul bo'lgan loyiha."""
    if user["role"] in ("ceo", "coordinator"):
        return True
    if user["role"] == "lead":
        return bool(conn.execute("SELECT 1 FROM projects WHERE name=? AND responsible=?", (client, user["name"])).fetchone())
    return False


def _ym_add(ym, n):
    y, m = (int(x) for x in ym.split("-"))
    t = y * 12 + (m - 1) + n
    return "%04d-%02d" % (t // 12, t % 12 + 1)


def _report_client_projects(conn, client):
    """Hisobot kaliti — «Loyihalar» bo'limidagi loyiha nomi (aynan shunday yoziladi)."""
    return [client] if client else []


def _report_auto_count(conn, client, projects, source, ym):
    like = ym + "%"
    if not projects or not source:
        return 0
    pj = "project IN (%s)" % ",".join(["?"] * len(projects))
    params = list(projects)
    if source.startswith("video:"):
        vt = source.split(":", 1)[1]
        sql = ("SELECT COUNT(*) AS n FROM videos WHERE (" + pj + ") AND status IN ('qabul_qilindi','joylandi') "
               "AND approved_at LIKE ?")
        params.append(like)
        if vt != "all":
            sql += " AND COALESCE(vtype,'reels')=?"
            params.append(vt)
        return conn.execute(sql, params).fetchone()["n"] or 0
    if source == "script":
        sql = ("SELECT COUNT(*) AS n FROM scripts WHERE (" + pj + ") AND status='tasdiqlandi' AND approved_at LIKE ?")
        return conn.execute(sql, params + [like]).fetchone()["n"] or 0
    if source == "shoot":
        sql = ("SELECT COUNT(*) AS n FROM shoots WHERE project IN (%s) AND (status IS NULL OR status<>'bekor_qilindi') "
               "AND sdate LIKE ?" % ",".join(["?"] * len(projects)))
        return conn.execute(sql, projects + [like]).fetchone()["n"] or 0
    return 0


def _report_manual_count(conn, item_id, ym, source=""):
    """Rahbar oy uchun kiritgan jami son (report_done) bor bo'lsa — shu, bo'lmasa eski «+1» yozuvlar yig'indisi."""
    row = conn.execute("SELECT qty FROM report_done WHERE item_id=? AND ym=? ORDER BY id DESC", (item_id, ym)).fetchone()
    if row:
        return int(row["qty"] or 0)
    return conn.execute("SELECT COALESCE(SUM(qty),0) AS n FROM report_log WHERE item_id=? AND ym=? AND COALESCE(deleted,0)=0",
                        (item_id, ym)).fetchone()["n"] or 0


def _report_client_month(conn, client, ym):
    """Mijozning shu oydagi hisoboti. Bajarilmagan ish keyingi oyga ko'chadi (carry):
    target(oy) = reja + oldingi oylardan ko'chgan; carry_out = max(0, target - bajarilgan)."""
    projects = _report_client_projects(conn, client)
    items_rows = [dict(r) for r in conn.execute(
        "SELECT * FROM report_items WHERE client=? AND COALESCE(active,1)=1 ORDER BY sort, id", (client,)).fetchall()]
    for it in items_rows:
        if (it.get("source") or "").startswith("project:"):
            it["source"] = ""   # «Loyihalar»ga bog'lash olib tashlandi — qo'lda kiritiladigan qator
    items = []
    unplanned = []   # kelishuvda yo'q (reja 0) va shu oy hech narsa qilinmagan — hisobotda ko'rinmaydi, faqat qo'shish uchun
    for it in items_rows:
        start = it.get("start_ym") or ym
        if start > ym:
            continue
        first = max(start, _ym_add(ym, -11))
        carry = 0
        m = first
        while m < ym:
            done_m = _report_auto_count(conn, client, projects, it["source"] or "", m) + _report_manual_count(conn, it["id"], m, it["source"])
            carry = max(0, int(it["qty"] or 0) + carry - done_m)
            m = _ym_add(m, 1)
        plan = int(it["qty"] or 0)
        auto = _report_auto_count(conn, client, projects, it["source"] or "", ym)
        manual = _report_manual_count(conn, it["id"], ym, it["source"])
        done = auto + manual
        target = plan + carry
        if target == 0 and done == 0:
            unplanned.append({"id": it["id"], "kind": it["kind"], "label": it["label"], "source": it["source"] or ""})
            continue
        items.append({
            "id": it["id"], "kind": it["kind"], "label": it["label"], "source": it["source"] or "",
            "plan": plan, "carry": carry, "target": target, "done": done, "auto": auto, "manual": manual,
            "unplanned": plan == 0 and carry == 0,
            "extra": max(0, done - target), "short": max(0, target - done),
            "pct": round(done / target * 100) if target else (100 if done else 0),
        })
    t_target = sum(i["target"] for i in items)
    t_in_plan = sum(min(i["done"], i["target"]) for i in items)
    return {
        "client": client, "ym": ym, "items": items, "unplanned": unplanned,
        "totalTarget": t_target, "totalDone": sum(i["done"] for i in items),
        "totalExtra": sum(i["extra"] for i in items), "totalShort": sum(i["short"] for i in items),
        "totalCarry": sum(i["carry"] for i in items),
        "planPct": round(t_in_plan / t_target * 100) if t_target else 0,
    }


# Oylik obunachilar hisoboti: rahbar oy oxiridagi obunachilar sonini kiritadi; keyingi oyning boshi — shu son.
FOLLOWER_PLATFORMS = [("instagram", "Instagram"), ("telegram", "Telegram"), ("youtube", "YouTube"), ("tiktok", "TikTok")]


def _follower_month(rows, ym):
    """rows: {ym: (start, end)}. Qaytaradi (boshi, oxiri, o'sish, boshi_qulflangan)."""
    prev = rows.get(_ym_add(ym, -1))
    cur = rows.get(ym)
    locked = bool(prev and prev[1] is not None)
    start = prev[1] if locked else (cur[0] if cur else None)
    end = cur[1] if cur else None
    growth = (end - start) if (start is not None and end is not None) else None
    return start, end, growth, locked


def _report_followers(conn, project, ym):
    data = {}
    for r in conn.execute("SELECT platform, ym, start_count, end_count FROM report_followers WHERE project=? ORDER BY id",
                          (project,)).fetchall():
        data.setdefault(r["platform"], {})[r["ym"]] = (r["start_count"], r["end_count"])
    out = []
    for key, label in FOLLOWER_PLATFORMS:
        rows = data.get(key, {})
        start, end, growth, locked = _follower_month(rows, ym)
        history = []
        for back in range(5, -1, -1):
            m = _ym_add(ym, -back)
            g = _follower_month(rows, m)[2]
            if g is not None:
                history.append({"ym": m, "growth": g})
        out.append({"platform": key, "label": label, "start": start, "end": end, "growth": growth,
                    "startLocked": locked, "history": history})
    return out


def _follower_total_growth(followers):
    vals = [f["growth"] for f in followers if f["growth"] is not None]
    return sum(vals) if vals else None


def api_report_followers_save(user, b):
    if user["role"] not in REPORT_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    client = (b.get("client") or "").strip()
    ym = (b.get("ym") or "").strip() or uz_today().strftime("%Y-%m")

    def num(v):
        if v is None or str(v).strip() == "":
            return None
        n = int(str(v).replace(" ", ""))
        if n < 0 or n > 1_000_000_000:
            raise ValueError
        return n

    conn = get_db()
    if not _report_can_access(conn, user, client):
        conn.close()
        return {"error": "Bu mijoz sizning loyihangiz emas"}, 403
    parsed = []
    for v in (b.get("values") or []):
        if v.get("platform") not in dict(FOLLOWER_PLATFORMS):
            continue
        try:
            parsed.append((v["platform"], num(v.get("start")), num(v.get("end"))))
        except (ValueError, TypeError):
            conn.close()
            return {"error": "Obunachilar sonini to'g'ri kiriting (faqat butun son)"}, 400
    for platform, start, end in parsed:
        conn.execute("DELETE FROM report_followers WHERE project=? AND platform=? AND ym=?", (client, platform, ym))
        if start is None and end is None:
            continue
        conn.execute("INSERT INTO report_followers (project, platform, ym, start_count, end_count, updated_by, updated_at) "
                     "VALUES (?,?,?,?,?,?,?)", (client, platform, ym, start, end, user["name"], now_local()))
    log_audit(conn, user["name"], "obunachilar sonini kiritdi", f"{client} {ym}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_report_overview(user, ym=None):
    if user["role"] not in REPORT_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    ym = (ym or "").strip() or uz_today().strftime("%Y-%m")
    conn = get_db()
    proj_rows = [dict(r) for r in conn.execute("SELECT name, client FROM projects ORDER BY name").fetchall()]
    client_of = {r["name"]: (r["client"] or "") for r in proj_rows}
    clients = sorted(client_of.keys())
    with_items = {r["client"] for r in conn.execute(
        "SELECT DISTINCT client FROM report_items WHERE COALESCE(active,1)=1").fetchall()}
    clients = [c for c in clients if _report_can_access(conn, user, c)]
    today = uz_today()
    cur = today.strftime("%Y-%m") == ym
    from calendar import monthrange
    frac = (today.day / monthrange(today.year, today.month)[1]) if cur else 1.0
    out = []
    for c in sorted(clients):
        if c in with_items:
            rep = _report_client_month(conn, c, ym)
            behind = [i["label"] for i in rep["items"]
                      if cur and i["target"] and i["done"] < i["target"] * frac * 0.7]
            out.append({"client": c, "clientName": client_of.get(c, ""), "hasAgreement": True, "planPct": rep["planPct"], "totalTarget": rep["totalTarget"],
                        "totalDone": rep["totalDone"], "totalExtra": rep["totalExtra"], "totalShort": rep["totalShort"],
                        "totalCarry": rep["totalCarry"], "behind": behind,
                        "items": [{"id": i["id"], "label": i["label"], "target": i["target"], "done": i["done"],
                                   "extra": i["extra"], "unplanned": i["unplanned"]}
                                  for i in rep["items"]],
                        "hidden": rep["unplanned"]})
        else:
            out.append({"client": c, "clientName": client_of.get(c, ""), "hasAgreement": False})
        out[-1]["followersGrowth"] = _follower_total_growth(_report_followers(conn, c, ym))
    conn.close()
    return {"ym": ym, "clients": out, "kinds": REPORT_KINDS, "sources": REPORT_SOURCES}


def api_report_month(user, client, ym=None):
    if user["role"] not in REPORT_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    client = (client or "").strip()
    ym = (ym or "").strip() or uz_today().strftime("%Y-%m")
    conn = get_db()
    if not _report_can_access(conn, user, client):
        conn.close()
        return {"error": "Bu mijoz sizning loyihangiz emas"}, 403
    rep = _report_client_month(conn, client, ym)
    for it in rep["items"] + rep["unplanned"]:
        it["manual"] = it.get("manual", _report_manual_count(conn, it["id"], ym))
    rep["followers"] = _report_followers(conn, client, ym)
    conn.close()
    rep["kinds"] = REPORT_KINDS
    rep["sources"] = REPORT_SOURCES
    return rep


def api_report_done_save(user, b):
    """Loyiha rahbari shu oy mijozga nima qancha qilinganini kiritadi (har ish turi uchun jami son)."""
    if user["role"] not in REPORT_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    client = (b.get("client") or "").strip()
    ym = (b.get("ym") or "").strip() or uz_today().strftime("%Y-%m")
    values = b.get("values") or []
    conn = get_db()
    if not _report_can_access(conn, user, client):
        conn.close()
        return {"error": "Bu mijoz sizning loyihangiz emas"}, 403
    valid = {r["id"] for r in conn.execute("SELECT id FROM report_items WHERE client=?", (client,)).fetchall()}
    changed = []
    for v in values:
        try:
            iid = int(v.get("item_id"))
            qty = int(v.get("qty") or 0)
        except (ValueError, TypeError):
            continue
        if iid not in valid or qty < 0 or qty > 100000:
            continue
        old = _report_manual_count(conn, iid, ym)
        conn.execute("DELETE FROM report_done WHERE item_id=? AND ym=?", (iid, ym))
        conn.execute("INSERT INTO report_done (item_id, ym, qty, updated_by, updated_at) VALUES (?,?,?,?,?)",
                     (iid, ym, qty, user["name"], now_local()))
        if old != qty:
            changed.append((iid, old, qty))
    log_audit(conn, user["name"], "mijoz hisobotini to'ldirdi", f"{client} {ym}: {len(changed)} ta qator o'zgardi")
    conn.commit()
    conn.close()
    return {"ok": True, "changed": len(changed)}


def api_report_agreement_save(user, b):
    """CEO: mijoz kelishuvini (oylik ishlar ro'yxati) saqlaydi. Mavjud qatorlar id bo'yicha yangilanadi,
    ro'yxatda yo'q qatorlar o'chirilmaydi, faqat nofaol bo'ladi (tarix saqlanadi)."""
    if user["role"] != "ceo":
        return {"error": "Faqat CEO"}, 403
    client = (b.get("client") or "").strip()
    items = b.get("items") or []
    if not client:
        return {"error": "Loyihani tanlang"}, 400
    clean = []
    for i, it in enumerate(items):
        label = (it.get("label") or "").strip()
        try:
            qty = int(it.get("qty") or 0)
        except (ValueError, TypeError):
            qty = 0
        if not label:
            continue
        if qty < 0 or qty > 100000:
            return {"error": f"«{label}» uchun oylik sonni to'g'ri kiriting (0 = kelishuvda yo'q)"}, 400
        kind = it.get("kind") if it.get("kind") in dict(REPORT_KINDS) else "boshqa"
        source = it.get("source") if it.get("source") in REPORT_SOURCES else ""
        clean.append({"id": it.get("id"), "label": label, "qty": qty, "kind": kind, "source": source, "sort": i})
    conn = get_db()
    if not conn.execute("SELECT 1 FROM projects WHERE name=?", (client,)).fetchone():
        conn.close()
        return {"error": "Bunday loyiha «Loyihalar» bo'limida yo'q — nomni aynan shunday tanlang"}, 400
    ym = uz_today().strftime("%Y-%m")
    keep = set()
    for it in clean:
        row = conn.execute("SELECT id FROM report_items WHERE id=? AND client=?", (it["id"], client)).fetchone() if it["id"] else None
        if row:
            conn.execute("UPDATE report_items SET label=?, qty=?, kind=?, source=?, sort=?, active=1 WHERE id=?",
                         (it["label"], it["qty"], it["kind"], it["source"], it["sort"], row["id"]))
            keep.add(row["id"])
        else:
            conn.execute("INSERT INTO report_items (client, kind, label, qty, source, sort, active, start_ym) VALUES (?,?,?,?,?,?,1,?)",
                         (client, it["kind"], it["label"], it["qty"], it["source"], it["sort"], ym))
            nid = conn.execute("SELECT MAX(id) AS m FROM report_items WHERE client=?", (client,)).fetchone()["m"]
            keep.add(nid)
    for r in conn.execute("SELECT id FROM report_items WHERE client=? AND COALESCE(active,1)=1", (client,)).fetchall():
        if r["id"] not in keep:
            conn.execute("UPDATE report_items SET active=0 WHERE id=?", (r["id"],))
    log_audit(conn, user["name"], "mijoz kelishuvini saqladi", f"{client}: {len(clean)} ta ish turi")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_report_agreement_get(user, client):
    if user["role"] not in REPORT_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    if not _report_can_access(conn, user, (client or "").strip()):
        conn.close()
        return {"error": "Bu mijoz sizning loyihangiz emas"}, 403
    items = [dict(r) for r in conn.execute(
        "SELECT id, kind, label, qty, source FROM report_items WHERE client=? AND COALESCE(active,1)=1 ORDER BY sort, id",
        ((client or "").strip(),)).fetchall()]
    conn.close()
    return {"client": client, "items": items}


def api_report_send_image(user, b):
    """Hisobot rasmini (brauzerda chizilgan) jamoa Telegram guruhiga yuboradi.
    CEO va koordinator — hamma loyiha; loyiha rahbari — faqat o'z loyihasi."""
    if user["role"] not in REPORT_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    client = (b.get("client") or "").strip()
    conn = get_db()
    allowed = _report_can_access(conn, user, client)
    conn.close()
    if not allowed:
        return {"error": "Bu mijoz sizning loyihangiz emas"}, 403
    ym = (b.get("ym") or "").strip()
    data = b.get("image") or ""
    if "," in data:
        head, data = data.split(",", 1)
    else:
        head = ""
    try:
        img = base64.b64decode(data)
    except Exception:
        return {"error": "Rasm noto'g'ri"}, 400
    if len(img) < 1000 or len(img) > 9_000_000:
        return {"error": "Rasm hajmi noto'g'ri"}, 400
    mime = "image/png" if "png" in head else "image/jpeg"
    caption = f"📊 <b>{html.escape(client)}</b> — {html.escape(ym)} oylik hisobot\n👤 Yubordi: {html.escape(user['name'])}"
    ok = send_telegram_photo(img, caption, filename="hisobot." + ("png" if mime.endswith("png") else "jpg"), mime=mime)
    if not ok:
        return {"error": "Telegramga yuborib bo'lmadi (token/guruh sozlamasini tekshiring)"}, 502
    conn = get_db()
    log_audit(conn, user["name"], "mijoz hisobotini guruhga yubordi", f"{client} {ym}")
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  CEO QO'LDA JARIMASI — CEO xodimni tanlab summa va sabab kiritadi, shu oy daromadidan ayriladi
# ------------------------------------------------------------
MANUAL_PENALTY_MAX = 50_000_000


def _manual_penalties(conn, name, ym):
    """Xodimning shu oydagi (bekor qilinmagan) CEO jarimalari."""
    return [dict(r) for r in conn.execute(
        "SELECT id, amount, reason, pdate FROM manual_penalties "
        "WHERE person=? AND ym=? AND COALESCE(cancelled,0)=0 ORDER BY pdate, id", (name, ym)).fetchall()]


def api_penalties(user, ym=None):
    """CEO: oy bo'yicha qo'lda jarimalar ro'yxati + jarima kiritish mumkin bo'lgan xodimlar."""
    if user["role"] != "ceo":
        return {"error": "Faqat CEO"}, 403
    ym = (ym or "").strip() or uz_today().strftime("%Y-%m")
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM manual_penalties WHERE ym=? ORDER BY COALESCE(cancelled,0), pdate DESC, id DESC", (ym,)).fetchall()]
    names, _ed = _all_employee_names(conn)
    active = {r["name"] for r in conn.execute("SELECT name FROM users WHERE active=1").fetchall()}
    people = sorted(n for n in names if n in active and n != "Dilshod Khamraev")
    archived = bool(conn.execute("SELECT ym FROM monthly_archive WHERE ym=?", (ym,)).fetchone())
    conn.close()
    total = sum(r["amount"] or 0 for r in rows if not r.get("cancelled"))
    return {"ym": ym, "penalties": rows, "total": total, "people": people, "archived": archived}


def api_penalty_add(user, b):
    if user["role"] != "ceo":
        return {"error": "Faqat CEO"}, 403
    person = (b.get("person") or "").strip()
    reason = (b.get("reason") or "").strip()
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    if amount <= 0 or amount > MANUAL_PENALTY_MAX:
        return {"error": "Jarima summasini to'g'ri kiriting"}, 400
    if len(reason) < 3:
        return {"error": "Jarima sababini yozing (xodim shuni ko'radi)"}, 400
    pdate = (b.get("pdate") or "").strip() or uz_today().isoformat()
    try:
        d = datetime.date.fromisoformat(pdate)
    except ValueError:
        return {"error": "Sana noto'g'ri"}, 400
    if d > uz_today():
        return {"error": "Kelajak sanasiga jarima yozib bo'lmaydi"}, 400
    ym = pdate[:7]
    conn = get_db()
    names, _ed = _all_employee_names(conn)
    if person not in names or person == "Dilshod Khamraev":
        conn.close()
        return {"error": "Bu xodimga jarima yozib bo'lmaydi"}, 400
    if conn.execute("SELECT ym FROM monthly_archive WHERE ym=?", (ym,)).fetchone():
        conn.close()
        return {"error": f"{ym} oyi arxivlangan — arxivlangan oyga jarima kiritib bo'lmaydi. Joriy oy sanasini tanlang."}, 400
    conn.execute("INSERT INTO manual_penalties (person, amount, reason, pdate, ym, created_by, created_at) VALUES (?,?,?,?,?,?,?)",
                 (person, amount, reason, pdate, ym, user["name"], now_local()))
    log_audit(conn, user["name"], "jarima yozdi", f"{person}: -{amount} · {reason}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_penalty_cancel(user, pid):
    if user["role"] != "ceo":
        return {"error": "Faqat CEO"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM manual_penalties WHERE id=?", (pid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if conn.execute("SELECT ym FROM monthly_archive WHERE ym=?", (row["ym"],)).fetchone():
        conn.close()
        return {"error": "Oy arxivlangan — jarimani bekor qilib bo'lmaydi"}, 400
    conn.execute("UPDATE manual_penalties SET cancelled=1, cancelled_by=?, cancelled_at=? WHERE id=?",
                 (user["name"], now_local(), pid))
    log_audit(conn, user["name"], "jarimani bekor qildi", f"{row['person']}: -{row['amount']} · {row['reason']}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_payroll(user, ym=None):
    """ym — faqat CEO uchun: o'tgan biror oyni tanlab ko'rish (masalan oy
    o'tib ketgach ham o'sha oyga to'lov kiritish uchun). Boshqalar doim
    joriy oyni ko'radi."""
    rate = get_usd_rate()
    conn = get_db()
    if user["role"] == "ceo":
        ym = (ym or "").strip() or None
        people = [p for p in (compute_salary(conn, n, rate, ym=ym) for n in SALARY) if p]
        conn.close()
        return {"rate": rate, "isCeo": True, "people": people,
                "ym": ym or uz_now().strftime("%Y-%m"),
                "grandTotal": sum(p["total"] for p in people)}
    me = compute_salary(conn, user["name"], rate)
    conn.close()
    return {"rate": rate, "isCeo": False, "me": me}


VTYPE_LABEL = {"reels": "Reels", "podcast": "Podcast", "youtube": "YouTube video",
               "ai_video": "AI video", "ai_karusel": "AI karusel", **{k: VIDEO_TYPES[k] for k in FIXED_PRICE_VTYPES}}


def _all_employee_names(conn):
    """SALARY'dagi hamma + barcha montajchilar (SALARY'da bo'lmagan piece-rate'lar
    ham), dublikatsiz — oylik umumiy hisobot uchun to'liq xodimlar ro'yxati."""
    _mw, _mp = _montajchi_where()
    editor_names = [r["name"] for r in conn.execute(
        "SELECT name FROM users WHERE " + _mw + " ORDER BY name", _mp).fetchall()]
    names = list(SALARY.keys())
    for n in editor_names:
        if n not in names:
            names.append(n)
    return names, set(editor_names)


def _piece_rate_payroll(conn, ym=None):
    """SALARY'da yo'q dona-hisobdagi montajchilar (Oygul, Muhammadyusuf, Murod...)
    shu oy uchun jami/to'langan puli. [(name, earned, paid), ...]. Ular ham
    kompaniya chiqimi — payroll jamiga qo'shilishi kerak."""
    _names, editors = _all_employee_names(conn)
    out = []
    for n in sorted(editors):
        if _salaried(n, ym or uz_now().strftime("%Y-%m")):
            continue
        es = editor_summary(conn, n, ym)
        if es["earned"] or es["paid"] or es["montajEarned"]:
            out.append((n, es["earned"], es["paid"], es))
    return out


def _video_type_breakdown(conn, name, ym):
    rows = conn.execute(
        "SELECT vtype, amount FROM videos WHERE editor=? AND approved_at LIKE ? "
        "AND status IN ('qabul_qilindi','joylandi')", (name, ym + "%")).fetchall()
    agg = {}
    for r in rows:
        k = r["vtype"] or "nomalum"
        d = agg.setdefault(k, {"count": 0, "amount": 0})
        d["count"] += 1
        d["amount"] += r["amount"] or 0
    cancelled = conn.execute(
        "SELECT COUNT(*) AS c FROM videos WHERE editor=? AND status='bekor_qilindi' AND vdate LIKE ?",
        (name, ym + "%")).fetchone()["c"] or 0
    return agg, cancelled


def _employee_month_report(conn, name, ym, rate, editor_names):
    """Bitta xodim uchun oylik hisobot matni + jami/to'langan/qolgan/jarima
    summasi (kompaniya hisobotidagi qarz reytingi va jarima jamlanmasi uchun)."""
    lines = [f"👤 {name}"]
    penalties = 0

    sal = compute_salary(conn, name, rate, ym=ym) if _salaried(name, ym) else None
    if sal:
        lines.append(f"   Lavozim: {sal['title']}")
        for c in sal["components"]:
            if c.get("kind") == "penalty" and c["amount"] < 0:
                penalties += -c["amount"]
            lines.append(f"   • {c['label']}: {som(c['amount'])}")
        total, paid, remaining = sal["total"], sal["paid"], sal["remaining"]
    else:
        s = editor_summary(conn, name, ym)
        lines.append("   Lavozim: Montajchi (dona-hisobda)")
        lines.append(f"   • Montaj puli: {som(s['montajEarned'])}")
        if s["reelsQuotaPenalty"]:
            lines.append(f"   • Kunlik reels normasi jarimasi: -{som(s['reelsQuotaPenalty'])}")
            penalties += s["reelsQuotaPenalty"]
        if s["montajLatePenalty"]:
            lines.append(f"   • Montaj {MONTAJ_LATE_DAYS} kunda tugatilmadi jarimasi: -{som(s['montajLatePenalty'])}")
            penalties += s["montajLatePenalty"]
        for mp in s.get("manualPenalties", []):
            lines.append(f"   • Jarima (CEO): {mp['reason']}: -{som(mp['amount'])}")
            penalties += int(mp["amount"] or 0)
        if s["monthlyVolumeBonus"]:
            lines.append(f"   • Oylik hajm bonusi ({s['monthlyVolumeCount']}/{s['monthlyVolumeTarget']}+ video): "
                          f"+{som(s['monthlyVolumeBonus'])}")
        total, paid, remaining = s["earned"], s["paid"], s["remaining"]
    lines.append(f"   JAMI: {som(total)} | To'langan: {som(paid)} | Qoldi: {som(remaining)}")

    if name in editor_names:
        agg, cancelled = _video_type_breakdown(conn, name, ym)
        if agg:
            lines.append("   Videolar:")
            for vt, d in sorted(agg.items(), key=lambda x: -x[1]["amount"]):
                lbl = VTYPE_LABEL.get(vt, vt)
                lines.append(f"     - {lbl}: {d['count']} ta — {som(d['amount'])}")
        if cancelled:
            lines.append(f"     - Bekor qilingan: {cancelled} ta")
        s2 = editor_summary(conn, name)
        lines.append(f"   Daraja: {s2['rank_icon']} {s2['rank_label']} "
                      f"({s2['in_rank']}/100, keyingisi: {s2['next_label']})")

    if name in ATTENDANCE_USERS:
        from calendar import monthrange
        yy, mm = (int(x) for x in ym.split("-"))
        today_for_ym = datetime.date(yy, mm, monthrange(yy, mm)[1])
        att = _attend_month(conn, name, today_for_ym)
        lines.append(f"   Davomat: {att['onTimeDays']} o'z vaqtida, {att['lateDays']} kech, "
                      f"{att['absentDays']} kelmagan, {att['otpuskDays']} otpusk")
        if att["attendancePenalty"]:
            lines.append(f"     - Davomat jarimasi: -{som(att['attendancePenalty'])}")

    return {"name": name, "text": "\n".join(lines), "total": total, "paid": paid,
            "remaining": remaining, "penalties": penalties}


def _company_month_report_text(conn, ym):
    """Kadr Studio + Kadr Media umumiy oylik moliyaviy hisoboti (api_advisor
    ustidan qurilgan — bir xil raqamlar, faqat Telegram matn ko'rinishida)."""
    fake_user = {"role": "ceo", "name": "Dilshod Khamraev"}
    adv = api_advisor(fake_user)
    lines = [f"🏢 <b>Kadr Media + Kadr Studio — {ym} umumiy hisobot</b>", ""]
    lines.append(f"📊 Holat: <b>{adv['statusLabel']}</b>")
    lines.append(f"💰 Kompaniya sof foyda: {som(adv['companyNet'])} "
                  f"(oy oxiri prognoz: {som(adv['forecastNet'])})")
    lines.append("")
    lines.append(f"🎥 Kadr Studio — daromad: {som(adv['studioPL']['income'])}, "
                  f"sof: {som(adv['studioPL']['net'])}")
    lines.append(f"📽 Kadr Media — daromad: {som(adv['mediaPL']['income'])}, "
                  f"sof: {som(adv['mediaPL']['net'])}")
    lines.append(f"👥 Umumiy oylik fond (payroll): {som(adv['payrollTotal'])}")
    lines.append(f"💵 Hozir qo'lda naqd: {som(adv['cashNow'])} | "
                  f"Mijoz/studiodan yig'ilishi kerak: {som(adv['toCollect'])}")
    if adv["alerts"]:
        lines.append("")
        lines.append("⚠️ Ogohlantirishlar:")
        for a in adv["alerts"]:
            lines.append(f"  {a['icon']} <b>{a['title']}</b> — {a['text']}")
    return "\n".join(lines)


def _build_monthly_report(conn, ym):
    """Berilgan oy uchun kompaniya matni + har bir xodim hisoboti + qarz
    reytingi + jami jarima — hisoblaydi, LEKIN hech narsa yubormaydi/yozmaydi
    (preview va haqiqiy yuborish ikkalasi ham shundan foydalanadi)."""
    rate = get_usd_rate()
    names, editor_names = _all_employee_names(conn)
    reports = [_employee_month_report(conn, n, ym, rate, editor_names) for n in names]
    debts = sorted(((r["name"], r["remaining"]) for r in reports if r["remaining"] > 0),
                    key=lambda x: -x[1])
    total_penalties = sum(r["penalties"] for r in reports)

    company_text = _company_month_report_text(conn, ym)
    if debts:
        debts_lines = "\n".join(f"  {i+1}. {n} — {som(r)}" for i, (n, r) in enumerate(debts))
        company_text += f"\n\n💳 <b>Qolgan qarzlar (eng ko'pdan kamga)</b>:\n{debts_lines}"
    company_text += f"\n\n⚠️ Bu oy jami jarimalar (barcha xodim): {som(total_penalties)}"

    employees_doc = f"XODIMLAR OYLIK HISOBOTI — {ym}\n" + "=" * 40 + "\n\n" + \
        "\n\n".join(r["text"] for r in reports)
    return {"companyText": company_text, "employeesDoc": employees_doc,
            "employeeCount": len(reports)}


def _send_monthly_report(conn, ym, mark_sent=True):
    """Hisobotni haqiqatan CEO'ga yuboradi + (birinchi marta bo'lsa) arxivlaydi
    + monthly_report_log'ga yozadi (mark_sent=False bo'lsa — faqat yuboradi,
    'yuborilgan' deb belgilamaydi — qo'lda qayta-yuborishda foydali)."""
    ceo_chat = _get_ceo_chat_id(conn)
    if not ceo_chat:
        return {"ok": False, "error": "CEO chat_id topilmagan — botga shaxsiy (DM) yozib, ro'yxatdan o'ting"}

    built = _build_monthly_report(conn, ym)
    send_telegram(built["companyText"], chat_id=ceo_chat)
    doc_ok = send_telegram_document(
        built["employeesDoc"].encode("utf-8"), f"xodimlar-{ym}.txt",
        f"👥 Barcha xodimlar — {ym} oylik hisobot ({built['employeeCount']} kishi)", chat_id=ceo_chat)

    if not conn.execute("SELECT ym FROM monthly_archive WHERE ym=?", (ym,)).fetchone():
        snap = _month_snapshot(conn, ym, "avtomatik oylik hisobot")
        data = json.dumps(snap, ensure_ascii=False)
        conn.execute("INSERT INTO monthly_archive (ym, data, net, created_by, created_at) VALUES (?,?,?,?,?)",
                     (ym, data, snap["companyNet"], "Tizim (oylik hisobot)", now_local()))

    if mark_sent:
        ex = conn.execute("SELECT id FROM monthly_report_log WHERE ym=?", (ym,)).fetchone()
        if ex:
            conn.execute("UPDATE monthly_report_log SET sent_at=? WHERE ym=?", (now_local(), ym))
        else:
            conn.execute("INSERT INTO monthly_report_log (ym, sent_at) VALUES (?,?)", (ym, now_local()))
    log_audit(conn, "Tizim", "oylik hisobot yuborildi", ym)
    conn.commit()
    return {"ok": True, "ym": ym, "employees": built["employeeCount"], "documentSent": doc_ok}


def api_cron_monthly_report():
    """Har oyning OXIRGI KUNI, soat 23:00'dan keyin — CEO'ga shaxsiy DM orqali
    (1) kompaniya umumiy moliyaviy hisoboti xabar sifatida, (2) barcha xodimlarning
    to'liq oylik hisoboti bitta .txt hujjat sifatida yuboriladi. Oyiga bir marta
    (monthly_report_log orqali himoyalangan, cron necha marta chaqirilsa ham)."""
    from calendar import monthrange
    today = uz_today()
    dim = monthrange(today.year, today.month)[1]
    if today.day != dim:
        return {"ok": True, "skipped": "bugun oyning oxirgi kuni emas"}
    if uz_now().strftime("%H:%M") < "23:00":
        return {"ok": True, "skipped": "hali vaqti emas (23:00dan keyin)"}

    ym = today.strftime("%Y-%m")
    conn = get_db()
    if conn.execute("SELECT 1 FROM monthly_report_log WHERE ym=?", (ym,)).fetchone():
        conn.close()
        return {"ok": True, "skipped": "bu oy uchun hisobot allaqachon yuborilgan"}
    result = _send_monthly_report(conn, ym)
    conn.close()
    return result


def api_admin_monthly_report_preview(user, ym=None):
    """CEO — joriy (yoki berilgan) oy uchun hisobot matnini KO'RIB CHIQADI,
    hech narsa yubormaydi/yozmaydi. Test/tekshirish uchun."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    ym = (ym or "").strip() or uz_now().strftime("%Y-%m")
    conn = get_db()
    built = _build_monthly_report(conn, ym)
    conn.close()
    return {"ym": ym, **built}


def api_admin_monthly_report_send(user, ym=None):
    """CEO — hisobotni HOZIR, qo'lda yuboradi (masalan sinash uchun, yoki
    23:00'ni kutmasdan). 'Yuborilgan' deb belgilamaydi — cron shu kuni
    kechqurun baribir avtomatik yuboraveradi (ikkalasi ham ishlasa muammo yo'q,
    xabar ikki marta borishi mumkin — shuning uchun buni faqat ataylab bosing)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    ym = (ym or "").strip() or uz_now().strftime("%Y-%m")
    conn = get_db()
    result = _send_monthly_report(conn, ym, mark_sent=False)
    conn.close()
    return result


def _add_months(d, n):
    from calendar import monthrange
    y = d.year + (d.month - 1 + n) // 12
    m = (d.month - 1 + n) % 12 + 1
    return datetime.date(y, m, min(d.day, monthrange(y, m)[1]))


def _newclient_progress(conn, person, today):
    """Yangi mijoz jalb qilish sharti bo'yicha blok-blok progress (NEWCLIENT_GOALS)."""
    cfg = NEWCLIENT_GOALS.get(person)
    if not cfg:
        return None
    start0 = datetime.date.fromisoformat(cfg["start"])
    blocks, ok_blocks = [], 0
    for i in range(cfg["months"]):
        bs = _add_months(start0, i)
        be = _add_months(start0, i + 1) - datetime.timedelta(days=1)
        items, pts, pend = [], 0, 0
        for r in conn.execute(
                "SELECT id, name, monthly_fee, sourced_at, frozen FROM projects "
                "WHERE sourced_by=? AND sourced_at>=? AND sourced_at<=? ORDER BY sourced_at",
                (person, bs.isoformat(), be.isoformat())).fetchall():
            fee = r["monthly_fee"] or 0
            big = fee >= cfg["big_fee"]
            p = 2 if big else (1 if fee >= cfg["min_fee"] else 0)
            paid = conn.execute(
                "SELECT COALESCE(SUM(amount),0) AS s FROM income_ledger "
                "WHERE source_type='client' AND source_label=? AND pdate>=?",
                (r["name"], r["sourced_at"])).fetchone()["s"] or 0
            paid_ok = fee > 0 and paid >= cfg["paid_ratio"] * fee
            counted = p if (paid_ok and not r["frozen"]) else 0
            pts += counted
            pend += p - counted
            items.append({"id": r["id"], "name": r["name"], "fee": fee,
                          "size": "katta" if big else ("kichik" if p else "juda kichik (sanalmaydi)"),
                          "points": p, "counted": counted, "paid": paid, "paidOk": paid_ok,
                          "frozen": bool(r["frozen"]), "sourcedAt": r["sourced_at"]})
        ok = pts >= cfg["points_per_month"]
        ok_blocks += 1 if ok else 0
        blocks.append({"start": bs.isoformat(), "end": be.isoformat(), "points": pts, "pending": pend,
                       "need": cfg["points_per_month"], "ok": ok, "items": items,
                       "current": bs <= today <= be, "past": today > be})
    end = datetime.date.fromisoformat(blocks[-1]["end"])
    return {"person": person, "bigFee": cfg["big_fee"], "minFee": cfg["min_fee"],
            "paidRatio": cfg["paid_ratio"], "blocks": blocks, "okBlocks": ok_blocks,
            "needBlocks": cfg["pass_blocks"], "totalPoints": sum(b["points"] for b in blocks),
            "needPoints": cfg["points_per_month"] * cfg["months"],
            "passed": sum(b["points"] for b in blocks) >= cfg["points_per_month"] * cfg["months"],
            "windowStart": cfg["start"], "windowEnd": blocks[-1]["end"], "finished": today > end}


def api_goals(user):
    """Yangi mijoz sharti: xodim o'zinikini, CEO hammasini + kredit berish ma'lumotlarini ko'radi."""
    name, role = user["name"], user["role"]
    people = list(NEWCLIENT_GOALS) if role == "ceo" else ([name] if name in NEWCLIENT_GOALS else [])
    if not people:
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    today = uz_today()
    res = {"goals": [_newclient_progress(conn, p, today) for p in people], "isCeo": role == "ceo"}
    if role == "ceo":
        res["projects"] = [{"id": r["id"], "name": r["name"], "fee": r["monthly_fee"] or 0,
                            "sourced_by": r["sourced_by"] or "", "sourced_at": r["sourced_at"] or ""}
                           for r in conn.execute(
                               "SELECT id, name, monthly_fee, sourced_by, sourced_at FROM projects ORDER BY name").fetchall()]
        res["people"] = list(NEWCLIENT_GOALS)
        res["today"] = today.isoformat()
    conn.close()
    return res


def api_goal_credit(user, pid, b):
    """CEO — yangi mijozni kim jalb qilganini belgilaydi (yoki person='' bilan bekor qiladi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    if person and person not in NEWCLIENT_GOALS:
        return {"error": "Bu xodimda yangi mijoz sharti yo'q"}, 400
    date = (b.get("date") or uz_today().isoformat()).strip()
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        return {"error": "Sana noto'g'ri (YYYY-MM-DD)"}, 400
    conn = get_db()
    row = conn.execute("SELECT name FROM projects WHERE id=?", (pid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Loyiha topilmadi"}, 404
    conn.execute("UPDATE projects SET sourced_by=?, sourced_at=? WHERE id=?",
                 (person, date if person else "", pid))
    log_audit(conn, user["name"], "yangi mijoz kreditini " + ("berdi" if person else "bekor qildi"),
              f"{row['name']} -> {person or '—'} ({date})")
    conn.commit()
    conn.close()
    return {"ok": True}


# ============================================================
#  SAFARI TANLOVI (promoushn) — barcha xodimlar shartlari, bitta mexanizm
#  Davr: PROMO_START..PROMO_END (3 oy), hisob JAMI bo'yicha, har shart 100% bajarilsa yutadi.
# ============================================================
PROMO_START = "2026-10-06"
PROMO_END = "2027-01-06"
PROMO_MONTHS = 3
PROMO_UNPAID_EDITORS = ("Sardor", "Xayrulloh")   # Studio/Media montaji puli hisoblanmaydi
PROMO_UNPAID_OPERATORS = ("Umid", "Samandar")    # Studio/Media ichki syomkasi operator puli hisoblanmaydi (Samandar — 2026-10-17 dan)

_M3 = lambda n: [n, n, n]
PROMO_GOALS = {
    "Xonzoda": [
        {"key": "amarkets", "kind": "videos", "label": "AMARKETS — reels", "project": "Amarkets (Bekzod Treding)", "vtype": "reels", "targets": _M3(10)},
        {"key": "fidda", "kind": "videos", "label": "FIDDA — reels (to'liq)", "project": "Fidda kumush taqinchoqlar", "vtype": "reels", "targets": _M3(20)},
        {"key": "irs_followers", "kind": "manual", "label": "IRS — yangi obunachi (sof o'sish)", "targets": _M3(3000)},
    ],
    "Gulmira": [
        {"key": "studio_income", "kind": "studio_income", "label": "Kadr Studio tushumi (kassaga)", "targets": _M3(33000000)},
        {"key": "lead_full", "kind": "lead_projects", "label": "Rahbarlik loyihalari — oylik reja to'liq topshirilsin"},
    ],
    "Shodiya": [
        {"key": "new_clients", "kind": "newclient", "label": "Yangi mijoz jalb qilish (ball)"},
    ],
    "Samandar": [],   # pastda to'ldiriladi
    "Umid": [
        {"key": "montaj", "kind": "montaj", "label": "Montaj (reels va boshqa, Studio/Media'siz)", "targets": [60, 65, 70], "exclude_vtypes": []},
        {"key": "studio_shoots", "kind": "shoots_internal", "label": "Kadr Studio uchun syomka", "which": "studio", "targets": _M3(4)},
        {"key": "media_shoots", "kind": "shoots_internal", "label": "Kadr Media uchun syomka", "which": "media", "targets": _M3(4)},
    ],
    "Sardor": [
        {"key": "montaj", "kind": "montaj", "label": "Montaj (podcast va Studio/Media'siz)", "targets": [60, 65, 70], "exclude_vtypes": ["podcast"]},
        {"key": "podcast", "kind": "podcast", "label": "Podcast montaji", "targets": _M3(2)},
        {"key": "studio_vids", "kind": "internal_vids", "label": "Kadr Studio uchun montaj", "which": "studio", "targets": _M3(3)},
        {"key": "media_vids", "kind": "internal_vids", "label": "Kadr Media uchun montaj", "which": "media", "targets": _M3(3)},
    ],
    "Oygul": [
        {"key": "montaj", "kind": "montaj", "label": "Montaj (Studio/Media'siz)", "targets": [70, 75, 80], "exclude_vtypes": []},
    ],
    "Xayrulloh": [
        {"key": "montaj", "kind": "montaj", "label": "Montaj (podcast va Studio/Media'siz)", "targets": [60, 65, 70], "exclude_vtypes": ["podcast"]},
        {"key": "podcast", "kind": "podcast", "label": "Podcast montaji", "targets": _M3(2)},
        {"key": "studio_vids", "kind": "internal_vids", "label": "Kadr Studio uchun montaj", "which": "studio", "targets": _M3(3)},
        {"key": "media_vids", "kind": "internal_vids", "label": "Kadr Media uchun montaj", "which": "media", "targets": _M3(3)},
    ],
    # Nodira 2026-10-10 da ishdan ketdi — tanlovdan chiqarildi (yangi sotuv menejer uchun alohida shart qo'yiladi)
}
_SAMANDAR_PROJECTS = [
    ("MEDLAYT klinika", 1200, [2000, 3000, 4000]),
    ("Dr Temur Nizamov", 900, [3000, 4000, 5000]),
    ("Rohatoy Murodullayevna", 900, [3000, 4000, 5000]),
    ("Arab tili o\u2019qtuvchi", 900, [3000, 4000, 5000]),   # Nodirbek Primqulov (arab tili) — dashboarddagi haqiqiy loyiha nomi
]
for _pn, _usd, _fol in _SAMANDAR_PROJECTS:
    _k = _pn.split()[0].lower()
    PROMO_GOALS["Samandar"] += [
        {"key": _k + "_video", "kind": "proj_video", "label": _pn + " — video reja to'liq", "project": _pn},
        {"key": _k + "_income", "kind": "proj_income", "label": _pn + " — tushum (to'liq)", "project": _pn, "usd": _usd},
        {"key": _k + "_followers", "kind": "manual", "label": _pn + " — yangi obunachi (sof o'sish)", "targets": _fol},
    ]
PROMO_PEOPLE = tuple(PROMO_GOALS)
PROMO_DONE = ("qabul_qilindi", "joylandi")


def _internal_kind(label):
    """Loyiha/mijoz nomi ichki Kadr Studio yoki Kadr Media'mi."""
    t = (label or "").lower()
    if "kadr studio" in t or "kadr studiya" in t:
        return "studio"
    if "kadr media" in t:
        return "media"
    return None


_INTERNAL_SQL = ("lower(COALESCE(project,'')) NOT LIKE '%kadr studio%' AND lower(COALESCE(project,'')) NOT LIKE '%kadr studiya%' "
                 "AND lower(COALESCE(project,'')) NOT LIKE '%kadr media%'")


def _promo_blocks(start0, end_inc):
    blocks = []
    for i in range(PROMO_MONTHS):
        bs = _add_months(start0, i)
        be = _add_months(start0, i + 1) - datetime.timedelta(days=1)
        if i == PROMO_MONTHS - 1:
            be = end_inc
        blocks.append((bs.isoformat(), be.isoformat()))
    return blocks


def _promo_proj(projects, name):
    p = _find_project(projects, name)
    return p


def _pm_videos(conn, p, lo, hi, vtype=None):
    if not p:
        return 0
    sql = ("SELECT COUNT(*) AS c FROM videos WHERE (project_id=? OR lower(COALESCE(project,''))=lower(?)) "
           "AND status IN ('qabul_qilindi','joylandi') AND substr(approved_at,1,10) BETWEEN ? AND ?")
    args = [p["id"], p["name"], lo, hi]
    if vtype:
        sql += " AND COALESCE(vtype,'reels')=?"
        args.append(vtype)
    return conn.execute(sql, args).fetchone()["c"] or 0


def _pm_income(conn, source_type, label, lo, hi):
    sql = "SELECT COALESCE(SUM(amount),0) AS s FROM income_ledger WHERE source_type=? AND pdate BETWEEN ? AND ?"
    args = [source_type, lo, hi]
    if label:
        sql += " AND source_label=?"
        args.append(label)
    return conn.execute(sql, args).fetchone()["s"] or 0


def _pm_editor(conn, person, lo, hi, mode, excl=(), which=None):
    base = ("SELECT COUNT(*) AS c FROM videos WHERE editor=? AND status IN ('qabul_qilindi','joylandi') "
            "AND substr(approved_at,1,10) BETWEEN ? AND ?")
    args = [person, lo, hi]
    if mode == "montaj":
        base += " AND " + _INTERNAL_SQL
        for vt in excl:
            base += " AND COALESCE(vtype,'reels')<>?"
            args.append(vt)
    elif mode == "podcast":
        base += " AND COALESCE(vtype,'reels')='podcast'"
    elif mode == "internal":
        base += " AND COALESCE(vtype,'reels')<>'podcast' AND lower(COALESCE(project,'')) LIKE ?"
        args.append("%kadr studio%" if which == "studio" else "%kadr media%")
    return conn.execute(base, args).fetchone()["c"] or 0


def _pm_shoots(conn, person, lo, hi, which):
    if which == "studio":
        a = conn.execute("SELECT COUNT(*) AS c FROM shoots WHERE operator=? AND sdate BETWEEN ? AND ? "
                         "AND (status IS NULL OR status<>'bekor_qilindi') AND lower(COALESCE(project,'')) LIKE '%kadr stud%'",
                         (person, lo, hi)).fetchone()["c"] or 0
        b = conn.execute("SELECT COUNT(*) AS c FROM studio_bookings WHERE operator=? AND bdate BETWEEN ? AND ? "
                         "AND (status IS NULL OR status<>'bekor_qilindi') AND lower(COALESCE(client_name,'')) LIKE '%kadr stud%'",
                         (person, lo, hi)).fetchone()["c"] or 0
    else:
        a = conn.execute("SELECT COUNT(*) AS c FROM shoots WHERE operator=? AND sdate BETWEEN ? AND ? "
                         "AND (status IS NULL OR status<>'bekor_qilindi') AND (lower(COALESCE(project,'')) LIKE '%kadr media%' OR shoot_type='kadr_media')",
                         (person, lo, hi)).fetchone()["c"] or 0
        b = conn.execute("SELECT COUNT(*) AS c FROM studio_bookings WHERE operator=? AND bdate BETWEEN ? AND ? "
                         "AND (status IS NULL OR status<>'bekor_qilindi') AND lower(COALESCE(client_name,'')) LIKE '%kadr media%'",
                         (person, lo, hi)).fetchone()["c"] or 0
    return a + b


def _credit_paid(conn, c):
    paid = c["paid_amount"] or 0
    if c["project_id"]:
        pr = conn.execute("SELECT name FROM projects WHERE id=?", (c["project_id"],)).fetchone()
        if pr:
            led = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM income_ledger "
                               "WHERE source_type='client' AND source_label=? AND pdate>=?",
                               (pr["name"], c["credited_at"] or PROMO_START)).fetchone()["s"] or 0
            paid = max(paid, led)
    return paid


def _promo_cond(key, label, kind, target, current, blocks=None, **extra):
    c = {"key": key, "label": label, "kind": kind, "target": target, "current": current,
         "pct": min(100, int(100 * current / target)) if target else 0,
         "ok": bool(target) and current >= target, "blocks": blocks or []}
    c.update(extra)
    return c


def _promo_progress(conn, person, today):
    goals = PROMO_GOALS.get(person)
    if goals is None:
        return None
    start0 = datetime.date.fromisoformat(PROMO_START)
    end_inc = datetime.date.fromisoformat(PROMO_END)
    blocks = _promo_blocks(start0, end_inc)
    lo, hi = PROMO_START, PROMO_END
    rate = get_usd_rate()
    projects = [dict(r) for r in conn.execute("SELECT * FROM projects").fetchall()]
    total_days = (end_inc - start0).days + 1
    elapsed = max(0, min(total_days, (today - start0).days + 1))
    frac = elapsed / total_days if total_days else 0
    conds = []
    for g in goals:
        k, kind, label = g["key"], g["kind"], g["label"]
        t = g.get("targets")
        if kind in ("videos", "montaj", "podcast", "internal_vids", "shoots_internal", "studio_income"):
            if kind == "videos":
                p = _promo_proj(projects, g["project"])
                f = lambda a, b: _pm_videos(conn, p, a, b, g.get("vtype"))
            elif kind == "montaj":
                f = lambda a, b: _pm_editor(conn, person, a, b, "montaj", g.get("exclude_vtypes") or [])
            elif kind == "podcast":
                f = lambda a, b: _pm_editor(conn, person, a, b, "podcast")
            elif kind == "internal_vids":
                f = lambda a, b: _pm_editor(conn, person, a, b, "internal", which=g["which"])
            elif kind == "shoots_internal":
                f = lambda a, b: _pm_shoots(conn, person, a, b, g["which"])
            else:
                f = lambda a, b: _pm_income(conn, "studio", None, a, b)
            cur = f(lo, hi)
            bl = [{"label": f"{i + 1}-oy", "start": a, "end": b, "target": t[i], "current": f(a, b)} for i, (a, b) in enumerate(blocks)]
            c = _promo_cond(k, label, kind, sum(t), cur, bl, unit="so'm" if kind == "studio_income" else "ta")
            c["behind"] = (not c["ok"]) and cur < c["target"] * frac * 0.85
            conds.append(c)
        elif kind == "lead_projects":
            items, tt, cc = [], 0, 0
            for p in projects:
                if p.get("responsible") != person or p.get("frozen"):
                    continue
                need = (p.get("plan") or 0) * PROMO_MONTHS
                if need <= 0:
                    continue
                got = _pm_videos(conn, p, lo, hi)
                tt += need
                cc += min(got, need)
                items.append({"name": p["name"], "target": need, "current": got, "ok": got >= need})
            c = _promo_cond(k, label, kind, tt, cc, unit="ta", items=items)
            c["ok"] = bool(items) and all(i["ok"] for i in items)
            c["behind"] = (not c["ok"]) and cc < tt * frac * 0.85
            conds.append(c)
        elif kind == "proj_video":
            p = _promo_proj(projects, g["project"])
            need = ((p or {}).get("plan") or 0) * PROMO_MONTHS
            got = _pm_videos(conn, p, lo, hi)
            c = _promo_cond(k, label, kind, need, got, unit="ta", missing=p is None)
            c["behind"] = (not c["ok"]) and got < need * frac * 0.85
            conds.append(c)
        elif kind == "proj_income":
            p = _promo_proj(projects, g["project"])
            exp = g["usd"] * rate
            fee = (p or {}).get("monthly_fee") or 0
            warn = ""
            if fee < exp * 0.7:
                warn = f"Dashboardda narx {fee:,} so'm, haqiqiy {g['usd']}$ (~{int(exp):,} so'm) — loyiha narxini to'g'rilang".replace(",", " ")
                fee = exp
            need = int(fee) * PROMO_MONTHS
            got = _pm_income(conn, "client", (p or {}).get("name"), lo, hi) if p else 0
            c = _promo_cond(k, label, kind, need, got, unit="so'm", warn=warn, missing=p is None)
            c["behind"] = (not c["ok"]) and got < need * frac * 0.85
            conds.append(c)
        elif kind == "manual":
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM promo_manual WHERE person=? AND goal_key=? ORDER BY month_idx, id", (person, k)).fetchall()]
            bl = []
            for i, (a, b) in enumerate(blocks):
                conf = sum(r["value"] for r in rows if r["month_idx"] == i and r["status"] == "tasdiqlandi")
                pend = sum(r["value"] for r in rows if r["month_idx"] == i and r["status"] == "kutilmoqda")
                bl.append({"label": f"{i + 1}-oy", "start": a, "end": b, "target": t[i], "current": conf, "pending": pend})
            cur = sum(x["current"] for x in bl)
            c = _promo_cond(k, label, kind, sum(t), cur, bl, unit="ta", manual=True,
                            pending=sum(x["pending"] for x in bl),
                            entries=[{"id": r["id"], "month": r["month_idx"], "value": r["value"], "note": r["note"], "status": r["status"]} for r in rows])
            c["behind"] = (not c["ok"]) and cur < c["target"] * frac * 0.85
            conds.append(c)
        elif kind == "credits":
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM promo_credits WHERE person=? AND kind=? AND status='active' ORDER BY id",
                (person, g["credit_kind"])).fetchall()]
            items, bl = [], [{"label": f"{i + 1}-oy", "start": a, "end": b, "target": t[i], "current": 0} for i, (a, b) in enumerate(blocks)]
            cnt = 0
            for r in rows:
                paid = _credit_paid(conn, r)
                ok = (r["price"] or 0) > 0 and paid >= r["price"]
                items.append({"id": r["id"], "label": r["label"], "price": r["price"], "paid": paid, "ok": ok,
                              "date": r["credited_at"], "projectId": r["project_id"]})
                if ok:
                    cnt += 1
                    for x in bl:
                        if x["start"] <= (r["credited_at"] or "") <= x["end"]:
                            x["current"] += 1
            c = _promo_cond(k, label, kind, sum(t), cnt, bl, unit="ta", items=items)
            c["behind"] = (not c["ok"]) and cnt < c["target"] * frac * 0.85
            conds.append(c)
        elif kind == "newclient":
            nc = _newclient_progress(conn, person, today)
            c = _promo_cond(k, label, kind, nc["needPoints"], nc["totalPoints"],
                            [{"label": f"{i + 1}-oy", "start": b["start"], "end": b["end"], "target": b["need"], "current": b["points"]}
                             for i, b in enumerate(nc["blocks"])], unit="ball", clients=nc["blocks"],
                            bigFee=nc["bigFee"], minFee=nc["minFee"])
            c["behind"] = (not c["ok"]) and nc["totalPoints"] < nc["needPoints"] * frac * 0.85
            conds.append(c)
    return {"person": person, "conditions": conds, "start": PROMO_START, "end": PROMO_END,
            "daysLeft": max(0, (end_inc - today).days), "dayNo": elapsed, "totalDays": total_days,
            "started": today >= start0, "finished": today > end_inc,
            "allOk": bool(conds) and all(c["ok"] for c in conds),
            "okCount": sum(1 for c in conds if c["ok"])}


def api_promo(user):
    name, role = user["name"], user["role"]
    people = list(PROMO_PEOPLE) if role == "ceo" else ([name] if name in PROMO_GOALS else [])
    if not people:
        return {"error": "Ruxsat yo'q"}, 403
    import traceback
    conn = get_db()
    today = uz_today()
    out = []
    for p in people:
        try:
            out.append(_promo_progress(conn, p, today))
        except Exception as e:   # bitta xodimdagi xato qolganlarini buzmasin
            traceback.print_exc()
            try:
                conn.raw.rollback()   # Postgres: xatodan keyingi tranzaksiyani tiklash
            except Exception:
                pass
            out.append({"person": p, "conditions": [], "error": f"{type(e).__name__}: {str(e)[:300]}",
                        "start": PROMO_START, "end": PROMO_END, "okCount": 0, "allOk": False,
                        "started": True, "finished": False, "dayNo": 0, "totalDays": 0, "daysLeft": 0})
    res = {"people": out, "isCeo": role == "ceo",
           "start": PROMO_START, "end": PROMO_END, "today": today.isoformat()}
    if role == "ceo":
        try:
            res["projects"] = [{"id": r["id"], "name": r["name"], "fee": r["monthly_fee"] or 0,
                                "sourced_by": r["sourced_by"] or "", "sourced_at": r["sourced_at"] or ""}
                               for r in conn.execute("SELECT id, name, monthly_fee, sourced_by, sourced_at FROM projects ORDER BY name").fetchall()]
            res["pendingManual"] = [dict(r) for r in conn.execute(
                "SELECT * FROM promo_manual WHERE status='kutilmoqda' ORDER BY id").fetchall()]
        except Exception as e:
            traceback.print_exc()
            try:
                conn.raw.rollback()
            except Exception:
                pass
            res["projects"], res["pendingManual"] = [], []
            res["ceoError"] = f"{type(e).__name__}: {str(e)[:300]}"
        res["creditPeople"] = list(NEWCLIENT_GOALS)
    conn.close()
    return res


def api_promo_manual_submit(user, b):
    name, role = user["name"], user["role"]
    person = (b.get("person") or name).strip() if role == "ceo" else name
    goals = {g["key"]: g for g in PROMO_GOALS.get(person, []) if g["kind"] == "manual"}
    key = (b.get("goal_key") or "").strip()
    if key not in goals:
        return {"error": "Bu shart qo'lda kiritilmaydi yoki sizga tegishli emas"}, 400
    try:
        month = int(b.get("month_idx"))
        value = int(b.get("value"))
    except (TypeError, ValueError):
        return {"error": "Oy va qiymat raqam bo'lsin"}, 400
    if not 0 <= month < PROMO_MONTHS or value < 0:
        return {"error": "Oy yoki qiymat noto'g'ri"}, 400
    note = (b.get("note") or "").strip()
    if len(note) < 5 and role != "ceo":
        return {"error": "Dalil (Insights skrinshot havolasi yoki izoh) kamida 5 belgi bo'lsin"}, 400
    status = "tasdiqlandi" if role == "ceo" else "kutilmoqda"
    conn = get_db()
    conn.execute("INSERT INTO promo_manual (person, goal_key, month_idx, value, note, status, entered_by, entered_at, decided_by, decided_at) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (person, key, month, value, note, status, name, now_local(),
                  name if role == "ceo" else "", now_local() if role == "ceo" else ""))
    log_audit(conn, name, "tanlov: qo'lda natija kiritdi", f"{person} · {key} · {month + 1}-oy · {value}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_promo_manual_decide(user, mid, b):
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    action = b.get("action")
    if action not in ("accept", "reject"):
        return {"error": "Noto'g'ri amal"}, 400
    conn = get_db()
    row = conn.execute("SELECT person, goal_key FROM promo_manual WHERE id=?", (mid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    conn.execute("UPDATE promo_manual SET status=?, decided_by=?, decided_at=? WHERE id=?",
                 ("tasdiqlandi" if action == "accept" else "rad", user["name"], now_local(), mid))
    log_audit(conn, user["name"], "tanlov: natijani " + ("tasdiqladi" if action == "accept" else "rad etdi"),
              f"{row['person']} · {row['goal_key']} · #{mid}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_promo_credit_add(user, b):
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    kind = (b.get("kind") or "").strip()
    cks = {g.get("credit_kind") for g in PROMO_GOALS.get(person, []) if g["kind"] == "credits"}
    if kind not in cks:
        return {"error": "Bu xodim uchun bunday kredit turi yo'q"}, 400
    label = (b.get("label") or "").strip()
    if not label:
        return {"error": "Mijoz/paket nomini yozing"}, 400
    date = (b.get("date") or uz_today().isoformat()).strip()
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        return {"error": "Sana noto'g'ri"}, 400
    pid = b.get("project_id")
    pid = int(pid) if pid not in (None, "", 0, "0") else None
    try:
        price = int(b.get("price") or 0)
    except (TypeError, ValueError):
        price = 0
    conn = get_db()
    if pid:
        pr = conn.execute("SELECT monthly_fee FROM projects WHERE id=?", (pid,)).fetchone()
        if not pr:
            conn.close()
            return {"error": "Loyiha topilmadi"}, 404
        if price <= 0:
            price = pr["monthly_fee"] or 0
    if kind == "podcast_pkg" and price <= 0:
        price = 2000000
    if kind == "paket300" and price <= 0:
        price = 300 * get_usd_rate()
    conn.execute("INSERT INTO promo_credits (person, kind, label, project_id, price, credited_at, paid_amount, status, created_by, created_at) "
                 "VALUES (?,?,?,?,?,?,0,'active',?,?)", (person, kind, label, pid, int(price), date, user["name"], now_local()))
    log_audit(conn, user["name"], "tanlov: kredit berdi", f"{person} · {kind} · {label} · {int(price)}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_promo_credit_update(user, cid, b):
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    action = b.get("action")
    conn = get_db()
    row = conn.execute("SELECT person, label FROM promo_credits WHERE id=?", (cid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if action == "paid":
        try:
            amt = max(0, int(b.get("amount") or 0))
        except (TypeError, ValueError):
            conn.close()
            return {"error": "Summa raqam bo'lsin"}, 400
        conn.execute("UPDATE promo_credits SET paid_amount=? WHERE id=?", (amt, cid))
        log_audit(conn, user["name"], "tanlov: to'lovni tasdiqladi", f"{row['person']} · {row['label']} · {amt}")
    elif action == "delete":
        conn.execute("UPDATE promo_credits SET status='bekor' WHERE id=?", (cid,))
        log_audit(conn, user["name"], "tanlov: kreditni bekor qildi", f"{row['person']} · {row['label']}")
    else:
        conn.close()
        return {"error": "Noto'g'ri amal"}, 400
    conn.commit()
    conn.close()
    return {"ok": True}


def _creative_can_decide(user, project_responsible, author):
    """G'oyani qabul/rad qila oladi: CEO, koordinator, yoki shu loyihaning rahbari —
    lekin muallifning o'zi hech qachon."""
    if user["name"] == author:
        return False
    return user["role"] in ("ceo", "coordinator") or (
        bool(project_responsible) and project_responsible == user["name"])


def api_creative(user):
    """Kreativ strateg paneli: loyiha bo'yicha progress, g'oyalar ro'yxati, ruxsatlar.
    Ko'radi: strateg (o'zinikini), CEO/koordinator (hammasini), loyiha rahbari
    (faqat o'z loyihalaridagi g'oyalarni)."""
    name, role = user["name"], user["role"]
    is_strat = name == CREATIVE_STRATEGIST
    conn = get_db()
    projs = {r["name"]: dict(r) for r in conn.execute(
        "SELECT name, responsible, frozen FROM projects").fetchall()}
    my_projects = {p for p in CREATIVE_PROJECTS if projs.get(p, {}).get("responsible") == name}
    if not (is_strat or role in ("ceo", "coordinator") or my_projects):
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    ym = uz_now().strftime("%Y-%m")
    counts = _creative_counts(conn, ym)
    rate = get_usd_rate()
    conn2 = get_db()
    show_pay = is_strat or role == "ceo"
    _total, pay_det = _creative_pay(conn, CREATIVE_STRATEGIST, rate, ym)
    pay_by_proj = {d["project"]: d for d in pay_det}
    progress = []
    for pname, pc in CREATIVE_PROJECTS.items():
        if not (is_strat or role in ("ceo", "coordinator") or pname in my_projects):
            continue
        c = counts.get(pname, {})
        info = projs.get(pname) or {}
        row = {"project": pname, "need": pc["ideas"], "rate": pc["usd"],
               "accepted": c.get("accepted", 0), "used": c.get("used", 0),
               "pending": c.get("pending", 0), "rejected": c.get("rejected", 0),
               "responsible": info.get("responsible") or "", "frozen": bool(info.get("frozen")),
               "missing": pname not in projs}
        if show_pay:
            row["pct"] = (pay_by_proj.get(pname) or {}).get("pct", 0)
            row["usd"] = (pay_by_proj.get(pname) or {}).get("usd", 0)
        progress.append(row)
    ideas = []
    for r in conn.execute("SELECT * FROM creative_ideas ORDER BY id DESC LIMIT 300").fetchall():
        d = dict(r)
        if not (is_strat or role in ("ceo", "coordinator") or d["project"] in my_projects):
            continue
        resp = (projs.get(d["project"]) or {}).get("responsible")
        d["canDecide"] = d["status"] == "taklif" and _creative_can_decide(user, resp, d["created_by"])
        d["canUse"] = d["status"] == "qabul" and (is_strat or _creative_can_decide(user, resp, d["created_by"]))
        d["canDelete"] = d["status"] == "taklif" and (name == d["created_by"] or role == "ceo")
        ideas.append(d)
    conn.close()
    res = {"month": ym, "isStrategist": is_strat, "strategist": CREATIVE_STRATEGIST,
           "progress": progress, "ideas": ideas,
           "template": [{"key": k, "label": lbl} for k, lbl in CREATIVE_TEMPLATE],
           "projects": list(CREATIVE_PROJECTS.keys()), "execWeight": CREATIVE_EXEC_WEIGHT}
    if show_pay:
        final, _det, c_closed, c_wd = _creative_pay_final(conn2, CREATIVE_STRATEGIST, rate, ym, uz_today())
        res["payTotal"] = final
        res["payBeforeClose"] = sum(d["usd"] for d in pay_det) * rate
        res["closedDays"], res["workdays"] = c_closed, c_wd
        res["payMaxUsd"] = sum(pc["usd"] for pc in CREATIVE_PROJECTS.values())
    conn2.close()
    return res


def api_creative_submit(user, b):
    if user["name"] != CREATIVE_STRATEGIST:
        return {"error": "Faqat kreativ strateg g'oya taklif qila oladi"}, 403
    project = (b.get("project") or "").strip()
    if project not in CREATIVE_PROJECTS:
        return {"error": "Bu loyiha kreativ strategiya ro'yxatida yo'q"}, 400
    title = (b.get("title") or "").strip()
    fields = {k: (b.get(k) or "").strip() for k, _ in CREATIVE_TEMPLATE}
    if len(title) < 3 or any(len(v) < 5 for v in fields.values()):
        return {"error": "Sarlavha va shablonning BARCHA maydonlari to'ldirilishi kerak (har biri kamida 5 belgi)"}, 400
    conn = get_db()
    resp_row = conn.execute("SELECT responsible FROM projects WHERE name=?", (project,)).fetchone()
    cols = "project, title, goal, audience, hook, outline, reference, kpi, status, created_by, created_at"
    params = (project, title, fields["goal"], fields["audience"], fields["hook"], fields["outline"],
              fields["reference"], fields["kpi"], "taklif", user["name"], now_local())
    sql = f"INSERT INTO creative_ideas ({cols}) VALUES ({','.join('?' * 11)})"
    if IS_PG:
        iid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        iid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "kreativ g'oya taklif qildi", f"#{iid} {project} · {title}")
    conn.commit()
    conn.close()
    responsible = (resp_row["responsible"] if resp_row else "") or ""
    # Rahbari muallifning o'zi bo'lsa (masalan KADR MEDIA) — qabul qiluvchi CEO/koordinator.
    who = _telegram_mention(responsible) if responsible and responsible != user["name"] else "CEO / koordinator"
    send_telegram(f"💡 <b>Yangi kreativ g'oya</b>\n📁 {project}\n📝 {title}\n👤 {user['name']}\n👀 Ko'rib chiqadi: {who}")
    return {"ok": True, "id": iid}


def api_creative_decide(user, iid, b):
    action = (b.get("action") or "").strip()
    reason = (b.get("reason") or "").strip()
    if action not in ("accept", "reject"):
        return {"error": "action noto'g'ri"}, 400
    conn = get_db()
    row = conn.execute("SELECT * FROM creative_ideas WHERE id=?", (iid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    row = dict(row)
    if row["status"] != "taklif":
        conn.close()
        return {"error": "Bu g'oya allaqachon ko'rib chiqilgan"}, 400
    pr = conn.execute("SELECT responsible FROM projects WHERE name=?", (row["project"],)).fetchone()
    resp = pr["responsible"] if pr else None
    if not _creative_can_decide(user, resp, row["created_by"]):
        conn.close()
        return {"error": "Bu g'oyani qabul/rad qilishga ruxsatingiz yo'q"}, 403
    if action == "reject" and len(reason) < 5:
        conn.close()
        return {"error": "Rad etish sababini yozing (kamida 5 belgi)"}, 400
    status = "qabul" if action == "accept" else "rad"
    conn.execute("UPDATE creative_ideas SET status=?, reason=?, decided_by=?, decided_at=? WHERE id=?",
                 (status, reason, user["name"], now_local(), iid))
    log_audit(conn, user["name"], "kreativ g'oyani " + ("qabul qildi" if status == "qabul" else "rad etdi"),
              f"#{iid} {row['project']} · {row['title']}")
    conn.commit()
    conn.close()
    icon = "✅" if status == "qabul" else "❌"
    send_telegram(f"{icon} <b>G'oya {'qabul qilindi' if status == 'qabul' else 'rad etildi'}</b>\n📁 {row['project']}\n"
                  f"📝 {row['title']}\n👤 Muallif: {row['created_by']} · 👮 {user['name']}"
                  + (f"\n💬 {reason}" if reason else ""))
    return {"ok": True, "status": status}


def api_creative_used(user, iid, b):
    conn = get_db()
    row = conn.execute("SELECT * FROM creative_ideas WHERE id=?", (iid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    row = dict(row)
    if row["status"] != "qabul":
        conn.close()
        return {"error": "Faqat qabul qilingan g'oya 'ishlatildi' deb belgilanadi"}, 400
    pr = conn.execute("SELECT responsible FROM projects WHERE name=?", (row["project"],)).fetchone()
    resp = pr["responsible"] if pr else None
    if not (user["name"] == CREATIVE_STRATEGIST or _creative_can_decide(user, resp, row["created_by"])):
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    link = (b.get("link") or "").strip()
    conn.execute("UPDATE creative_ideas SET status='ishlatildi', used_at=?, used_link=? WHERE id=?",
                 (now_local(), link, iid))
    log_audit(conn, user["name"], "kreativ g'oya ishlatildi", f"#{iid} {row['project']} · {row['title']}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_creative_delete(user, iid):
    conn = get_db()
    row = conn.execute("SELECT * FROM creative_ideas WHERE id=?", (iid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    row = dict(row)
    if row["status"] != "taklif" or not (user["name"] == row["created_by"] or user["role"] == "ceo"):
        conn.close()
        return {"error": "Faqat ko'rib chiqilmagan g'oyani muallif yoki CEO o'chira oladi"}, 403
    conn.execute("DELETE FROM creative_ideas WHERE id=?", (iid,))
    log_audit(conn, user["name"], "kreativ g'oya o'chirildi", f"#{iid} {row['project']} · {row['title']}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_my_salary_history(user):
    """Har kim FAQAT o'zining tarixini ko'radi: o'tgan (arxivlangan) oylardagi
    jami/to'langan/qolgan + umrbod olgan pulning jami summasi (motivatsiya uchun).
    Boshqa birovning maoshi bu yerda umuman ko'rinmaydi."""
    name = user["name"]
    if name not in SALARY:
        return {"error": "Sizga maosh tizimi tegishli emas"}, 404
    conn = get_db()
    lifetime = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS s FROM payments WHERE editor=?", (name,)).fetchone()["s"] or 0
    rows = conn.execute("SELECT ym, data FROM monthly_archive ORDER BY ym DESC").fetchall()
    history = []
    for r in rows:
        snap = json.loads(r["data"])
        for s in snap.get("salaries", []):
            if s["name"] == name:
                history.append({"ym": r["ym"], "total": s["total"], "paid": s["paid"], "remaining": s["remaining"]})
                break
    conn.close()
    return {"lifetimePaid": lifetime, "history": history}


def api_waive_penalty(user, b):
    """CEO — xodimning shu oylik kechikish jarimasini kechiradi/qaytaradi (toggle)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    if not person:
        return {"error": "Xodim kerak"}, 400
    ym = uz_now().strftime("%Y-%m")
    conn = get_db()
    ex = conn.execute("SELECT id FROM penalty_waiver WHERE person=? AND ym=?", (person, ym)).fetchone()
    if ex:
        conn.execute("DELETE FROM penalty_waiver WHERE id=?", (ex["id"],))
        waived = False
    else:
        conn.execute("INSERT INTO penalty_waiver (person, ym, created_by, created_at) VALUES (?,?,?,?)",
                     (person, ym, user["name"], now_local()))
        waived = True
    log_audit(conn, user["name"], "kechikish jarimasi " + ("kechirildi" if waived else "qaytarildi"), person)
    conn.commit()
    conn.close()
    return {"ok": True, "person": person, "waived": waived}


def api_clear_post_queue(user, b):
    """CEO — "Joylash kutmoqda" navbatidagi eski videolarni ommaviy yopadi:
    holati 'qabul_qilindi' (mijoz o'zi joylamaydigan) → 'joylandi'.
    Pul hisobiga ta'sir qilmaydi (ikkala holat ham DONE), posted_at/posted_by
    bo'sh qoladi (SMM joylash statistikasi buzilmasin), Telegram'ga xabar yo'q."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    sp = _self_post_names(conn)
    rows = conn.execute("SELECT id, project FROM videos WHERE status='qabul_qilindi'").fetchall()
    ids = [r["id"] for r in rows if r["project"] not in sp]
    if b.get("dry"):
        conn.close()
        return {"ok": True, "dry": True, "count": len(ids)}
    for vid in ids:
        conn.execute("UPDATE videos SET status='joylandi' WHERE id=? AND status='qabul_qilindi'", (vid,))
    log_audit(conn, user["name"], "Joylash navbatini ommaviy yopdi", f"{len(ids)} ta video 'joylandi' qilindi")
    conn.commit()
    conn.close()
    return {"ok": True, "count": len(ids)}


def api_admin_unpenalize_backstage(user, date_str):
    """CEO — shu sanadagi backstage jarimalarini (Gulmiraning -50 000/syomka
    + shu syomkalar operatorining hisoblanmagan puli) bekor qiladi: shoots va
    studio_bookings jadvallarida backstage_penalized=1 bo'lgan qatorlarni
    tozalaydi (operator_pay avtomatik qayta hisobga kiradi, chunki payroll
    hisobi backstage_penalized=0 bo'lgan qatorlarnigina sanaydi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    date_str = (date_str or "").strip()
    if not date_str:
        return {"error": "Sana kerak"}, 400
    conn = get_db()
    n1 = conn.execute(
        "SELECT COUNT(*) AS n FROM shoots WHERE sdate=? AND backstage_penalized=1", (date_str,)
    ).fetchone()["n"] or 0
    n2 = conn.execute(
        "SELECT COUNT(*) AS n FROM studio_bookings WHERE bdate=? AND backstage_penalized=1", (date_str,)
    ).fetchone()["n"] or 0
    conn.execute("UPDATE shoots SET backstage_penalized=0 WHERE sdate=? AND backstage_penalized=1", (date_str,))
    conn.execute("UPDATE studio_bookings SET backstage_penalized=0 WHERE bdate=? AND backstage_penalized=1", (date_str,))
    log_audit(conn, user["name"], "backstage jarimasini bekor qildi", f"{date_str} ({n1 + n2} ta)")
    conn.commit()
    conn.close()
    return {"ok": True, "date": date_str, "shoots": n1, "studio_bookings": n2}


# ------------------------------------------------------------
#  OTPUSK — har 2 oyda 1 marta, 5 kunlik, jarimasiz ta'til
# ------------------------------------------------------------
def api_request_otpusk(user, b):
    """Xodim — o'ziga OTPUSK_DAYS kunlik otpusk so'raydi (start_date'dan boshlab).
    2 oylik cooldown o'tmagan bo'lsa rad etiladi (CEOga ham xabar bormaydi —
    xodimning o'zi bunday so'rov yubora olmasligini ko'radi)."""
    if user["name"] not in ATTENDANCE_USERS:
        return {"error": "Sizga tegishli emas"}, 403
    start = (b.get("start_date") or "").strip()
    if not start:
        return {"error": "Boshlanish sanasi kerak"}, 400
    try:
        sd = datetime.date.fromisoformat(start)
    except (ValueError, TypeError):
        return {"error": "Sana noto'g'ri"}, 400
    ed = sd + datetime.timedelta(days=OTPUSK_DAYS - 1)
    conn = get_db()
    pending = conn.execute(
        "SELECT id FROM otpusk_requests WHERE person=? AND status='pending'", (user["name"],)).fetchone()
    if pending:
        conn.close()
        return {"error": "Sizda allaqachon ko'rib chiqilayotgan otpusk so'rovi bor"}, 400
    elig, next_ok = _otpusk_eligible(conn, user["name"])
    if not elig:
        conn.close()
        return {"error": f"Hali otpusk olish vaqti kelmagan — keyingi imkoniyat: {next_ok.isoformat()}"}, 400
    conn.execute(
        "INSERT INTO otpusk_requests (person, start_date, end_date, status, note, requested_at) VALUES (?,?,?,?,?,?)",
        (user["name"], sd.isoformat(), ed.isoformat(), "pending", (b.get("note") or "").strip(), now_local()))
    log_audit(conn, user["name"], "otpusk so'radi", f"{sd.isoformat()} — {ed.isoformat()}")
    conn.commit()
    conn.close()
    send_telegram(
        f"🏖 <b>Otpusk so'rovi</b>\n👤 {user['name']}\n"
        f"📅 {sd.isoformat()} — {ed.isoformat()} ({OTPUSK_DAYS} kun)\n\nCEO tasdiqlashi kerak."
    )
    return {"ok": True, "start_date": sd.isoformat(), "end_date": ed.isoformat()}


def api_otpusk_list(user):
    """CEO — barcha otpusk so'rovlari; xodim — faqat o'zinikini ko'radi."""
    conn = get_db()
    if user["role"] == "ceo":
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM otpusk_requests ORDER BY requested_at DESC").fetchall()]
    else:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM otpusk_requests WHERE person=? ORDER BY requested_at DESC", (user["name"],)).fetchall()]
    elig, next_ok = _otpusk_eligible(conn, user["name"]) if user["name"] in ATTENDANCE_USERS else (False, None)
    conn.close()
    return {"requests": rows, "eligible": elig, "nextEligible": next_ok.isoformat() if next_ok else None}


def api_otpusk_decide(user, b):
    """CEO — otpusk so'rovini tasdiqlaydi/rad etadi. Tasdiqlashda 2 oylik
    cooldown YANA tekshiriladi (himoya — vaqt o'tib ketgan bo'lishi mumkin)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    rid = b.get("id")
    decision = (b.get("decision") or "").strip()
    if decision not in ("approved", "rejected"):
        return {"error": "decision noto'g'ri"}, 400
    conn = get_db()
    row = conn.execute("SELECT * FROM otpusk_requests WHERE id=?", (rid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if row["status"] != "pending":
        conn.close()
        return {"error": "Bu so'rov allaqachon ko'rib chiqilgan"}, 400
    if decision == "approved":
        elig, next_ok = _otpusk_eligible(conn, row["person"])
        if not elig:
            conn.close()
            return {"error": f"Hali otpusk olish vaqti kelmagan — keyingi imkoniyat: {next_ok.isoformat()}"}, 400
    conn.execute(
        "UPDATE otpusk_requests SET status=?, decided_at=?, decided_by=? WHERE id=?",
        (decision, now_local(), user["name"], rid))
    log_audit(conn, user["name"], "otpusk so'rovi " + ("tasdiqlandi" if decision == "approved" else "rad etildi"),
              f"{row['person']} · {row['start_date']}—{row['end_date']}")
    conn.commit()
    conn.close()
    send_telegram(
        (f"✅ <b>Otpusk tasdiqlandi</b>\n👤 {row['person']}\n📅 {row['start_date']} — {row['end_date']}"
         if decision == "approved" else
         f"❌ <b>Otpusk rad etildi</b>\n👤 {row['person']}\n📅 {row['start_date']} — {row['end_date']}")
    )
    return {"ok": True, "decision": decision}


# ------------------------------------------------------------
#  TASHQARIDA — WiFi-geofence pilot davrida, shoots jadvalida qayd
#  etilmagan favqulodda tashqi ish kuni so'rovi (CEO tasdiqlashi bilan)
# ------------------------------------------------------------
def api_request_offsite(user, b):
    """Xodim — bugun (yoki ko'rsatilgan sanada) studiyaga kelmasdan
    tashqarida ishlaganini/ishlashini bildiradi, CEO tasdiqlashi kerak."""
    if user["name"] not in ATTENDANCE_USERS:
        return {"error": "Sizga tegishli emas"}, 403
    odate = (b.get("date") or uz_today().isoformat()).strip()
    try:
        datetime.date.fromisoformat(odate)
    except (ValueError, TypeError):
        return {"error": "Sana noto'g'ri"}, 400
    conn = get_db()
    ex = conn.execute(
        "SELECT id FROM offsite_requests WHERE person=? AND odate=? AND status IN ('pending','approved')",
        (user["name"], odate)).fetchone()
    if ex:
        conn.close()
        return {"error": "Bu sana uchun so'rov allaqachon yuborilgan"}, 400
    conn.execute(
        "INSERT INTO offsite_requests (person, odate, status, note, requested_at) VALUES (?,?,?,?,?)",
        (user["name"], odate, "pending", (b.get("note") or "").strip(), now_local()))
    log_audit(conn, user["name"], "tashqarida so'rovi", odate)
    conn.commit()
    conn.close()
    send_telegram(
        f"📍 <b>Tashqarida (sababli) so'rovi</b>\n👤 {user['name']}\n📅 {odate}\n"
        f"📝 {(b.get('note') or '—')}\n\nCEO tasdiqlashi kerak."
    )
    return {"ok": True, "date": odate}


def api_offsite_list(user):
    """CEO — barcha so'rovlar; xodim — faqat o'zinikini ko'radi."""
    conn = get_db()
    if user["role"] == "ceo":
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM offsite_requests ORDER BY requested_at DESC").fetchall()]
    else:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM offsite_requests WHERE person=? ORDER BY requested_at DESC", (user["name"],)).fetchall()]
    conn.close()
    return {"requests": rows}


def api_offsite_decide(user, b):
    """CEO — tashqarida so'rovini tasdiqlaydi/rad etadi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    rid = b.get("id")
    decision = (b.get("decision") or "").strip()
    if decision not in ("approved", "rejected"):
        return {"error": "decision noto'g'ri"}, 400
    conn = get_db()
    row = conn.execute("SELECT * FROM offsite_requests WHERE id=?", (rid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if row["status"] != "pending":
        conn.close()
        return {"error": "Bu so'rov allaqachon ko'rib chiqilgan"}, 400
    conn.execute(
        "UPDATE offsite_requests SET status=?, decided_at=?, decided_by=? WHERE id=?",
        (decision, now_local(), user["name"], rid))
    log_audit(conn, user["name"], "tashqarida so'rovi " + ("tasdiqlandi" if decision == "approved" else "rad etildi"),
              f"{row['person']} · {row['odate']}")
    conn.commit()
    conn.close()
    send_telegram(
        (f"✅ <b>Tashqarida so'rovi tasdiqlandi</b>\n👤 {row['person']}\n📅 {row['odate']}"
         if decision == "approved" else
         f"❌ <b>Tashqarida so'rovi rad etildi</b>\n👤 {row['person']}\n📅 {row['odate']}")
    )
    return {"ok": True, "decision": decision}


def api_brief_submit(user, b):
    """Xodim ertangi kun ish rejasini (kunlik brif) yozadi. BRIEF_DEADLINE
    (20:00)gacha yuborilmasa — ertaga kun yopilmaydi va Fiksa/Intizom kamayadi
    (_brief_missing_days). Yuborilgan matn CEOga shaxsiy Telegram xabari sifatida ham ketadi."""
    if user["name"] not in ATTENDANCE_USERS:
        return {"error": "Sizga tegishli emas"}, 403
    text = (b.get("text") or "").strip()
    if not text:
        return {"error": "Reja matnini yozing"}, 400
    tomorrow = (uz_today() + datetime.timedelta(days=1)).isoformat()
    conn = get_db()
    ex = conn.execute("SELECT id FROM daily_briefs WHERE person=? AND for_date=?",
                      (user["name"], tomorrow)).fetchone()
    now = now_local()
    if ex:
        conn.execute("UPDATE daily_briefs SET text=?, submitted_at=? WHERE id=?", (text, now, ex["id"]))
    else:
        conn.execute(
            "INSERT INTO daily_briefs (person, for_date, text, submitted_at, created_at) VALUES (?,?,?,?,?)",
            (user["name"], tomorrow, text, now, now))
    log_audit(conn, user["name"], "ertangi kun rejasini yozdi", tomorrow)
    conn.commit()
    ceo_chat = _get_ceo_chat_id(conn)
    conn.close()
    if ceo_chat:
        send_telegram(f"📋 <b>{user['name']}</b> — ertangi kun ({tomorrow}) rejasi:\n{text}", chat_id=ceo_chat)
    return {"ok": True, "forDate": tomorrow}


def api_brief_today(user):
    """Ertangi kun uchun o'zi yozgan rejani ko'rsatadi (yozganmi, matni, qachon)."""
    if user["name"] not in ATTENDANCE_USERS:
        return {"error": "Sizga tegishli emas"}, 403
    if user["name"] in BRIEF_EXEMPT:
        return {"forDate": None, "submitted": True, "exempt": True, "text": "", "submittedAt": None,
                "deadline": BRIEF_DEADLINE}
    tomorrow = (uz_today() + datetime.timedelta(days=1)).isoformat()
    conn = get_db()
    row = conn.execute("SELECT text, submitted_at FROM daily_briefs WHERE person=? AND for_date=?",
                       (user["name"], tomorrow)).fetchone()
    conn.close()
    return {"forDate": tomorrow, "submitted": bool(row),
            "text": (row["text"] if row else ""),
            "submittedAt": (row["submitted_at"] if row else None),
            "deadline": BRIEF_DEADLINE}


# ------------------------------------------------------------
#  VIRTUAL OFIS — kim hozir nima ish bilan band (3D sahifa: /ofis/)
#  Faqat ish turi va loyiha nomi beriladi: pul, kechikish, telefon, topshiriq matni CHIQMAYDI.
# ------------------------------------------------------------
OFIS_MIJOZ_MAQSAD = 30        # 2027 maqsad: Kadr Media'da 30 mijoz
_OFIS_KESH = {"ts": 0.0, "data": None, "yozuv": -1, "gacha": 0.0}
_OFIS_KIM = {}                # token -> (user, yozuv, vaqt): har 20 soniyalik so'rov bazani bezovta qilmasin
_OFIS_QULF = threading.Lock()
_OFIS_ENG_KOP = 600           # hech narsa yozilmasa ham shuncha soniyada bir yangilanadi
_OFIS_AI_TURI = ("ai_video", "ai_karusel")
_OFIS_OCHIQ = "(status IS NULL OR status<>'bekor_qilindi')"


OFIS_ONLAYN = {"Hakima": "Ssenarist", "Oygul": "Montajchi"}   # uydan ishlaydi: ofisda devordagi ekranda ko'rinadi (lavozim maosh jadvalida bo'lmasa shu olinadi)
OFIS_YOQ = ("Umid", "Muhammadyusuf")       # Dilshod 2026-12-25: hozir jamoada yo'q, ofisda ko'rsatilmaydi (maosh hisobiga tegilmagan)


def _ofis_xodimlar():
    """Ofisda ko'rinadigan jamoa: CEO, ketganlar va hozir yo'qlarsiz, online xodimlar bilan."""
    return [n for n in dict.fromkeys([*(k for k, c in SALARY.items() if c.get("title") != "CEO"), *OFIS_ONLAYN])
            if n not in LEFT_DATE and n not in FROZEN_USERS and n not in OFIS_YOQ]


def _ofis_lavozim(n):
    return SALARY[n]["title"] if n in SALARY else OFIS_ONLAYN[n]


def _ofis_vaqt(dt, now):
    """Muddatni qisqa yozadi. Muddati o'tgan bo'lsa hech narsa demaydi (ekranda ayblov bo'lmasin)."""
    if not dt or dt < now:
        return ""
    kun = (dt.date() - now.date()).days
    soat = dt.strftime("%H:%M")
    return (f"Bugun {soat} gacha" if kun == 0 else f"Ertaga {soat} gacha" if kun == 1
            else dt.strftime("%d.%m") + " gacha")


# Ofisdagi daraja (o'yin): montajchilarda dashboard lavozimining o'zi, qolganlarda asosiy ishi soniga qarab.
# (lavozimdagi so'z, birlik, bir daraja uchun nechta). Pulga ta'sir qilmaydi.
_OFIS_DARAJA = [("AI kreator", "video", RANK_STEP), ("SMM", "joylangan video", 100), ("Ssenarist", "ssenariy", 100),
                ("Sotuv", "yangi mijoz", 10), ("Studio", "bron", 50), ("strateg", "chiqqan video", 100),
                ("Operator", "syomka", 50), ("Montajchi", "video", RANK_STEP)]


def _ofis_darajalar(conn, bugun):
    """{ism: {d, foiz, qoldi, birlik}} va bugun darajasi oshganlar ro'yxati."""
    def soni(sql, args=()):
        return {r["kim"]: (r["n"] or 0, r["b"] or 0) for r in conn.execute(sql, args).fetchall() if r["kim"]}

    like = bugun + "%"
    ok = "status IN ('qabul_qilindi','joylandi')"
    ball = soni("SELECT editor AS kim, SUM(" + _RANK_POINTS_SQL + ") AS n, SUM(CASE WHEN approved_at LIKE ? THEN "
                + _RANK_POINTS_SQL + " ELSE 0 END) AS b FROM videos WHERE " + ok + " GROUP BY editor", (like,))
    dona = soni("SELECT editor AS kim, COUNT(*) AS n, SUM(CASE WHEN approved_at LIKE ? THEN 1 ELSE 0 END) AS b "
                "FROM videos WHERE " + ok + " GROUP BY editor", (like,))
    syomka = soni("SELECT operator AS kim, COUNT(*) AS n, SUM(CASE WHEN sdate=? THEN 1 ELSE 0 END) AS b "
                  f"FROM shoots WHERE sdate<=? AND {_OFIS_OCHIQ} GROUP BY operator", (bugun, bugun))
    for k, (n, b) in soni("SELECT operator AS kim, COUNT(*) AS n, SUM(CASE WHEN bdate=? THEN 1 ELSE 0 END) AS b "
                          f"FROM studio_bookings WHERE bdate<=? AND {_OFIS_OCHIQ} GROUP BY operator", (bugun, bugun)).items():
        e = syomka.get(k, (0, 0))
        syomka[k] = (e[0] + n, e[1] + b)
    hisob = {
        "joylangan video": soni("SELECT posted_by AS kim, COUNT(*) AS n, SUM(CASE WHEN posted_at LIKE ? THEN 1 ELSE 0 END) AS b "
                                "FROM videos WHERE status='joylandi' GROUP BY posted_by", (like,)),
        "ssenariy": soni("SELECT author AS kim, COUNT(*) AS n, SUM(CASE WHEN sdate=? THEN 1 ELSE 0 END) AS b "
                         f"FROM scenarist_scripts WHERE {_OFIS_OCHIQ} GROUP BY author", (bugun,)),
        "yangi mijoz": soni("SELECT assigned_to AS kim, COUNT(*) AS n, SUM(CASE WHEN CAST(updated_at AS TEXT) LIKE ? THEN 1 ELSE 0 END) AS b "
                            "FROM leads WHERE stage='mijoz' GROUP BY assigned_to", (like,)),
        "bron": soni("SELECT created_by AS kim, COUNT(*) AS n, SUM(CASE WHEN CAST(created_at AS TEXT) LIKE ? THEN 1 ELSE 0 END) AS b "
                     f"FROM studio_bookings WHERE {_OFIS_OCHIQ} GROUP BY created_by", (like,)),
        "chiqqan video": soni("SELECT p.responsible AS kim, COUNT(*) AS n, SUM(CASE WHEN v.posted_at LIKE ? THEN 1 ELSE 0 END) AS b "
                              "FROM videos v JOIN projects p ON p.name=v.project WHERE v.status='joylandi' GROUP BY p.responsible", (like,)),
        "syomka": syomka}
    natija, oshgan = {}, []
    for ism in _ofis_xodimlar():
        lavozim = _ofis_lavozim(ism)
        mos = [q for q in _OFIS_DARAJA if q[0] in lavozim]
        _, birlik, qadam = min(mos, key=lambda q: lavozim.index(q[0])) if mos else ("", "syomka", 50)
        if birlik == "video":
            ai = lavozim.startswith("AI")   # AI kreator ishlari lavozim balliga kirmaydi, shuning uchun dona sanaladi
            n, b = (dona if ai else ball).get(ism, (0, 0))
            n = n if ai else eff_count(ism, n)
        else:
            n, b = hisob[birlik].get(ism, (0, 0))
        n, b = int(n), int(b)
        d = min(n // qadam, len(RANKS) - 1)
        oxirgi = d == len(RANKS) - 1
        natija[ism] = {"d": d, "foiz": 100 if oxirgi else round((n - d * qadam) / qadam * 100),
                       "qoldi": 0 if oxirgi else (d + 1) * qadam - n, "birlik": birlik}
        if d > min((n - b) // qadam, len(RANKS) - 1):
            oshgan.append({"ism": ism, "d": d})
    return natija, oshgan


def _ofis_kun(conn, now, bugungi_syomka, oshgan):
    """Kun yakuni videosi uchun qisqa hisob: faqat sonlar va ismlar."""
    bugun, ertaga = now.date().isoformat(), (now.date() + datetime.timedelta(days=1)).isoformat()
    like = bugun + "%"

    def rows(sql, args=()):
        return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def bitta(sql, args=()):
        return conn.execute(sql, args).fetchone()["n"] or 0

    qabul = rows("SELECT editor FROM videos WHERE status IN ('qabul_qilindi','joylandi') AND approved_at LIKE ? ORDER BY approved_at", (like,))
    joy = rows("SELECT posted_by, COUNT(*) AS n FROM videos WHERE status='joylandi' AND posted_at LIKE ? GROUP BY posted_by ORDER BY n DESC", (like,))
    s = rows(f"SELECT operator, room FROM shoots WHERE sdate=? AND {_OFIS_OCHIQ} ORDER BY start_time DESC", (bugun,)) or rows(
        f"SELECT operator, room FROM studio_bookings WHERE bdate=? AND {_OFIS_OCHIQ} ORDER BY start_time DESC", (bugun,))
    eski = {r["client"] for r in rows("SELECT DISTINCT client FROM projects WHERE CAST(created_at AS TEXT) NOT LIKE ?", (like,))}
    yangi = {r["client"] for r in rows("SELECT DISTINCT client FROM projects WHERE CAST(created_at AS TEXT) LIKE ? AND COALESCE(frozen,0)=0", (like,))}
    return {"qabul": len(qabul), "kim": list(dict.fromkeys(r["editor"] for r in qabul if r["editor"] in _ofis_xodimlar())),
            "syomka": bugungi_syomka, "xona": ((s[0]["room"] if s else "") or "").capitalize(), "operator": (s[0]["operator"] if s else "") or "",
            "joylandi": sum(r["n"] for r in joy), "smm": (joy[0]["posted_by"] if joy else "") or "",
            "ssenariy": bitta(f"SELECT COUNT(*) AS n FROM scenarist_scripts WHERE sdate=? AND {_OFIS_OCHIQ}", (bugun,)),
            "yangiMijoz": len({c for c in yangi if c} - eski), "daraja": oshgan,
            "ertaga": bitta(f"SELECT COUNT(*) AS n FROM shoots WHERE sdate=? AND {_OFIS_OCHIQ}", (ertaga,))
            + bitta(f"SELECT COUNT(*) AS n FROM studio_bookings WHERE bdate=? AND {_OFIS_OCHIQ}", (ertaga,))}


def _ofis_hisobla(conn, now):
    bugun, soat = now.date().isoformat(), now.strftime("%H:%M")

    def rows(sql, args=()):
        return [dict(r) for r in conn.execute(sql, args).fetchall()]

    yoq = {r["person"]: "Ta'tilda" for r in rows(
        "SELECT person FROM otpusk_requests WHERE status='approved' AND start_date<=? AND end_date>=?", (bugun, bugun))}
    for r in rows("SELECT person FROM offsite_requests WHERE status='approved' AND odate=?", (bugun,)):
        if r["person"] not in OFIS_ONLAYN:   # online xodim doim ofisdan tashqarida
            yoq.setdefault(r["person"], "Ofisdan tashqarida")

    syomka, bugungi_syomka = {}, 0
    for sql in (f"SELECT operator, start_time, end_time, room, project AS nom FROM shoots WHERE sdate=? AND {_OFIS_OCHIQ}",
                f"SELECT operator, start_time, end_time, room, '' AS nom FROM studio_bookings WHERE bdate=? AND {_OFIS_OCHIQ}"):
        for r in rows(sql, (bugun,)):
            bugungi_syomka += 1
            a, b = (r["start_time"] or "")[:5], (r["end_time"] or "")[:5]
            if r["operator"] and a and b and a <= soat < b:
                syomka[r["operator"]] = {"ish": "syomka", "loyiha": r["nom"] or "Studiya broni",
                                         "muddat": f"{b} gacha", "xona": (r["room"] or "").capitalize()}

    videolar = rows("SELECT id, title, project, editor, status, vtype, due_at, assigned_at, created_at "
                    "FROM videos WHERE status IN ('biriktirildi','qaytarildi','montaj_qilindi','sifat_ok','qabul_qilindi')")
    navbat = {}
    for v in videolar:
        if v["status"] in ("biriktirildi", "qaytarildi"):
            v["dl"] = _video_deadline_dt(v)
            navbat.setdefault(v["editor"], []).append(v)
    sifat = sum(1 for v in videolar if v["status"] == "montaj_qilindi")
    tasdiq = sum(1 for v in videolar if v["status"] == "sifat_ok")
    joylash = sum(1 for v in videolar if v["status"] == "qabul_qilindi")

    ssen = {}
    for r in rows("SELECT author, title, project FROM scripts WHERE status IN ('yozilmoqda','qaytarildi') ORDER BY id"):
        ssen.setdefault(r["author"], []).append(r)
    ssen_soni = sum(len(x) for x in ssen.values())
    loyihalar = rows("SELECT name, client, responsible, ssenarist, deadline, plan, done_ssenariy, done_joylash "
                     "FROM projects WHERE COALESCE(frozen,0)=0 ORDER BY deadline")
    lid = {}
    for r in rows("SELECT assigned_to, COUNT(*) AS n FROM leads WHERE stage NOT IN ('mijoz','rad') GROUP BY assigned_to"):
        lid[r["assigned_to"]] = r["n"]
    topshiriq = {r["assignee"]: r["n"] for r in rows(
        "SELECT assignee, COUNT(*) AS n FROM assigned_tasks WHERE tdate=? AND COALESCE(done,0)=0 GROUP BY assignee", (bugun,))}

    uzoq = datetime.datetime.max

    def montaj(n, ai):
        l = [v for v in navbat.get(n, []) if (v["vtype"] in _OFIS_AI_TURI) == ai]
        if not l:
            return None
        v = min(l, key=lambda x: x["dl"] or uzoq)
        nom = v["project"] or v["title"] or "Video"
        return {"ish": "ai" if ai else "montaj", "loyiha": nom + (f", yana {len(l) - 1} ta" if len(l) > 1 else ""),
                "muddat": _ofis_vaqt(v["dl"], now) or f"Navbatda {len(l)} ta video"}

    def ssenariy(n):
        l = ssen.get(n)
        if l:
            return {"ish": "ssenariy", "loyiha": l[0]["project"] or l[0]["title"], "muddat": f"Yozilmoqda: {len(l)} ta"}
        for p in loyihalar:
            if p["ssenarist"] == n and (p["done_ssenariy"] or 0) < (p["plan"] or 0):
                return {"ish": "ssenariy", "loyiha": p["name"], "muddat": f"{p['done_ssenariy'] or 0} / {p['plan']} tayyor"}

    def smm(n):
        if joylash and "SMM" in _ofis_lavozim(n):
            return {"ish": "smm", "loyiha": f"{joylash} ta video joylashga tayyor", "muddat": "Bugun"}

    def sotuv(n):
        if n in CRM_USERS and lid.get(n):
            return {"ish": "sotuv", "loyiha": f"{lid[n]} ta lid bilan aloqa", "muddat": "Bugun"}

    def nazorat(n):
        if n == QC_APPROVER and sifat:
            return {"ish": "reja", "loyiha": f"Sifat nazorati, {sifat} ta video", "muddat": "Bugun"}

    def reja(n):
        l = [p for p in loyihalar if p["responsible"] == n and (p["done_joylash"] or 0) < (p["plan"] or 0)]
        if l:
            return {"ish": "reja", "loyiha": l[0]["name"], "muddat": f"{l[0]['done_joylash'] or 0} / {l[0]['plan']} video chiqdi"}
        if topshiriq.get(n):
            return {"ish": "reja", "loyiha": "Kun topshiriqlari", "muddat": f"Bugun {topshiriq[n]} ta"}

    tartib = [("AI kreator", lambda n: montaj(n, True)), ("SMM", smm), ("Ssenarist", ssenariy), ("Sotuv", sotuv),
              ("sifat", nazorat), ("Montajchi", lambda n: montaj(n, False)), ("ai", lambda n: montaj(n, True)), ("reja", reja)]
    xodimlar = []
    for n in _ofis_xodimlar():
        if n in yoq and n not in syomka:
            xodimlar.append({"ism": n, "yoq": yoq[n]})
            continue
        lavozim = _ofis_lavozim(n)
        # avval lavozimidagi asosiy ishi, keyin qolganlari
        asosiy = sorted((t for t in tartib if t[0] in lavozim), key=lambda t: lavozim.index(t[0]))
        ish = syomka.get(n)
        for _, f in asosiy + [t for t in tartib if t not in asosiy]:
            ish = ish or f(n)
        xodimlar.append({"ism": n, **(ish or {"ish": "dam", "loyiha": "Hozir topshiriq yo'q", "muddat": "Yangi ish kutmoqda"})})

    yaqinda = (now - datetime.timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
    voqealar = [{"id": f"v{r['id']}-{r['approved_at']}", "ism": r["editor"], "matn": f"{r['editor']}: {r['project'] or r['title']} videosi qabul qilindi"}
                for r in rows("SELECT id, editor, title, project, approved_at FROM videos "
                              "WHERE status IN ('qabul_qilindi','joylandi') AND approved_at>=? ORDER BY approved_at", (yaqinda,))
                if r["editor"] in _ofis_xodimlar()]
    montajda = sum(len(x) for x in navbat.values())
    darajalar, oshgan = _ofis_darajalar(conn, bugun)
    for x in xodimlar:
        x["daraja"] = darajalar[x["ism"]]
    return {"xodimlar": xodimlar, "voqealar": voqealar,
            "mijoz": {"soni": len({p["client"] for p in loyihalar if p["client"]}), "maqsad": OFIS_MIJOZ_MAQSAD},
            "bosqich": [ssen_soni, bugungi_syomka, montajda, sifat + tasdiq, joylash],
            "kun": _ofis_kun(conn, now, bugungi_syomka, oshgan), "kor": _ofis_kor(conn), "vaqt": soat}


_OFIS_SOCH = ("qisqa", "jingalak", "uzun", "dum", "turmak", "romol", "kepka")


def _ofis_kor(conn):
    """Xodimlar tanlagan qahramon ko'rinishi: {ism: {soch, kiyim, ...}}."""
    row = conn.execute("SELECT svalue FROM settings WHERE skey='ofis_kor'").fetchone()
    try:
        return json.loads(row["svalue"]) if row else {}
    except ValueError:
        return {}


def api_ofis_kor(user, b):
    """Qahramon ko'rinishini saqlaydi. Har kim faqat o'zinikini, CEO hammanikini o'zgartiradi."""
    ism, k = b.get("ism") or "", b.get("kor") or {}
    if ism not in _ofis_xodimlar() or not isinstance(k, dict):
        return {"error": "Bunday xodim yo'q"}, 400
    if user["role"] != "ceo" and user["name"] != ism:
        return {"error": "Faqat o'z qahramoningizni o'zgartira olasiz"}, 403
    if k.get("soch") not in _OFIS_SOCH or not re.fullmatch(r"#[0-9a-fA-F]{6}", str(k.get("kiyim") or "")):
        return {"error": "Ko'rinish noto'g'ri"}, 400
    toza = {"soch": k["soch"], "kiyim": k["kiyim"], **{x: 1 if k.get(x) else 0 for x in ("soqol", "kozoynak", "quloqchin")}}
    conn = get_db()
    try:
        hammasi = _ofis_kor(conn)
        hammasi[ism] = toza
        conn.execute("DELETE FROM settings WHERE skey='ofis_kor'")
        conn.execute("INSERT INTO settings (skey, svalue) VALUES (?,?)", ("ofis_kor", json.dumps(hammasi, ensure_ascii=False)))
        conn.commit()
    finally:
        conn.close()
    _OFIS_KESH["data"] = None
    return {"ok": True}, 200


def _ofis_keyingi(conn, now):
    """Keyingi syomka/bron boshlanishi yoki tugashigacha (yoki yarim tungacha) necha soniya qolgani."""
    bugun, soat = now.date().isoformat(), now.strftime("%H:%M")
    vaqtlar = ["23:59"]
    for sql in (f"SELECT start_time, end_time FROM shoots WHERE sdate=? AND {_OFIS_OCHIQ}",
                f"SELECT start_time, end_time FROM studio_bookings WHERE bdate=? AND {_OFIS_OCHIQ}"):
        for r in conn.execute(sql, (bugun,)).fetchall():
            vaqtlar += [t[:5] for t in (r["start_time"], r["end_time"]) if t and re.fullmatch(r"\d\d:\d\d", t[:5])]
    qolgan = [t for t in vaqtlar if t > soat]
    if not qolgan:
        return 60
    h, m = map(int, min(qolgan).split(":"))
    return max(1, (h * 60 + m) * 60 - (now.hour * 3600 + now.minute * 60 + now.second) + 1)


def _ofis_user(token):
    """Sessiyani bazadan faqat biror narsa yozilgan bo'lsa (yoki 10 daqiqada bir) qayta tekshiradi."""
    k = _OFIS_KIM.get(token)
    if k and k[1] == YOZUV["n"] and time.time() - k[2] < _OFIS_ENG_KOP:
        return k[0]
    n = YOZUV["n"]
    user = user_from_token(token)
    if len(_OFIS_KIM) > 200:
        _OFIS_KIM.clear()
    if user:
        _OFIS_KIM[token] = (user, n, time.time())
    else:
        _OFIS_KIM.pop(token, None)
    return user


def api_ofis(user):
    """Umumiy kesh: butun jamoa va televizor kun bo'yi ochiq tursa ham baza faqat biror narsa
    yozilganda (15 soniyada ko'pi bilan bir marta), syomka boshlanib-tugaganda yoki 10 daqiqada bir so'raladi."""
    if user["role"] == "client":
        return {"error": "Ruxsat yo'q"}, 403
    with _OFIS_QULF:
        hozir, k = time.time(), _OFIS_KESH
        if not k["data"] or hozir >= k["gacha"] or (k["yozuv"] != YOZUV["n"] and hozir - k["ts"] > 15):
            n, now = YOZUV["n"], uz_now().replace(tzinfo=None)
            conn = get_db()
            try:
                data = _ofis_hisobla(conn, now)
                k.update(data=data, ts=hozir, yozuv=n, gacha=hozir + min(_OFIS_ENG_KOP, _ofis_keyingi(conn, now)))
            finally:
                conn.close()
        data = k["data"]
    return {**data, "men": user["name"], "ceo": user["role"] == "ceo"}, 200


# ------------------------------------------------------------
#  OYLIK ARXIV (payroll + moliya snapshot — "muzlatish")
# ------------------------------------------------------------
def _month_snapshot(conn, ym, actor):
    """Berilgan oyning to'liq moliyaviy holatini yig'adi (arxiv uchun)."""
    rate = get_usd_rate()
    salaries, payroll_total = [], 0
    for n in SALARY:
        s = compute_salary(conn, n, rate, ym=ym)
        if s:
            payroll_total += s["total"]
            salaries.append({"name": n, "title": s.get("title", ""), "total": s["total"],
                             "paid": s["paid"], "remaining": s["remaining"]})
    # SALARY'da yo'q dona-hisobdagi montajchilar (Oygul, Muhammadyusuf, Murod...) —
    # ular ham maosh oladi, arxivda va payroll'da ko'rinishi kerak.
    for n, earned, paid, es in _piece_rate_payroll(conn, ym):
        payroll_total += earned
        salaries.append({"name": n, "title": "Montajchi (dona-hisobda)", "total": earned,
                         "paid": paid, "remaining": es["remaining"]})
    media_income = conn.execute("SELECT COALESCE(SUM(monthly_fee),0) AS s FROM projects WHERE monthly_fee>0 AND COALESCE(frozen,0)=0").fetchone()["s"] or 0
    like = ym + "%"
    # Ssenariy — mijozdan ALOHIDA olingan to'lovlar (loyiha oylik puliga kirmagan holatlar)
    script_income = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS s FROM income_ledger WHERE source_type='script' AND pdate LIKE ?",
        (like,)).fetchone()["s"] or 0
    active = [dict(r) for r in conn.execute(
        "SELECT amount, paid_amount, operator_pay FROM studio_bookings "
        "WHERE bdate LIKE ? AND (status IS NULL OR status<>'bekor_qilindi')", (like,)).fetchall()]
    st_total = sum(r["amount"] or 0 for r in active)
    st_op = sum(r.get("operator_pay") or 0 for r in active)
    st_paid = sum(r.get("paid_amount") or 0 for r in active)
    st_exp = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM studio_expenses WHERE edate LIKE ?", (like,)).fetchone()["s"] or 0
    st_net = st_total - st_op - st_exp
    ss = _shoot_stats(conn, ym)
    return {
        "ym": ym, "rate": rate, "salaries": salaries, "payrollTotal": payroll_total,
        "mediaIncome": media_income, "scriptIncome": script_income,
        "studio": {"total": st_total, "operatorPay": st_op, "expenses": st_exp,
                   "net": st_net, "paid": st_paid, "debt": max(st_total - st_paid, 0)},
        # Kompaniya sof foyda = jami kirim (media + studio + ssenariy) − payroll − studio xarajat.
        # Operator/ssenarist puli payroll ICHIDA (_op_earn/_scenarist_earn) — shuning uchun
        # studio net'dan qayta ayirilmaydi (2 marta emas).
        "companyNet": media_income + st_total + script_income - payroll_total - st_exp,
        "shoots": {"totalHours": ss["totalHours"], "studioHours": ss["studioHours"],
                   "mediaHours": ss["mediaHours"], "count": ss["count"], "byOperator": ss["byOperator"]},
        "generatedAt": now_local(), "by": actor,
    }


def api_archive_month(user, b=None):
    """CEO — oyni arxivlaydi (muzlatadi). Qayta bosilsa yangilanadi.
    b['ym'] berilsa — o'sha (o'tgan) oy arxivlanadi (masalan oy o'tib ketgach
    unutilgan bo'lsa); berilmasa — joriy oy (odatdagi tugma bosilishi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    ym = ((b or {}).get("ym") or "").strip() or uz_now().strftime("%Y-%m")
    conn = get_db()
    snap = _month_snapshot(conn, ym, user["name"])
    data = json.dumps(snap, ensure_ascii=False)
    ex = conn.execute("SELECT ym FROM monthly_archive WHERE ym=?", (ym,)).fetchone()
    if ex:
        conn.execute("UPDATE monthly_archive SET data=?, net=?, created_by=?, created_at=? WHERE ym=?",
                     (data, snap["companyNet"], user["name"], now_local(), ym))
    else:
        conn.execute("INSERT INTO monthly_archive (ym, data, net, created_by, created_at) VALUES (?,?,?,?,?)",
                     (ym, data, snap["companyNet"], user["name"], now_local()))
    log_audit(conn, user["name"], "oy arxivlandi (muzlatildi)", ym)
    conn.commit()
    conn.close()
    return {"ok": True, "ym": ym, "snapshot": snap}


def api_archives(user):
    """CEO — muzlatilgan oylar ro'yxati + joriy oy (jonli) ko'rinishi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT ym, net, created_by, created_at FROM monthly_archive ORDER BY ym DESC").fetchall()]
    cur_ym = uz_now().strftime("%Y-%m")
    prev_ym = (uz_today().replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    preview = _month_snapshot(conn, cur_ym, user["name"])
    conn.close()
    return {
        "prevYm": prev_ym,
        "prevArchived": any(r["ym"] == prev_ym for r in rows),
        "archived": [{"ym": r["ym"], "net": r["net"], "by": r["created_by"], "at": r["created_at"]} for r in rows],
        "current": preview,
        "currentArchived": any(r["ym"] == cur_ym for r in rows),
    }


def api_archive_get(user, ym):
    """CEO — muzlatilgan oyning to'liq snapshot'i."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT data FROM monthly_archive WHERE ym=?", (ym,)).fetchone()
    conn.close()
    if not row:
        return {"error": "Topilmadi"}, 404
    return json.loads(row["data"])


# ------------------------------------------------------------
#  XAYRIYA FONDI (Media+Studio sof foydasidan 5%) — Dilshod+Gulmira
# ------------------------------------------------------------
CHARITY_PCT = 0.05
CHARITY_USERS = ("Dilshod Khamraev", "Gulmira")


def is_charity_user(user):
    return bool(user) and user["name"] in CHARITY_USERS


def api_charity(user):
    conn = get_db()
    contrib = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM charity_ledger WHERE kind='contribution'").fetchone()["s"] or 0
    withdraw = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM charity_ledger WHERE kind='withdrawal'").fetchone()["s"] or 0
    ledger = [dict(r) for r in conn.execute("SELECT * FROM charity_ledger ORDER BY id DESC LIMIT 50").fetchall()]

    # Gulmira — faqat umumiy xayriya fondi (Media daromadi/foyda ko'rinmaydi)
    if user["role"] != "ceo":
        conn.close()
        return {"limited": True, "isCeo": False, "pct": int(CHARITY_PCT * 100),
                "balance": contrib - withdraw, "contributed": contrib, "withdrawn": withdraw,
                "ledger": ledger}

    # CEO (Dilshod) — to'liq hisob-kitob
    rate = get_usd_rate()
    projects = [dict(r) for r in conn.execute("SELECT name, monthly_fee FROM projects WHERE monthly_fee>0 AND COALESCE(frozen,0)=0 ORDER BY monthly_fee DESC").fetchall()]
    media_income = sum(p["monthly_fee"] or 0 for p in projects)
    studio_income = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM studio_bookings WHERE (status IS NULL OR status<>'bekor_qilindi')").fetchone()["s"] or 0
    studio_exp = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM studio_expenses").fetchone()["s"] or 0
    payroll = 0
    for n in SALARY:
        s = compute_salary(conn, n, rate)
        if s:
            payroll += s["total"]
    payroll += sum(e for _n, e, _p, _s in _piece_rate_payroll(conn))
    conn.close()
    total_income = media_income + studio_income
    total_expense = payroll + studio_exp
    profit = total_income - total_expense
    return {
        "isCeo": True, "limited": False,
        "mediaIncome": media_income, "studioIncome": studio_income, "totalIncome": total_income,
        "payroll": payroll, "studioExpenses": studio_exp, "totalExpense": total_expense,
        "profit": profit, "pct": int(CHARITY_PCT * 100),
        "charityShare": int(round(max(profit, 0) * CHARITY_PCT)),
        "balance": contrib - withdraw, "contributed": contrib, "withdrawn": withdraw,
        "ledger": ledger, "projectIncome": [{"name": p["name"], "fee": p["monthly_fee"]} for p in projects],
    }


def api_charity_add(user, b):
    kind = "withdrawal" if b.get("kind") == "withdrawal" else "contribution"
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    if amount <= 0:
        return {"error": "Summani kiriting"}
    conn = get_db()
    conn.execute(
        "INSERT INTO charity_ledger (kind, amount, note, cdate, created_by) VALUES (?,?,?,?,?)",
        (kind, amount, b.get("note") or "", uz_today().isoformat(), user["name"]),
    )
    log_audit(conn, user["name"], "xayriya " + ("berdi" if kind == "withdrawal" else "qo'shdi"), f"{amount} so'm")
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  SAFARI KASHELYOK (faqat CEO) — sayohat uchun alohida yig'iladigan pul
# ------------------------------------------------------------
SAFARI_WALLET_CATEGORY = "CEO kashelyok"   # Kassada oddiy xarajat kabi ko'rinadigan nom (maqsad ochilmaydi)


def _wallet_totals(conn):
    dep = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM safari_wallet WHERE kind='in'").fetchone()["s"] or 0
    out = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM safari_wallet WHERE kind='out'").fetchone()["s"] or 0
    return dep, out


def api_safari_wallet(user):
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    dep, out = _wallet_totals(conn)
    ledger = [dict(r) for r in conn.execute("SELECT * FROM safari_wallet ORDER BY id DESC LIMIT 200").fetchall()]
    conn.close()
    return {"balance": dep - out, "deposited": dep, "spent": out, "ledger": ledger, "today": uz_today().isoformat()}


def api_safari_wallet_add(user, b):
    """kind='in' — kashelyokka pul surish: Kassada oddiy xarajat (kategoriya 'CEO kashelyok') bo'lib yoziladi,
    xayriya hisobiga ta'sir qilmaydi. kind='out' — kashelyokdan sarflash/olish (qo'shimcha xarajat yozilmaydi,
    chunki pul kashelyokka o'tganda allaqachon xarajat bo'lgan)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    kind = "out" if b.get("kind") == "out" else "in"
    try:
        amount = int(b.get("amount") or 0)
    except (ValueError, TypeError):
        amount = 0
    if amount <= 0:
        return {"error": "Summani kiriting"}, 400
    wdate = (b.get("date") or uz_today().isoformat()).strip()
    try:
        datetime.date.fromisoformat(wdate)
    except ValueError:
        return {"error": "Sana noto'g'ri"}, 400
    note = (b.get("note") or "").strip()
    conn = get_db()
    dep, out = _wallet_totals(conn)
    if kind == "out" and amount > dep - out:
        conn.close()
        return {"error": f"Kashelyokda yetarli pul yo'q (balans {dep - out:,} so'm)".replace(",", " ")}, 400
    ce_id = None
    if kind == "in":
        sql = ("INSERT INTO cash_expense (edate, amount, category, paid_to, method, paid_by, note, img, ai_amount, ai_note, created_by, created_at) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)")
        params = (wdate, amount, SAFARI_WALLET_CATEGORY, "", "naqt", user["name"], note or "kashelyokka surildi",
                  None, None, "", user["name"], now_local())
        if IS_PG:
            ce_id = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
        else:
            ce_id = conn.execute(sql, params).lastrowid
        _flag_stale_close(conn, wdate)
    wsql = "INSERT INTO safari_wallet (kind, amount, wdate, note, cash_expense_id, created_by, created_at) VALUES (?,?,?,?,?,?,?)"
    wparams = (kind, amount, wdate, note, ce_id, user["name"], now_local())
    if IS_PG:
        wid = conn.execute(wsql + " RETURNING id", wparams).fetchone()["id"]
    else:
        wid = conn.execute(wsql, wparams).lastrowid
    log_audit(conn, user["name"], "safari kashelyok: " + ("qo'shdi" if kind == "in" else "sarfladi"), f"{amount} so'm · {note}")
    conn.commit()
    conn.close()
    return {"ok": True, "id": wid}


def api_safari_wallet_delete(user, wid):
    """Xato yozuvni o'chiradi (kirim bo'lsa Kassadagi bog'langan xarajat ham o'chadi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    conn = get_db()
    row = conn.execute("SELECT * FROM safari_wallet WHERE id=?", (wid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if row["kind"] == "in":
        dep, out = _wallet_totals(conn)
        if (dep - row["amount"]) < out:
            conn.close()
            return {"error": "Bu kirimni o'chirib bo'lmaydi: undan keyin sarflangan pul bor (avval sarfni o'chiring)"}, 400
        if row["cash_expense_id"]:
            ce = conn.execute("SELECT edate FROM cash_expense WHERE id=?", (row["cash_expense_id"],)).fetchone()
            conn.execute("DELETE FROM cash_expense WHERE id=?", (row["cash_expense_id"],))
            if ce:
                _flag_stale_close(conn, ce["edate"])
    conn.execute("DELETE FROM safari_wallet WHERE id=?", (wid,))
    log_audit(conn, user["name"], "safari kashelyok yozuvi o'chirildi", f"#{wid} {row['kind']} {row['amount']} so'm")
    conn.commit()
    conn.close()
    return {"ok": True}


# ------------------------------------------------------------
#  OYLIK STATISTIKA (har oy noldan; o'tgan oylar faqat ko'rish)
# ------------------------------------------------------------
def _shoot_stats(conn, ym):
    """Berilgan oydagi barcha syomkalar (Kadr Studio bronlari + Kadr Media syomkalari):
    jami soat, kim, qaysi vaqtда, qaysi xonada."""
    like = ym + "%"
    sb = [dict(r) for r in conn.execute(
        "SELECT * FROM studio_bookings WHERE bdate LIKE ? AND (status IS NULL OR status<>'bekor_qilindi')",
        (like,)).fetchall()]
    sh = [dict(r) for r in conn.execute(
        "SELECT * FROM shoots WHERE sdate LIKE ? AND (status IS NULL OR status<>'bekor_qilindi')",
        (like,)).fetchall()]
    items, by_op = [], {}
    studio_h = media_h = 0.0
    for b in sb:
        h = b.get("hours") or _calc_hours(b.get("start_time"), b.get("end_time"))
        op = b.get("operator") or "—"
        studio_h += h
        e = by_op.setdefault(op, {"hours": 0.0, "count": 0}); e["hours"] += h; e["count"] += 1
        items.append({"source": "studio", "date": b.get("bdate"), "start": (b.get("start_time") or "")[:5],
                      "end": (b.get("end_time") or "")[:5], "hours": round(h, 1), "operator": op,
                      "room": b.get("room") or "", "who": b.get("client_name") or "",
                      "shoot_type": b.get("shoot_type")})
    for s in sh:
        h = _calc_hours(s.get("start_time"), s.get("end_time")) if s.get("start_time") else 0
        op = s.get("operator") or "—"
        media_h += h
        e = by_op.setdefault(op, {"hours": 0.0, "count": 0}); e["hours"] += h; e["count"] += 1
        items.append({"source": "media", "date": s.get("sdate"), "start": (s.get("start_time") or "")[:5],
                      "end": (s.get("end_time") or "")[:5], "hours": round(h, 1), "operator": op,
                      "room": "", "who": s.get("project") or "", "shoot_type": s.get("shoot_type")})
    items.sort(key=lambda x: ((x["date"] or ""), (x["start"] or "")))
    return {
        "month": ym,
        "totalHours": round(studio_h + media_h, 1),
        "studioHours": round(studio_h, 1),
        "mediaHours": round(media_h, 1),
        "count": len(items),
        "byOperator": sorted([{"name": k, "hours": round(v["hours"], 1), "count": v["count"]}
                              for k, v in by_op.items()], key=lambda x: -x["hours"]),
        "items": items,
    }


def api_shoot_stats(user, ym):
    """Syomka statistikasi (soat/vaqt/kim/xona) — CEO/koordinator/rahbar. Har oy uchun."""
    if user["role"] not in APPROVER_ROLES:
        return {"error": "Ruxsat yo'q"}, 403
    cur = uz_now().strftime("%Y-%m")
    if not ym or len(ym) != 7:
        ym = cur
    if ym > cur:
        ym = cur
    conn = get_db()
    res = _shoot_stats(conn, ym)
    conn.close()
    res["current"] = cur
    res["isPast"] = ym < cur
    res["rooms"] = STUDIO_ROOMS
    res["shootTypes"] = SHOOT_TYPES
    return res


def api_month_stats(user, ym):
    """Berilgan oy (YYYY-MM) uchun statistika. O'tgan oylar faqat ko'rish uchun."""
    cur = uz_now().strftime("%Y-%m")
    if not ym or len(ym) != 7:
        ym = cur
    if ym > cur:
        ym = cur  # kelajak oy ko'rsatilmaydi
    like = ym + "%"
    conn = get_db()

    def cnt(sql, params):
        return conn.execute(sql, params).fetchone()["n"] or 0

    # Umumiy (loyihalar bo'yicha bosqichlar) — shu oyda
    totals = {
        "ssenariy": cnt("SELECT COUNT(*) AS n FROM scenarist_scripts WHERE (status IS NULL OR status<>'bekor_qilindi') AND sdate LIKE ?", (like,)),
        "syomka": cnt("SELECT COUNT(*) AS n FROM shoots WHERE (status IS NULL OR status<>'bekor_qilindi') AND sdate LIKE ?", (like,)),
        "montaj": cnt("SELECT COUNT(*) AS n FROM videos WHERE montaj_at LIKE ?", (like,)),
        "tasdiq": cnt("SELECT COUNT(*) AS n FROM videos WHERE approved_at LIKE ? AND status IN ('qabul_qilindi','joylandi')", (like,)),
        "joylash": cnt("SELECT COUNT(*) AS n FROM videos WHERE posted_at LIKE ? AND status='joylandi'", (like,)),
    }

    # Jamoa (kimga tegishli bo'lsa) — shu oyda
    scenarists = [{"name": nm,
                   "count": cnt("SELECT COUNT(*) AS n FROM scenarist_scripts WHERE author=? AND (status IS NULL OR status<>'bekor_qilindi') AND sdate LIKE ?", (nm, like))}
                  for nm in SCENARIST_PAY]
    operators = [{"name": nm,
                  "count": cnt("SELECT COUNT(*) AS n FROM shoots WHERE operator=? AND (status IS NULL OR status<>'bekor_qilindi') AND sdate LIKE ?", (nm, like))
                            + cnt("SELECT COUNT(*) AS n FROM studio_bookings WHERE operator=? AND (status IS NULL OR status<>'bekor_qilindi') AND bdate LIKE ?", (nm, like))}
                 for nm in STUDIO_OPERATORS]
    _mw, _mp = _montajchi_where()
    ed_rows = conn.execute("SELECT name FROM users WHERE " + _mw + " ORDER BY name", _mp).fetchall()
    editors = [{"name": e["name"],
                "count": cnt("SELECT COUNT(*) AS n FROM videos WHERE editor=? AND approved_at LIKE ? AND status IN ('qabul_qilindi','joylandi')", (e["name"], like))}
               for e in ed_rows]
    conn.close()
    return {
        "month": ym, "current": cur, "isPast": ym < cur,
        "totals": totals,
        "scenarists": scenarists, "operators": operators, "editors": editors,
    }


def api_leaderboard(user):
    """Reyting + trend: montajchilar/ssenaristlar/operatorlar shu oy bo'yicha
    reytingi + oxirgi 6 oy jamoaviy trend (qabul qilingan / joylangan videolar)."""
    conn = get_db()
    cur = uz_now()
    ym = cur.strftime("%Y-%m")
    like = ym + "%"

    def cnt(sql, params):
        return conn.execute(sql, params).fetchone()["n"] or 0

    allc = _editor_accepted_counts(conn)   # haqiqiy dona (jami)
    pts = _editor_rank_points(conn)        # lavozim ballari (podcast=3)
    _mw, _mp = _montajchi_where()
    ed_rows = conn.execute("SELECT name FROM users WHERE " + _mw + " ORDER BY name", _mp).fetchall()
    montaj = []
    for e in ed_rows:
        nm = e["name"]
        mo = cnt("SELECT COUNT(*) AS n FROM videos WHERE editor=? AND approved_at LIKE ? "
                 "AND status IN ('qabul_qilindi','joylandi')", (nm, like))
        ri = rank_info(eff_count(nm, pts.get(nm, 0)))
        montaj.append({"name": nm, "month": mo, "allTime": allc.get(nm, 0),
                       "rankLabel": ri["rank_label"], "rankIcon": ri["rank_icon"]})
    montaj.sort(key=lambda x: (-x["month"], -x["allTime"]))

    scen = [{"name": nm,
             "month": cnt("SELECT COUNT(*) AS n FROM scenarist_scripts WHERE author=? "
                          "AND (status IS NULL OR status<>'bekor_qilindi') AND sdate LIKE ?", (nm, like))}
            for nm in SCENARIST_PAY]
    scen.sort(key=lambda x: -x["month"])

    ops = [{"name": nm,
            "month": cnt("SELECT COUNT(*) AS n FROM shoots WHERE operator=? "
                         "AND (status IS NULL OR status<>'bekor_qilindi') AND sdate LIKE ?", (nm, like))
                     + cnt("SELECT COUNT(*) AS n FROM studio_bookings WHERE operator=? "
                           "AND (status IS NULL OR status<>'bekor_qilindi') AND bdate LIKE ?", (nm, like))}
           for nm in STUDIO_OPERATORS]
    ops.sort(key=lambda x: -x["month"])

    # oxirgi 6 oy
    y, m = cur.year, cur.month
    months = []
    for i in range(5, -1, -1):
        mm, yy = m - i, y
        while mm <= 0:
            mm += 12
            yy -= 1
        months.append("%04d-%02d" % (yy, mm))
    trend = []
    for mo in months:
        trend.append({
            "ym": mo,
            "accepted": cnt("SELECT COUNT(*) AS n FROM videos WHERE approved_at LIKE ? "
                            "AND status IN ('qabul_qilindi','joylandi')", (mo + "%",)),
            "posted": cnt("SELECT COUNT(*) AS n FROM videos WHERE posted_at LIKE ? AND status='joylandi'", (mo + "%",)),
        })
    attendance = [_attend_month(conn, nm, uz_today()) for nm in _office_roster()]
    attendance.sort(key=lambda x: -x["pct"])
    conn.close()
    return {"month": ym, "montaj": montaj, "scenarists": scen, "operators": ops, "trend": trend,
            "attendance": attendance}


# ------------------------------------------------------------
#  KUNLIK SARHISOB (kun yopish) + KPI intizomi
# ------------------------------------------------------------
def is_daily_user(user):
    return bool(user) and user["name"] in DAILY_CLOSE_USERS


def _closed_dates(conn, name, ym):
    return {r["cdate"] for r in conn.execute(
        "SELECT cdate FROM daily_close WHERE person=? AND cdate LIKE ?", (name, ym + "%")
    ).fetchall()}


def _missed_workdays(conn, name, today):
    """Shu oyda bugundan OLDINGI ish kunlari (yakshanbadan tashqari) — yopilmaganlari.
    Xodim oyning o'rtasida qo'shilgan bo'lsa, undan oldingi kunlar hisobga kirmaydi
    (JOIN_DATE, [[_effective_month_start]])."""
    ym = today.strftime("%Y-%m")
    closed = _closed_dates(conn, name, ym)
    start = _effective_month_start(name, today)
    missed = 0
    for d in range(start.day, today.day):  # qo'shilgan kundan bugungacha (bugun kirmaydi)
        dt = datetime.date(today.year, today.month, d)
        if dt.weekday() != 6 and dt.isoformat() not in closed:  # 6 = yakshanba
            missed += 1
    return missed


def _kpi_after_discipline(conn, name, full, today):
    """Kun yopishga bog'langan komponent: 0dan boshlanadi, har (bugundan oldingi)
    YOPILGAN ish kuni uchun kunlik ulush (full ÷ oy ish kunlari) qo'shiladi.
    Bugungi kun hali "yopish jarayonida" — kun oxirida yopilgach ertaga hisobga kiradi.
    Qaytaradi: (hisoblangan summa, yopilgan kunlar, oy ish kunlari)."""
    wd = _workdays_in_month(today.year, today.month)
    start = _effective_month_start(name, today)
    passed = sum(1 for d in range(start.day, today.day)
                 if datetime.date(today.year, today.month, d).weekday() != 6)
    missed = _missed_workdays(conn, name, today)
    closed = max(passed - missed, 0)
    daily = full / wd if wd else 0
    amt = min(int(round(daily * closed)), full)  # to'liq summadan hech qachon oshmasin
    return amt, closed, wd


def _close_streak(conn, name, today):
    """Ketma-ket yopilgan ish kunlari soni (yakshanba streak'ni buzmaydi).
    Bugun hali yopilmagan bo'lsa — kechadan sanaydi."""
    closed = {r["cdate"] for r in conn.execute(
        "SELECT cdate FROM daily_close WHERE person=?", (name,)).fetchall()}
    d = today
    if d.isoformat() not in closed and d.weekday() != 6:
        d = d - datetime.timedelta(days=1)  # bugun hali yopiladi — kechadan
    streak = 0
    for _ in range(90):
        if d.weekday() == 6:  # yakshanba — o'tkazamiz
            d = d - datetime.timedelta(days=1)
            continue
        if d.isoformat() in closed:
            streak += 1
            d = d - datetime.timedelta(days=1)
        else:
            break
    return streak


def _seed_playbooks(conn):
    """Rol qo'llanmalarining skeletini yaratadi (faqat o'sha rol yo'q bo'lsa — tahrirlangani saqlanadi)."""
    for role_key, pb in DEFAULT_PLAYBOOKS.items():
        ex = conn.execute("SELECT id FROM playbooks WHERE role_key=?", (role_key,)).fetchone()
        if not ex:
            conn.execute(
                "INSERT INTO playbooks (role_key, title, sections, checklist, updated_by, updated_at) VALUES (?,?,?,?,?,?)",
                (role_key, pb["title"], json.dumps(pb["sections"], ensure_ascii=False),
                 json.dumps(pb["checklist"], ensure_ascii=False), "Tizim", now_local()))


def _user_playbook_keys(user):
    """Foydalanuvchiga tegishli qo'llanma kalitlari (roli + SALARY bayroqlari bo'yicha)."""
    role = user.get("role")
    name = user.get("name")
    keys = []
    if role in ("lead", "coordinator", "ceo"):
        keys.append("lead")
    if role == "editor" and name not in NON_MONTAJ_EDITORS:
        keys.append("montajchi")
    if role == "smm":
        keys.append("smm")
    if role == "sales":
        keys.append("sales")
    cfg = SALARY.get(name, {})
    if cfg.get("montaj") and "montajchi" not in keys:
        keys.append("montajchi")
    if cfg.get("operator") and "operator" not in keys:
        keys.append("operator")
    if cfg.get("scenarist") and "scenarist" not in keys:
        keys.append("scenarist")
    # Nomidan operator (Said/Umid) — operator qo'llanmasi
    if name in STUDIO_OPERATORS and "operator" not in keys:
        keys.append("operator")
    return keys


def api_playbooks(user):
    """OMBOR — barcha rol qo'llanmalari; 'meniki' kalitlari + onboarding holati bilan."""
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT * FROM playbooks ORDER BY id").fetchall()]
    ob = {}
    for r in conn.execute("SELECT role_key, step FROM onboarding_done WHERE person=?", (user["name"],)).fetchall():
        ob.setdefault(r["role_key"], []).append(r["step"])
    conn.close()
    my_keys = _user_playbook_keys(user)
    books = []
    for r in rows:
        try:
            sections = json.loads(r.get("sections") or "[]")
        except (ValueError, TypeError):
            sections = []
        try:
            checklist = json.loads(r.get("checklist") or "[]")
        except (ValueError, TypeError):
            checklist = []
        books.append({
            "roleKey": r["role_key"], "title": r["title"], "sections": sections,
            "checklist": checklist, "mine": r["role_key"] in my_keys,
            "obDone": ob.get(r["role_key"], []),
            "updatedBy": r.get("updated_by"), "updatedAt": r.get("updated_at"),
        })
    return {"playbooks": books, "myKeys": my_keys, "canEdit": user["role"] in ("ceo", "coordinator", "lead")}


def api_playbook_save(user, b):
    """CEO/rahbar rol qo'llanmasini tahrirlaydi (bo'limlar + onboarding checklist)."""
    if user["role"] not in ("ceo", "coordinator", "lead"):
        return {"error": "Ruxsat yo'q"}, 403
    role_key = (b.get("roleKey") or "").strip()
    if not role_key:
        return {"error": "Rol kerak"}, 400
    title = (b.get("title") or "").strip() or role_key
    sections = json.dumps(b.get("sections") or [], ensure_ascii=False)
    checklist = json.dumps(b.get("checklist") or [], ensure_ascii=False)
    conn = get_db()
    ex = conn.execute("SELECT id FROM playbooks WHERE role_key=?", (role_key,)).fetchone()
    if ex:
        conn.execute("UPDATE playbooks SET title=?, sections=?, checklist=?, updated_by=?, updated_at=? WHERE id=?",
                     (title, sections, checklist, user["name"], now_local(), ex["id"]))
    else:
        conn.execute("INSERT INTO playbooks (role_key, title, sections, checklist, updated_by, updated_at) VALUES (?,?,?,?,?,?)",
                     (role_key, title, sections, checklist, user["name"], now_local()))
    log_audit(conn, user["name"], "qo'llanma tahrirladi", role_key)
    conn.commit()
    conn.close()
    return {"ok": True}


def api_onboarding_tick(user, b):
    """Xodim o'z onboarding qadamini belgilaydi/olib tashlaydi (toggle)."""
    role_key = (b.get("roleKey") or "").strip()
    try:
        step = int(b.get("step"))
    except (ValueError, TypeError):
        return {"error": "Qadam kerak"}, 400
    conn = get_db()
    ex = conn.execute("SELECT id FROM onboarding_done WHERE person=? AND role_key=? AND step=?",
                      (user["name"], role_key, step)).fetchone()
    if ex:
        conn.execute("DELETE FROM onboarding_done WHERE id=?", (ex["id"],))
        done = False
    else:
        conn.execute("INSERT INTO onboarding_done (person, role_key, step, done_at) VALUES (?,?,?,?)",
                     (user["name"], role_key, step, now_local()))
        done = True
    conn.commit()
    conn.close()
    return {"ok": True, "done": done}


def _onboarding_pending(conn, user):
    """Foydalanuvchining tugallanmagan onboarding qadamlari soni (Bugun eslatmasi uchun)."""
    keys = _user_playbook_keys(user)
    if not keys:
        return 0, 0
    total = 0
    for k in keys:
        row = conn.execute("SELECT checklist FROM playbooks WHERE role_key=?", (k,)).fetchone()
        if row:
            try:
                total += len(json.loads(row["checklist"] or "[]"))
            except (ValueError, TypeError):
                pass
    done = conn.execute(
        "SELECT COUNT(*) AS n FROM onboarding_done WHERE person=? AND role_key IN (%s)" % ",".join("?" * len(keys)),
        [user["name"]] + keys).fetchone()["n"] or 0
    return done, total


# Stories loyihasini bir xodimdan boshqasiga o'tkazish: (loyiha, kimdan, kimga).
# Bir marta bajariladi — qabul qiluvchida shu punkt paydo bo'lgach qayta tegilmaydi.
STORIES_TRANSFERS = (
    ("Negina Zufarova", "Hakima", "Shodiya"),   # 2026-12-23
)


def _seed_checklist(conn):
    """Har kishiga tayyor cheklist (faqat o'sha kishida hech narsa bo'lmasa)."""
    for person, items in DEFAULT_CHECKLIST.items():
        n = conn.execute("SELECT COUNT(*) AS n FROM checklist_items WHERE person=?", (person,)).fetchone()["n"]
        if n == 0:
            for i, text in enumerate(items):
                conn.execute("INSERT INTO checklist_items (person, text, sort, active) VALUES (?,?,?,1)",
                             (person, text, i))
    for proj, src, dst in STORIES_TRANSFERS:
        text = STORIES_PREFIX + proj
        if not conn.execute("SELECT 1 FROM checklist_items WHERE person=? AND text=?", (dst, text)).fetchone():
            conn.execute("UPDATE checklist_items SET active=0 WHERE person=? AND text=?", (src, text))
            conn.execute("INSERT INTO checklist_items (person, text, sort, active) VALUES (?,?,100,1)", (dst, text))
    # 2026-12-23: Hakimadan qolgan barcha Stories loyihalari olib tashlandi (hech kimga o'tmaydi).
    # Bir marta bajariladi; ishlangan kunlar puli saqlanadi (_stories_project_earn).
    mark = "stories_removed_hakima"
    if not conn.execute("SELECT 1 FROM settings WHERE skey=?", (mark,)).fetchone():
        conn.execute("UPDATE checklist_items SET active=0 WHERE person=? AND text LIKE ?",
                     ("Hakima", STORIES_PREFIX + "%"))
        conn.execute("INSERT INTO settings (skey, svalue) VALUES (?,?)", (mark, "1"))


def _checklist_for(conn, person, cdate=None):
    """Kishining faol cheklisti; cdate berilsa — o'sha kundagi belgi + qo'lda izoh bilan."""
    items = conn.execute(
        "SELECT id, text FROM checklist_items WHERE person=? AND active=1 ORDER BY sort, id",
        (person,)).fetchall()
    state = {}
    if cdate:
        for r in conn.execute(
                "SELECT item_id, done, note FROM checklist_done WHERE person=? AND cdate=?",
                (person, cdate)).fetchall():
            state[r["item_id"]] = {"done": bool(r["done"]), "note": r["note"] or ""}
    out = []
    for r in items:
        s = state.get(r["id"], {})
        out.append({"id": r["id"], "text": r["text"],
                    "done": s.get("done", False), "note": s.get("note", "")})
    return out


def can_edit_checklist(user, person):
    return bool(user) and (user["name"] == person or user["role"] == "ceo")


# Kunlik vazifa biriktirish — Dilshod (CEO) va Xonzoda.
def can_assign_tasks(user):
    return bool(user) and (user["role"] == "ceo" or user["name"] == "Xonzoda")


def _assigned_tasks_for(conn, person, tdate):
    """Kishiga o'sha kunga biriktirilgan vazifalar (majburiy — kun yopishga bog'liq)."""
    return [{"id": r["id"], "text": r["text"], "done": bool(r["done"]),
             "note": r["note"] or "", "assigned_by": r["assigned_by"]}
            for r in conn.execute(
                "SELECT id, text, done, note, assigned_by FROM assigned_tasks "
                "WHERE assignee=? AND tdate=? ORDER BY id", (person, tdate)).fetchall()]


def api_assign_task(user, b):
    """Dilshod/Xonzoda jamoa a'zosiga (kun yopadigan 4 kishiga) kunlik vazifa biriktiradi."""
    if not can_assign_tasks(user):
        return {"error": "Ruxsat yo'q"}, 403
    assignee = (b.get("assignee") or "").strip()
    if assignee not in DAILY_CLOSE_USERS:
        return {"error": "Faqat kun yopadigan 4 kishiga biriktirish mumkin"}, 400
    text = (b.get("text") or "").strip()
    if not text:
        return {"error": "Vazifa matni kerak"}, 400
    tdate = (b.get("tdate") or uz_today().isoformat()).strip()
    conn = get_db()
    sql = "INSERT INTO assigned_tasks (assignee, text, tdate, assigned_by) VALUES (?,?,?,?)"
    params = (assignee, text, tdate, user["name"])
    if IS_PG:
        tid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        tid = conn.execute(sql, params).lastrowid
    log_audit(conn, user["name"], "vazifa biriktirdi", f"{assignee} · {tdate}: {text[:40]}")
    conn.commit()
    conn.close()
    send_telegram(f"📌 <b>Yangi vazifa</b>\n👤 {assignee}\n📅 {tdate}\n📝 {text}\n👮 {user['name']}")
    return {"ok": True, "id": tid}


def api_delete_assigned_task(user, tid):
    conn = get_db()
    row = conn.execute("SELECT assigned_by FROM assigned_tasks WHERE id=?", (tid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if not can_assign_tasks(user):
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    conn.execute("DELETE FROM assigned_tasks WHERE id=?", (tid,))
    conn.commit()
    conn.close()
    return {"ok": True}


def api_assigned_list(user, person, date):
    """Biriktiruvchi (Dilshod/Xonzoda) — tanlangan kun/odam bo'yicha vazifalar ro'yxati."""
    if not can_assign_tasks(user):
        return {"error": "Ruxsat yo'q"}, 403
    tdate = (date or uz_today().isoformat())
    conn = get_db()
    if person and person in DAILY_CLOSE_USERS:
        people = [person]
    else:
        people = list(DAILY_CLOSE_USERS)
    out = {p: _assigned_tasks_for(conn, p, tdate) for p in people}
    conn.close()
    return {"date": tdate, "tasks": out, "people": list(DAILY_CLOSE_USERS)}


# Har kishi uchun "bugun tizimda qayd etilgan" real faoliyat (obyektiv dalil).
EVIDENCE_FIELDS = {
    "Said": ["shoots", "qc", "accepted"],
    "Gulmira": ["studio_created"],
    "Xonzoda": ["scripts"],
    "Hakima": ["scripts"],
    "Umida": ["posted", "scripts"],
    "Abdulloh": ["posted"],
    "Shodiya": ["ideas_sent", "ideas_accepted", "shoots"],
}
EVIDENCE_LABEL = {
    "shoots": "🎥 Syomka", "qc": "🔎 Sifat tekshirdi", "accepted": "✅ Video qabul qildi",
    "studio_created": "🎬 Studio bron kiritdi", "scripts": "✍️ Ssenariy", "posted": "📷 Instagram'ga joyladi",
    "ideas_sent": "💡 G'oya yubordi", "ideas_accepted": "✅ G'oyasi qabul qilindi",
}


def _today_evidence(conn, person, today):
    """Kishining bugungi real tizim faoliyati — qo'l bilan emas, tizim sanaydi."""
    tstr = today.isoformat()
    like = tstr + "%"

    def c(sql, params):
        return conn.execute(sql, params).fetchone()["n"] or 0

    metrics = {
        "shoots": (lambda: c("SELECT COUNT(*) AS n FROM shoots WHERE operator=? AND sdate=? AND (status IS NULL OR status<>'bekor_qilindi')", (person, tstr))
                           + c("SELECT COUNT(*) AS n FROM studio_bookings WHERE operator=? AND bdate=? AND (status IS NULL OR status<>'bekor_qilindi')", (person, tstr))),
        "qc": (lambda: c("SELECT COUNT(*) AS n FROM videos WHERE qc_by=? AND qc_at LIKE ?", (person, like))),
        "accepted": (lambda: c("SELECT COUNT(*) AS n FROM videos WHERE approved_by=? AND approved_at LIKE ? AND status IN ('qabul_qilindi','joylandi')", (person, like))),
        "studio_created": (lambda: c("SELECT COUNT(*) AS n FROM studio_bookings WHERE created_by=? AND CAST(created_at AS TEXT) LIKE ? AND (status IS NULL OR status<>'bekor_qilindi')", (person, like))),
        "scripts": (lambda: c("SELECT COUNT(*) AS n FROM scenarist_scripts WHERE author=? AND sdate=? AND (status IS NULL OR status<>'bekor_qilindi')", (person, tstr))),
        "posted": (lambda: c("SELECT COUNT(*) AS n FROM videos WHERE posted_by=? AND posted_at LIKE ? AND status='joylandi'", (person, like))),
        "ideas_sent": (lambda: c("SELECT COUNT(*) AS n FROM creative_ideas WHERE created_by=? AND created_at LIKE ?", (person, like))),
        "ideas_accepted": (lambda: c("SELECT COUNT(*) AS n FROM creative_ideas WHERE created_by=? AND decided_at LIKE ? AND status IN ('qabul','ishlatildi')", (person, like))),
    }
    out = []
    for key in EVIDENCE_FIELDS.get(person, []):
        fn = metrics.get(key)
        if fn:
            out.append({"label": EVIDENCE_LABEL.get(key, key), "count": fn()})
    return out


def _studio_debt_on(conn, tdate):
    """O'sha kundagi Kadr Studio bronlaridan qarzli (to'liq to'lanmagan) bo'lganlari."""
    out = []
    for r in conn.execute(
        "SELECT id, client_name, amount, paid_amount FROM studio_bookings "
        "WHERE bdate=? AND (status IS NULL OR status<>'bekor_qilindi')", (tdate,)).fetchall():
        amt = r["amount"] or 0
        paid = r["paid_amount"] or 0
        if amt > 0 and paid < amt:
            out.append({"id": r["id"], "client": r["client_name"], "amount": amt,
                        "paid": paid, "debt": amt - paid})
    return out


# Kadr Studio qarzi kun yopishga bog'langan xodim.
STUDIO_DEBT_CLOSER = "Gulmira"


def api_daily(user):
    conn = get_db()
    today = uz_today()
    tstr = today.isoformat()
    ym = today.strftime("%Y-%m")
    res = {"today": tstr, "isWorkday": today.weekday() != 6, "amDaily": is_daily_user(user)}
    if is_daily_user(user):
        closed = _closed_dates(conn, user["name"], ym)
        elapsed = sum(1 for d in range(1, today.day + 1)
                      if datetime.date(today.year, today.month, d).weekday() != 6)
        res["closedToday"] = tstr in closed
        res["closedCount"] = len(closed)
        res["workdaysElapsed"] = elapsed
        res["missed"] = _missed_workdays(conn, user["name"], today)
        res["streak"] = _close_streak(conn, user["name"], today)
        res["checklist"] = _checklist_for(conn, user["name"], tstr)
        res["evidence"] = _today_evidence(conn, user["name"], today)
        res["assignedTasks"] = _assigned_tasks_for(conn, user["name"], tstr)
        if user["name"] == STUDIO_DEBT_CLOSER:
            res["studioDebt"] = _studio_debt_on(conn, tstr)
    res["canAssign"] = can_assign_tasks(user)
    if user["role"] == "ceo":
        res["overview"] = [{
            "name": nm, "closedToday": tstr in _closed_dates(conn, nm, ym),
            "closedCount": len(_closed_dates(conn, nm, ym)),
            "missed": _missed_workdays(conn, nm, today),
            "streak": _close_streak(conn, nm, today),
            "checklist": _checklist_for(conn, nm, tstr),
            "evidence": _today_evidence(conn, nm, today),
            "assignedTasks": _assigned_tasks_for(conn, nm, tstr),
        } for nm in DAILY_CLOSE_USERS]
    conn.close()
    return res


MIN_CLOSE_NOTE_LEN = 3  # belgilangan vazifa izohining eng kam uzunligi


def api_close_day(user, b=None):
    if not is_daily_user(user):
        return {"error": "Ruxsat yo'q"}
    b = b or {}
    conn = get_db()
    today = uz_today().isoformat()

    # Kelgan vazifalarni normallashtiramiz (id, done, note)
    raw = b.get("items")
    valid = {r["id"] for r in conn.execute(
        "SELECT id FROM checklist_items WHERE person=?", (user["name"],)).fetchall()}
    parsed = []
    for it in (raw or []):
        if isinstance(it, dict):
            iid, done, note = it.get("id"), (1 if it.get("done") else 0), (it.get("note") or "").strip()
        else:  # eski format: shunchaki id ro'yxati
            iid, done, note = it, 1, ""
        try:
            iid = int(iid)
        except (ValueError, TypeError):
            continue
        if iid in valid:
            parsed.append({"id": iid, "done": done, "note": note})

    # Biriktirilgan vazifalar (Dilshod/Xonzoda bergan) — bugungisi + kelayotgan holat
    assigned_in = {}
    for a in (b.get("assigned") or []):
        try:
            aid = int(a.get("id"))
        except (ValueError, TypeError):
            continue
        assigned_in[aid] = {"done": 1 if a.get("done") else 0, "note": (a.get("note") or "").strip()}
    assigned_today = conn.execute(
        "SELECT id, text, done FROM assigned_tasks WHERE assignee=? AND tdate=?",
        (user["name"], today)).fetchall()

    # --- Tekshiruv (faqat items yuborilganda, ya'ni haqiqiy yopish) ---
    if raw is not None:
        # 0) Gulmira — bugungi Kadr Studio bronlarida qarz bo'lsa kun yopilmaydi
        if user["name"] == STUDIO_DEBT_CLOSER:
            debts = _studio_debt_on(conn, today)
            if debts:
                names = ", ".join(f"{d['client']} ({d['debt']:,} so'm)".replace(",", " ") for d in debts)
                conn.close()
                return {"error": f"Kadr Studio qarzdorligi bor — avval to'lovni kiriting: {names}"}, 400
        # 1) Barcha biriktirilgan vazifa bajarilishi shart
        for a in assigned_today:
            eff_done = assigned_in.get(a["id"], {}).get("done", a["done"])
            if not eff_done:
                conn.close()
                return {"error": f"Sizga biriktirilgan vazifa bajarilmagan: «{a['text']}». Bajarib belgilang."}, 400
        ticked = [p for p in parsed if p["done"]]
        # 2) Kamida bitta ish qilingan bo'lsin (cheklist yoki biriktirilgan vazifa)
        if not ticked and not assigned_today:
            conn.close()
            return {"error": "Kunni yopish uchun kamida bitta bajarilgan vazifani belgilang."}, 400
        # 3) Belgilangan cheklist vazifalariga izoh majburiy
        no_note = [p for p in ticked if len(p["note"]) < MIN_CLOSE_NOTE_LEN]
        if no_note:
            texts = conn.execute(
                "SELECT id, text FROM checklist_items WHERE person=?", (user["name"],)).fetchall()
            tmap = {r["id"]: r["text"] for r in texts}
            first = tmap.get(no_note[0]["id"], "vazifa")
            conn.close()
            return {"error": f"Belgilangan har vazifaga izoh yozing (nima qildingiz). Masalan: «{first}»"}, 400
        # 4) Ertangi kun ish rejasi (brif) yozilmagan bo'lsa — kun yopilmaydi
        if user["name"] in ATTENDANCE_USERS and user["name"] not in BRIEF_EXEMPT and today >= BRIEF_START_DATE:
            tomorrow = (uz_today() + datetime.timedelta(days=1)).isoformat()
            brief = conn.execute("SELECT id FROM daily_briefs WHERE person=? AND for_date=?",
                                 (user["name"], tomorrow)).fetchone()
            if not brief:
                conn.close()
                return {"error": "Avval ertangi kun ish rejasini (brifni) yozib yuboring, keyin kunni yoping."}, 400

    # Biriktirilgan vazifalar holatini saqlaymiz (belgi + izoh)
    if raw is not None and assigned_in:
        for aid, st in assigned_in.items():
            conn.execute(
                "UPDATE assigned_tasks SET done=?, note=?, done_at=? WHERE id=? AND assignee=?",
                (st["done"], st["note"], now_local() if st["done"] else "", aid, user["name"]))

    ex = conn.execute("SELECT id FROM daily_close WHERE person=? AND cdate=?", (user["name"], today)).fetchone()
    if not ex:
        conn.execute("INSERT INTO daily_close (person, cdate, closed_at) VALUES (?,?,?)",
                     (user["name"], today, now_local()))
        log_audit(conn, user["name"], "kunni yopdi", today)
    # Belgilangan vazifalar (galochka + qo'lda izoh) — bugungi to'plamni qayta yozamiz
    if raw is not None:
        conn.execute("DELETE FROM checklist_done WHERE person=? AND cdate=?", (user["name"], today))
        seen = set()
        for p in parsed:
            if p["id"] not in seen and (p["done"] or p["note"]):
                seen.add(p["id"])
                conn.execute(
                    "INSERT INTO checklist_done (person, cdate, item_id, done, note) VALUES (?,?,?,?,?)",
                    (user["name"], today, p["id"], p["done"], p["note"]))
    conn.commit()
    conn.close()
    return {"ok": True, "closedToday": True}


def api_checklist_backfill(user, b):
    """CEO — biror kishining checklist punktini O'TGAN (yoki bugungi) kun uchun
    qo'lda 'bajarildi' deb belgilaydi (masalan yangi lavozim ish boshlagandan
    oldingi kunlarni yoki unutilgan yopishni tuzatish uchun)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    cdate = (b.get("cdate") or "").strip()
    item_text = (b.get("item_text") or "").strip()
    note = (b.get("note") or "Qo'lda tuzatish (CEO)").strip()
    if not person or not cdate or not item_text:
        return {"error": "person, cdate, item_text kerak"}, 400
    conn = get_db()
    item = conn.execute("SELECT id FROM checklist_items WHERE person=? AND text=?", (person, item_text)).fetchone()
    if not item:
        conn.close()
        return {"error": "Checklist punkti topilmadi"}, 404
    ex = conn.execute("SELECT id FROM checklist_done WHERE person=? AND cdate=? AND item_id=?",
                      (person, cdate, item["id"])).fetchone()
    if ex:
        conn.execute("UPDATE checklist_done SET done=1, note=? WHERE id=?", (note, ex["id"]))
    else:
        conn.execute("INSERT INTO checklist_done (person, cdate, item_id, done, note) VALUES (?,?,?,1,?)",
                     (person, cdate, item["id"], note))
    log_audit(conn, user["name"], "checklist qo'lda tuzatildi (CEO)", f"{person} · {cdate} · {item_text}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_smm_backfill(user, b):
    """CEO — biror kishining SMM loyihasini shu oy uchun bajarilgan deb belgilaydi
    (masalan yangi lavozim ish boshlaganda o'tgan kunlar uchun tuzatish)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    project = (b.get("project") or "").strip()
    if project not in SMM_PROJECTS:
        return {"error": "Noto'g'ri loyiha"}, 400
    ym = (b.get("ym") or uz_now().strftime("%Y-%m")).strip()
    conn = get_db()
    ex = conn.execute("SELECT id FROM smm_done WHERE person=? AND ym=? AND project=?",
                      (person, ym, project)).fetchone()
    if not ex:
        conn.execute("INSERT INTO smm_done (person, project, ym) VALUES (?,?,?)", (person, project, ym))
    log_audit(conn, user["name"], "SMM loyiha qo'lda belgilandi (CEO)", f"{person} · {project} · {ym}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_reopen_day(user, b):
    """CEO xato yopilgan kunni qayta ochadi (bugungi belgilar ham tozalanadi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    if person not in DAILY_CLOSE_USERS:
        return {"error": "Noto'g'ri xodim"}, 400
    today = uz_today().isoformat()
    conn = get_db()
    conn.execute("DELETE FROM daily_close WHERE person=? AND cdate=?", (person, today))
    conn.execute("DELETE FROM checklist_done WHERE person=? AND cdate=?", (person, today))
    conn.execute("UPDATE assigned_tasks SET done=0, done_at='' WHERE assignee=? AND tdate=?", (person, today))
    log_audit(conn, user["name"], "kunni qayta ochdi", f"{person} · {today}")
    conn.commit()
    conn.close()
    return {"ok": True, "closedToday": False}


def api_checklist_get(user, person):
    """Kishining cheklist shabloni (tahrirlash uchun) — CEO yoki o'zi."""
    person = person or user["name"]
    if not can_edit_checklist(user, person):
        return {"error": "Ruxsat yo'q"}, 403
    if person not in DAILY_CLOSE_USERS:
        return {"error": "Bu foydalanuvchida kun yopish yo'q"}, 400
    conn = get_db()
    items = [dict(r) for r in conn.execute(
        "SELECT id, text, sort FROM checklist_items WHERE person=? AND active=1 ORDER BY sort, id",
        (person,)).fetchall()]
    conn.close()
    return {"person": person, "items": items}


def api_checklist_add(user, b):
    person = (b.get("person") or user["name"]).strip()
    if not can_edit_checklist(user, person):
        return {"error": "Ruxsat yo'q"}, 403
    if person not in DAILY_CLOSE_USERS:
        return {"error": "Bu foydalanuvchida kun yopish yo'q"}, 400
    text = (b.get("text") or "").strip()
    if not text:
        return {"error": "Vazifa matni kerak"}, 400
    conn = get_db()
    mx = conn.execute("SELECT COALESCE(MAX(sort),0) AS m FROM checklist_items WHERE person=?", (person,)).fetchone()["m"]
    sql = "INSERT INTO checklist_items (person, text, sort, active) VALUES (?,?,?,1)"
    params = (person, text, (mx or 0) + 1)
    if IS_PG:
        iid = conn.execute(sql + " RETURNING id", params).fetchone()["id"]
    else:
        iid = conn.execute(sql, params).lastrowid
    conn.commit()
    conn.close()
    return {"ok": True, "id": iid, "text": text}


def api_checklist_update(user, b):
    iid = b.get("id")
    text = (b.get("text") or "").strip()
    conn = get_db()
    row = conn.execute("SELECT person FROM checklist_items WHERE id=?", (iid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if not can_edit_checklist(user, row["person"]):
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    if not text:
        conn.close()
        return {"error": "Matn kerak"}, 400
    conn.execute("UPDATE checklist_items SET text=? WHERE id=?", (text, iid))
    conn.commit()
    conn.close()
    return {"ok": True}


def api_checklist_delete(user, b):
    iid = b.get("id")
    conn = get_db()
    row = conn.execute("SELECT person FROM checklist_items WHERE id=?", (iid,)).fetchone()
    if not row:
        conn.close()
        return {"error": "Topilmadi"}, 404
    if not can_edit_checklist(user, row["person"]):
        conn.close()
        return {"error": "Ruxsat yo'q"}, 403
    conn.execute("UPDATE checklist_items SET active=0 WHERE id=?", (iid,))
    conn.commit()
    conn.close()
    return {"ok": True}


def api_cron_daily_check():
    """22:00 da tashqi cron chaqiradi — bugun kun yopmaganlarni guruhda eslatadi."""
    today = uz_today()
    if today.weekday() == 6:
        return {"ok": True, "skipped": "yakshanba"}
    tstr = today.isoformat()
    conn = get_db()
    not_closed = [nm for nm in DAILY_CLOSE_USERS
                  if not conn.execute("SELECT id FROM daily_close WHERE person=? AND cdate=?", (nm, tstr)).fetchone()]
    conn.close()
    if not_closed:
        send_telegram(
            "⚠️ <b>Kun sarhisobi yopilmadi!</b>\n📅 " + tstr + "\n\n"
            "Yopmaganlar: <b>" + ", ".join(not_closed) + "</b>\n\n"
            "❗️ Kun yopilmasa maoshdan −20 000 so'm ushlab qolinadi (har yopilmagan kun uchun)."
        )
    return {"ok": True, "notClosed": not_closed}


def api_cron_kassa_check():
    """21:00 VA 22:00da tashqi cron chaqiradi (kuniga 2 marta):
    - 21:00 (KASSA_CLOSE_DEADLINE'dan oldin): bugungi Kassa yopilmagan bo'lsa
      guruhga eslatma + kechagi Kassa ham yopilmagan bo'lsa CEOga ogohlantirish.
    - 22:00 (KASSA_CLOSE_DEADLINE'da): hali ham yopilmagan bo'lsa — Gulmirani
      @username bilan belgilab, shu kun uchun jarima yozilgani haqida ogohlantirish."""
    today = uz_today()
    if today.weekday() == 6:
        return {"ok": True, "skipped": "yakshanba"}
    now_time = uz_now().strftime("%H:%M")
    conn = get_db()
    today_closed = bool(conn.execute(
        "SELECT id FROM daily_finance WHERE fdate=?", (today.isoformat(),)).fetchone())
    yesterday = today - datetime.timedelta(days=1)
    yesterday_closed = True
    if yesterday.weekday() != 6:
        yesterday_closed = bool(conn.execute(
            "SELECT id FROM daily_finance WHERE fdate=?", (yesterday.isoformat(),)).fetchone())
    conn.close()
    if now_time < KASSA_CLOSE_DEADLINE:
        if not today_closed:
            send_telegram(
                f"💰 <b>Bugungi Kassa hali yopilmagan!</b>\n📅 {today.isoformat()}\n\n"
                f"Iltimos, soat {KASSA_CLOSE_DEADLINE}gacha Kassani yoping (naqt+karta sanog'i + rasm dalil bilan) — "
                f"aks holda {som(KASSA_PENALTY_PER_DAY)} jarima yoziladi."
            )
        if not yesterday_closed:
            send_telegram(
                f"🚨 <b>DIQQAT — Dilshod Khamraev</b>\nKecha ({yesterday.isoformat()}) Kassa hali ham yopilmagan!\n\n"
                "Bu kun harakatlari hali hisoblanmagan holda qolyapti — iltimos, tezroq yoping."
            )
    else:
        if not today_closed:
            mention = _telegram_mention(KASSA_CLOSE_PERSON)
            send_telegram(
                f"⚫️ {mention} Bugungi ({today.isoformat()}) Kassa soat {KASSA_CLOSE_DEADLINE}gacha yopilmadi.\n"
                f"Shu kun uchun daromadingizdan −{som(KASSA_PENALTY_PER_DAY)} jarima yozildi.\n\n"
                "Iltimos, imkoni bo'lishi bilan Kassani yoping."
            )
    return {"ok": True, "todayClosed": today_closed, "yesterdayClosed": yesterday_closed, "phase": "reminder" if now_time < KASSA_CLOSE_DEADLINE else "penalty"}


def _shoot_start_dt(today_iso, start_time):
    """Syomka boshlanish vaqtini (sana+soat) datetime obyektiga aylantiradi."""
    if not start_time:
        return None
    try:
        dt = datetime.datetime.strptime(f"{today_iso} {start_time[:5]}", "%Y-%m-%d %H:%M")
        return dt.replace(tzinfo=UZ_TZ)
    except ValueError:
        return None


def api_cron_backstage_check():
    """Tez-tez (masalan har 10-15 daqiqada) tashqi cron chaqiradi:
    - Syomka boshlanganidan BACKSTAGE_WARN_MINUTES o'tib, backstage hali tayyor
      bo'lmasa — operator + Gulmirani @ bilan belgilab bir martalik ogohlantirish.
    - BACKSTAGE_DEADLINE (20:00)da hali ham tayyor bo'lmasa — bir martalik jarima:
      operatorning shu syomka puli hisoblanmaydi, Gulmiraga −50 000."""
    today = uz_today()
    today_iso = today.isoformat()
    now = uz_now()
    now_time = now.strftime("%H:%M")
    conn = get_db()
    warned, penalized = [], []
    if today_iso >= BACKSTAGE_START_DATE:
        for table, date_col, label_col in (("shoots", "sdate", "project"),
                                            ("studio_bookings", "bdate", "client_name")):
            rows = [dict(r) for r in conn.execute(
                f"SELECT * FROM {table} WHERE {date_col}=? AND (status IS NULL OR status<>'bekor_qilindi') "
                f"AND (backstage_ready IS NULL OR backstage_ready=0)", (today_iso,)).fetchall()]
            for r in rows:
                label = r.get(label_col) or "Syomka"
                if not r.get("backstage_warned"):
                    st = _shoot_start_dt(today_iso, r.get("start_time") or "")
                    if st and now >= st + datetime.timedelta(minutes=BACKSTAGE_WARN_MINUTES):
                        op_mention = (_telegram_mention(r["operator"]) + " ") if r.get("operator") else ""
                        send_telegram(
                            f"🎬 <b>{label}</b> uchun backstage hali tayyor emas!\n"
                            f"{op_mention}{_telegram_mention(BACKSTAGE_PERSON)} — backstage tayyorlab, "
                            f"dashboardda «Backstage tayyor» tugmasini bosing. Soat {BACKSTAGE_DEADLINE}gacha "
                            f"bosilmasa jarima yoziladi."
                        )
                        conn.execute(f"UPDATE {table} SET backstage_warned=1 WHERE id=?", (r["id"],))
                        warned.append(r["id"])
                if not r.get("backstage_penalized") and now_time >= BACKSTAGE_DEADLINE:
                    conn.execute(f"UPDATE {table} SET backstage_penalized=1 WHERE id=?", (r["id"],))
                    op_txt = ""
                    if r.get("operator"):
                        op_txt = f"\n{_telegram_mention(r['operator'])} — bu syomka uchun operator puli hisoblanmaydi."
                    send_telegram(
                        f"⚫️ <b>{label}</b> — backstage tayyorlanmadi!\n"
                        f"{_telegram_mention(BACKSTAGE_PERSON)} — −{som(BACKSTAGE_PENALTY_PER_SHOOT)} jarima yozildi.{op_txt}"
                    )
                    penalized.append(r["id"])
    conn.commit()
    conn.close()
    return {"ok": True, "warned": warned, "penalized": penalized}


def api_cron_service_check():
    """Tez-tez (masalan har 10-15 daqiqada) tashqi cron chaqiradi (faqat Kadr
    Studio bronlari uchun):
    - Bron boshlanganidan SERVICE_WARN_MINUTES o'tib, servis (choy/qahva/suv/
      shirinlik) hali berilmagan bo'lsa — Gulmira va Dilshodni @ bilan belgilab
      bir martalik ogohlantirish.
    - SERVICE_DEADLINE (20:00)da hali ham berilmagan bo'lsa — bir martalik
      jarima: Gulmiraga −50 000."""
    today = uz_today()
    today_iso = today.isoformat()
    now = uz_now()
    now_time = now.strftime("%H:%M")
    conn = get_db()
    warned, penalized = [], []
    if today_iso >= SERVICE_START_DATE:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM studio_bookings WHERE bdate=? AND (status IS NULL OR status<>'bekor_qilindi') "
            "AND (service_ready IS NULL OR service_ready=0)", (today_iso,)).fetchall()]
        for r in rows:
            label = r.get("client_name") or "Bron"
            if not r.get("service_warned"):
                st = _shoot_start_dt(today_iso, r.get("start_time") or "")
                if st and now >= st + datetime.timedelta(minutes=SERVICE_WARN_MINUTES):
                    send_telegram(
                        f"☕️ <b>{label}</b> uchun mijozga servis (choy/qahva/suv/shirinlik) hali berilmadi!\n"
                        f"{_telegram_mention(SERVICE_PERSON)} — dashboardda «Servis berildi» tugmasini bosing. "
                        f"Soat {SERVICE_DEADLINE}gacha bosilmasa jarima yoziladi."
                    )
                    conn.execute("UPDATE studio_bookings SET service_warned=1 WHERE id=?", (r["id"],))
                    warned.append(r["id"])
            if not r.get("service_penalized") and now_time >= SERVICE_DEADLINE:
                conn.execute("UPDATE studio_bookings SET service_penalized=1 WHERE id=?", (r["id"],))
                send_telegram(
                    f"⚫️ <b>{label}</b> — mijozga servis berilmadi!\n"
                    f"{_telegram_mention(SERVICE_PERSON)} — −{som(SERVICE_PENALTY_PER_SHOOT)} jarima yozildi."
                )
                penalized.append(r["id"])
    conn.commit()
    conn.close()
    return {"ok": True, "warned": warned, "penalized": penalized}


def api_planyorka_status(user):
    """Bugungi planyorka holati (Gulmira/CEO uchun) + shu oy tarixi."""
    today = uz_today()
    ym = today.strftime("%Y-%m")
    conn = get_db()
    today_row = conn.execute("SELECT * FROM planyorka_log WHERE pdate=?", (today.isoformat(),)).fetchone()
    history = [dict(r) for r in conn.execute(
        "SELECT * FROM planyorka_log WHERE pdate LIKE ? ORDER BY pdate DESC", (ym + "%",)).fetchall()]
    conn.close()
    return {
        "isPlanyorkaDay": today.weekday() in PLANYORKA_WEEKDAYS,
        "confirmedToday": bool(today_row and today_row["confirmed_at"]),
        "deadline": PLANYORKA_DEADLINE,
        "history": history,
    }


def api_confirm_planyorka(user):
    """Gulmira — bugungi (Dushanba/Juma) planyorka o'tkazilganini tasdiqlaydi."""
    if user["name"] != PLANYORKA_PERSON:
        return {"error": "Sizga tegishli emas"}, 403
    today = uz_today()
    if today.weekday() not in PLANYORKA_WEEKDAYS:
        return {"error": "Bugun planyorka kuni emas"}, 400
    today_iso = today.isoformat()
    conn = get_db()
    ex = conn.execute("SELECT id FROM planyorka_log WHERE pdate=?", (today_iso,)).fetchone()
    if ex:
        conn.execute("UPDATE planyorka_log SET confirmed_by=?, confirmed_at=? WHERE id=?",
                     (user["name"], now_local(), ex["id"]))
    else:
        conn.execute("INSERT INTO planyorka_log (pdate, confirmed_by, confirmed_at) VALUES (?,?,?)",
                     (today_iso, user["name"], now_local()))
    log_audit(conn, user["name"], "planyorka tasdiqladi", today_iso)
    conn.commit()
    conn.close()
    return {"ok": True, "date": today_iso}


def api_cron_planyorka_check():
    """Tashqi cron (masalan har 10-15 daqiqada) chaqiradi: Dushanba/Juma kuni
    PLANYORKA_DEADLINE (21:00)gacha planyorka tasdiqlanmagan bo'lsa — bir
    martalik jarima (Gulmiraga −50 000) + Telegram ogohlantirish."""
    today = uz_today()
    today_iso = today.isoformat()
    if today.weekday() not in PLANYORKA_WEEKDAYS or today_iso < PLANYORKA_START_DATE:
        return {"ok": True, "skipped": "bugun planyorka kuni emas"}
    now_time = uz_now().strftime("%H:%M")
    if now_time < PLANYORKA_DEADLINE:
        return {"ok": True, "skipped": "hali vaqti emas"}
    conn = get_db()
    row = conn.execute("SELECT * FROM planyorka_log WHERE pdate=?", (today_iso,)).fetchone()
    if row and (row["confirmed_at"] or row["penalized"]):
        conn.close()
        return {"ok": True, "skipped": "allaqachon belgilangan"}
    if row:
        conn.execute("UPDATE planyorka_log SET penalized=1 WHERE id=?", (row["id"],))
    else:
        conn.execute("INSERT INTO planyorka_log (pdate, penalized) VALUES (?,1)", (today_iso,))
    send_telegram(
        f"⚫️ <b>Bugungi planyorka o'tkazilmadi!</b>\n"
        f"{_telegram_mention(PLANYORKA_PERSON)} — −{som(PLANYORKA_PENALTY)} jarima yozildi."
    )
    conn.commit()
    conn.close()
    return {"ok": True, "penalized": True}


def api_admin_unpenalize_planyorka(user, date_str):
    """CEO — shu sanadagi planyorka jarimasini bekor qiladi."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    date_str = (date_str or "").strip()
    if not date_str:
        return {"error": "Sana kerak"}, 400
    conn = get_db()
    conn.execute("UPDATE planyorka_log SET penalized=0 WHERE pdate=?", (date_str,))
    log_audit(conn, user["name"], "planyorka jarimasini bekor qildi", date_str)
    conn.commit()
    conn.close()
    return {"ok": True, "date": date_str}


def api_forgive_reels_quota(user, b):
    """CEO — kunlik 2 reels normasi jarimasini kechiradi. `date` berilsa —
    faqat o'sha bitta kun. Berilmasa — hozircha to'plangan barcha kamchilik
    kunlari bir yo'la kechiriladi (bundan keyingisiga ta'sir qilmaydi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    editor = (b.get("editor") or "").strip()
    if not editor:
        return {"error": "Montajchi kerak"}, 400
    conn = get_db()
    today = uz_today()
    date_str = (b.get("date") or "").strip()
    if date_str:
        dates = [date_str]
    else:
        _, shortfalls = _reels_quota_penalty(conn, editor, today)
        dates = [d for d, _ in shortfalls]
    for d in dates:
        ex = conn.execute("SELECT id FROM reels_quota_forgiven WHERE editor=? AND qdate=?", (editor, d)).fetchone()
        if not ex:
            conn.execute(
                "INSERT INTO reels_quota_forgiven (editor, qdate, created_by, created_at) VALUES (?,?,?,?)",
                (editor, d, user["name"], now_local()))
    log_audit(conn, user["name"], "reels normasi jarimasini kechirdi", f"{editor} · {', '.join(dates) if dates else 'kun yoʻq'}")
    conn.commit()
    conn.close()
    return {"ok": True, "editor": editor, "forgivenDates": dates}


def api_cron_brief_check():
    """18:00da (BRIEF_REMINDER_TIME) VA 20:05da (BRIEF_DEADLINE'dan keyin) tashqi
    cron chaqiradi: ertangi kun rejasini hali yubormaganlarga @ bilan eslatma/ogohlantirish."""
    today = uz_today()
    if today.weekday() == 6:
        return {"ok": True, "skipped": "yakshanba"}
    if today.isoformat() < BRIEF_START_DATE:
        return {"ok": True, "skipped": "hali boshlanmagan"}
    now_time = uz_now().strftime("%H:%M")
    tomorrow = (today + datetime.timedelta(days=1)).isoformat()
    conn = get_db()
    submitted = {r["person"] for r in conn.execute(
        "SELECT person FROM daily_briefs WHERE for_date=?", (tomorrow,)).fetchall()}
    conn.close()
    missing = [p for p in _attendance_roster() if p not in submitted and p not in BRIEF_EXEMPT]
    if not missing:
        return {"ok": True, "missing": []}
    mentions = ", ".join(_telegram_mention(p) for p in missing)
    if now_time < BRIEF_DEADLINE:
        send_telegram(
            f"📋 Ertangi kun ({tomorrow}) ish rejangizni hali yubormadingiz: {mentions}\n"
            f"Soat {BRIEF_DEADLINE}gacha yuboring — aks holda kun yopilmaydi va bugungi daromadingiz hisoblanmaydi."
        )
        phase = "reminder"
    else:
        send_telegram(
            f"⚫️ Ertangi kun ({tomorrow}) rejasi yuborilmadi: {mentions}\n"
            f"Bugungi kun yopilmaydi, Fiksa/Intizom shu kun uchun hisoblanmaydi."
        )
        phase = "penalty"
    return {"ok": True, "missing": missing, "phase": phase}


def api_cron_absence_check():
    """ABSENCE_WARN_TIME (22:00)da tashqi cron chaqiradi: bugun dumaloq video
    umuman tashlamagan (otpuskda bo'lmagan) ATTENDANCE_USERS uchun bir martalik
    ogohlantirish — bu kun kechikish bilan bir xil limitga kiradi
    (_attendance_penalty, ABSENCE_PENALTY_START_DATE'dan boshlab)."""
    today = uz_today()
    if today.weekday() == 6:
        return {"ok": True, "skipped": "yakshanba"}
    now_time = uz_now().strftime("%H:%M")
    if now_time < ABSENCE_WARN_TIME:
        return {"ok": True, "skipped": "hali vaqti emas"}
    today_iso = today.isoformat()
    ym = today.strftime("%Y-%m")
    conn = get_db()
    checked_in = {r["person"] for r in conn.execute(
        "SELECT person FROM attendance WHERE adate=?", (today_iso,)).fetchall()}
    already_warned = {r["person"] for r in conn.execute(
        "SELECT person FROM absence_warned WHERE adate=?", (today_iso,)).fetchall()}
    missing = []
    for p in _office_roster():
        if p in checked_in or p in already_warned:
            continue
        if today_iso in _otpusk_dates_set(conn, p, ym):
            continue
        if today_iso in _offsite_dates_set(conn, p, ym):
            continue
        missing.append(p)
    if not missing:
        conn.close()
        return {"ok": True, "warned": []}
    mentions = ", ".join(_telegram_mention(p) for p in missing)
    send_telegram(
        f"⚫️ Bugun ({today_iso}) ishga kelmadingiz (dumaloq video tashlanmadi): {mentions}\n"
        f"Bu kun kechikish bilan bir xil hisoblanadi — oyda 3 tadan keyin har kuni −{som(LATENESS_PENALTY_PER_DAY)} jarima."
    )
    for p in missing:
        conn.execute("INSERT INTO absence_warned (person, adate, created_at) VALUES (?,?,?)",
                     (p, today_iso, now_local()))
    conn.commit()
    conn.close()
    return {"ok": True, "warned": missing}


def api_cron_inactive_projects():
    """Tashqi cron (har kuni ertalab) chaqiradi — INACTIVITY_DAYS+ kun harakatsiz
    (hali bitmagan, hali ogohlantirilmagan) loyihalar uchun bir martalik guruh
    xabari yuboradi. Loyiha kartasining o'zida (isStale) alohida, har doim
    ko'rinadi — bu faqat Telegram push qismi."""
    conn = get_db()
    stale = [p for p in api_projects() if p.get("isStale")]
    notified = []
    for p in stale:
        row = conn.execute("SELECT inactivity_notified FROM projects WHERE id=?", (p["id"],)).fetchone()
        if row and row["inactivity_notified"]:
            continue
        conn.execute("UPDATE projects SET inactivity_notified=1 WHERE id=?", (p["id"],))
        notified.append(p["name"])
        resp = p.get("responsible") or ""
        mas_ul = _telegram_mention(resp) if resp else "—"
        send_telegram(
            f"🚨 <b>Loyiha harakatsiz qolyapti!</b>\n📁 {p['name']}\n"
            f"👤 Mas'ul: {mas_ul}\n"
            f"⏳ Oxirgi harakat: {p.get('inactiveDays')}+ kun oldin\n\n"
            "Iltimos, holatini tekshiring."
        )
    conn.commit()
    conn.close()
    return {"ok": True, "notified": notified}


def api_cron_deadline_check():
    """Har ~soatda tashqi cron chaqiradi — montaj muddati yaqinlashgan/o'tgan
    videolar uchun bir marta Telegram eslatmasi yuboradi (deadline_reminded flag)."""
    conn = get_db()
    now = uz_now().replace(tzinfo=None)
    rows = conn.execute(
        "SELECT * FROM videos WHERE status IN ('biriktirildi','qaytarildi') "
        "AND (assigned_at IS NOT NULL AND assigned_at<>'' OR due_at IS NOT NULL) "
        "AND (deadline_reminded IS NULL OR deadline_reminded=0)"
    ).fetchall()
    warned, expired = [], []
    for r in rows:
        v = dict(r)
        vtype = v.get("vtype") or "reels"
        deadline = _video_deadline_dt(v)
        if not deadline:
            continue
        left = (deadline - now).total_seconds() / 3600.0
        if left > 2:
            continue  # hali erta — 2 soat qolganda ogohlantiramiz
        conn.execute("UPDATE videos SET deadline_reminded=1 WHERE id=?", (v["id"],))
        editor = v.get("editor") or "—"
        title = v.get("title") or "—"
        if left > 0:
            send_telegram(
                "⏰ <b>Muddat yaqinlashdi!</b>\n" + title + "\n"
                "👤 " + editor + "\n"
                "⏳ ~" + str(round(left, 1)) + " soat qoldi — tez montaj qiling!"
            )
            warned.append(title)
        else:
            note = ("kechiksa pul hisoblanmaydi" if vtype == "reels" else "kechiksa yarim pul")
            send_telegram(
                "🔴 <b>Muddat o'tdi!</b>\n" + title + "\n"
                "👤 " + editor + "\n"
                "(" + note + ")"
            )
            expired.append(title)
    conn.commit()
    conn.close()
    return {"ok": True, "warned": warned, "expired": expired}


def _auto_rollover_completed_projects(actor="Tizim"):
    """Har oyning 1-sanasida (kunlik cron ichidan chaqiriladi) 100% bajarilgan
    (fullyDone — barcha bosqich 'tayyor') loyihalarni AVTOMATIK yangilaydi:
    joriy sonlar (done_X) tarixiy chegara sifatida muzlatiladi (o'zgarmaydi,
    0ga tushmaydi), bosqich holati 'kutilmoqda'ga qaytadi — yangi oy uchun
    yangi ish shu nuqtadan hisoblana boshlaydi. Butunlay tugagan (endi hech
    qanday yangi ish kelmaydigan) loyihalarga bu zararsiz — ular shunchaki
    'kutilmoqda' holatida osilib qoladi, raqamlari yo'qolmaydi.
    Idempotent: shu oyda allaqachon yangilangan loyihaga qayta tegmaydi."""
    today = uz_today()
    if today.day != 1:
        return []
    ym = today.strftime("%Y-%m")
    conn = get_db()
    rows = conn.execute("SELECT * FROM projects").fetchall()
    renewed = []
    for r in rows:
        p = decorate(dict(r))
        if not p["fullyDone"]:
            continue
        if (p.get("prev_reset_at") or "")[:7] == ym:
            continue  # shu oyda allaqachon yangilangan
        _freeze_and_reset_project(conn, r["id"], r)
        renewed.append(p["name"])
    if renewed:
        log_audit(conn, actor, "loyihalar avtomatik yangilandi (100% bajarilgan, 1-sana)",
                  f"{len(renewed)} ta: {', '.join(renewed)}")
        conn.commit()
    conn.close()
    return renewed


def _ensure_prev_month_archived():
    """Oy almashgach (1–5-kunlar) o'tgan oy arxivlanmagan bo'lsa — avtomatik muzlatadi.
    Avval faqat qo'lda tugma bor edi va `/api/cron/monthly-report` hech qayerda
    rejalashtirilmagan edi, shuning uchun oktabr arxivsiz qolgan (2026-11-02)."""
    today = uz_today()
    if today.day > 5:
        return
    prev_ym = (today.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    conn = get_db()
    try:
        if conn.execute("SELECT 1 FROM monthly_archive WHERE ym=?", (prev_ym,)).fetchone():
            return
        snap = _month_snapshot(conn, prev_ym, "Tizim (avtomatik)")
        conn.execute("INSERT INTO monthly_archive (ym, data, net, created_by, created_at) VALUES (?,?,?,?,?)",
                     (prev_ym, json.dumps(snap, ensure_ascii=False), snap["companyNet"], "Tizim (avtomatik)", now_local()))
        log_audit(conn, "Tizim", "oy avtomatik arxivlandi (muzlatildi)", prev_ym)
        conn.commit()
    finally:
        conn.close()


def api_cron_morning_digest():
    """~09:00 da tashqi cron chaqiradi — jamoaga bugungi kun uchun qisqa digest yuboradi."""
    try:
        _ensure_prev_month_archived()
    except Exception:
        import traceback
        traceback.print_exc()
    try:
        return _api_cron_morning_digest_inner()
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"ok": False, "error": str(e)}, 500


def _api_cron_morning_digest_inner():
    today = uz_today()
    if today.weekday() == 6:
        return {"ok": True, "skipped": "yakshanba"}
    tstr = today.isoformat()
    yesterday = (today - datetime.timedelta(days=1)).isoformat()
    conn = get_db()

    def _count(sql, params=()):
        row = conn.execute(sql, params).fetchone()
        return (row["n"] or 0) if row else 0

    bookings = _count(
        "SELECT COUNT(*) AS n FROM studio_bookings WHERE bdate=? "
        "AND (status IS NULL OR status<>'bekor_qilindi')", (tstr,))
    shoots = _count(
        "SELECT COUNT(*) AS n FROM shoots WHERE sdate=? "
        "AND (status IS NULL OR status<>'bekor_qilindi')", (tstr,))
    montaj = _count("SELECT COUNT(*) AS n FROM videos WHERE status IN ('biriktirildi','qaytarildi')")
    qc = _count("SELECT COUNT(*) AS n FROM videos WHERE status='montaj_qilindi'")
    post = _count("SELECT COUNT(*) AS n FROM videos WHERE status='qabul_qilindi'")

    # kecha kun yopmaganlar (ish kuni bo'lsa)
    not_closed = []
    if datetime.date.fromisoformat(yesterday).weekday() != 6:
        not_closed = [nm for nm in DAILY_CLOSE_USERS
                      if not conn.execute("SELECT id FROM daily_close WHERE person=? AND cdate=?",
                                          (nm, yesterday)).fetchone()]

    # Kechikkan montaj — montajchi (egasi) bo'yicha, ism bilan eslatma
    now_dt = uz_now().replace(tzinfo=None)
    ov_rows = [dict(r) for r in conn.execute(
        "SELECT title, editor, project, vtype, assigned_at, due_at, created_at "
        "FROM videos WHERE status IN ('biriktirildi','qaytarildi')").fetchall()]
    overdue_by_ed = {}
    for v in ov_rows:
        dl = _video_deadline_dt(v)
        if dl and now_dt > dl:
            ed = v.get("editor") or "—"
            overdue_by_ed[ed] = overdue_by_ed.get(ed, 0) + 1
    conn.close()

    # Kechikkan loyihalar — rahbar (egasi) bo'yicha
    overdue_by_lead = {}
    for p in api_projects():
        if (not p["fullyDone"]) and p.get("overdue"):
            rsp = p.get("responsible") or "—"
            overdue_by_lead.setdefault(rsp, []).append(p["name"])

    # Oyning 1-sanasi — 100% bajarilgan loyihalarni avtomatik yangilaydi
    # (xato bersa ham kunlik digest baribir yuborilishi kerak — shuning uchun izolyatsiya)
    try:
        renewed_projects = _auto_rollover_completed_projects()
    except Exception:
        import traceback
        traceback.print_exc()
        renewed_projects = []

    lines = ["☀️ <b>Xayrli tong, Kadr jamoasi!</b>", "📅 " + tstr, ""]
    total_shoot = bookings + shoots
    if total_shoot:
        lines.append("🎥 Bugungi syomkalar: <b>" + str(total_shoot) + "</b>")
    lines.append("🎬 Montaj kutmoqda: <b>" + str(montaj) + "</b>")
    lines.append("🔎 Sifat nazorati: <b>" + str(qc) + "</b>")
    lines.append("📷 Joylashga tayyor: <b>" + str(post) + "</b>")
    if not_closed:
        lines.append("")
        lines.append("⚠️ Kecha kun yopmaganlar: <b>" + ", ".join(not_closed) + "</b>")
    # 🔴 Kechikkan ishlar — ism bilan (har kim o'zini ko'rsin, CEO eslatmasin)
    if overdue_by_ed or overdue_by_lead:
        lines.append("")
        lines.append("🔴 <b>Kechikkan ishlar:</b>")
        for ed in sorted(overdue_by_ed, key=lambda k: -overdue_by_ed[k]):
            lines.append(f"• <b>{ed}</b> — {overdue_by_ed[ed]} ta montaj muddati o'tgan 🎬")
        for rsp in sorted(overdue_by_lead, key=lambda k: -len(overdue_by_lead[k])):
            projs = ", ".join(overdue_by_lead[rsp][:4])
            lines.append(f"• <b>{rsp}</b> — kechikkan loyiha: {projs} 📁")
        lines.append("<i>Iltimos, bugun yopib qo'ying.</i>")
    if renewed_projects:
        lines.append("")
        lines.append("🔄 <b>Yangi oy — 100% bajarilgan loyihalar avtomatik yangilandi:</b> " + ", ".join(renewed_projects))
    lines.append("")
    lines.append("Kuningiz barakali o'tsin! 💪")
    send_telegram("\n".join(lines))
    return {"ok": True, "shoots": total_shoot, "montaj": montaj, "qc": qc,
            "post": post, "notClosed": not_closed, "renewedProjects": renewed_projects,
            "overdueMontaj": overdue_by_ed, "overdueProjects": {k: len(v) for k, v in overdue_by_lead.items()}}


# ------------------------------------------------------------
#  KELISH NAZORATI (intizom) — ertalabki kruzhok / qo'lda "Keldim"
# ------------------------------------------------------------
def is_attend_user(user):
    return bool(user) and user["name"] in ATTENDANCE_USERS


def _otpusk_dates_set(conn, person, ym):
    """Shu oyga to'g'ri keladigan, CEO TASDIQLAGAN otpusk kunlari (ISO sana to'plami)."""
    rows = conn.execute(
        "SELECT start_date, end_date FROM otpusk_requests WHERE person=? AND status='approved'",
        (person,)).fetchall()
    out = set()
    for r in rows:
        try:
            sd = datetime.date.fromisoformat(r["start_date"])
            ed = datetime.date.fromisoformat(r["end_date"])
        except (ValueError, TypeError):
            continue
        d = sd
        while d <= ed:
            if d.strftime("%Y-%m") == ym:
                out.add(d.isoformat())
            d += datetime.timedelta(days=1)
    return out


def _forgiven_dates_set(conn, person, ym):
    """CEO alohida kechirgan davomat kechikish/kelmaslik kunlari (ISO sana to'plami)."""
    rows = conn.execute(
        "SELECT adate FROM attendance_forgiven WHERE person=? AND adate LIKE ?",
        (person, ym + "%")).fetchall()
    return {r["adate"] for r in rows}


def _offsite_dates_set(conn, person, ym):
    """WiFi/video talab qilinmaydigan, lekin TO'LIQ o'z vaqtida hisoblanadigan
    kunlar (ISO sana to'plami) — ikki manbadan: (1) shoots jadvalida shu
    kishi operator sifatida rejalashtirilgan kunlar (avtomatik), (2) CEO
    tasdiqlagan bir martalik 'tashqarida' so'rovlari (qo'lda)."""
    out = set()
    shoot_rows = conn.execute(
        "SELECT DISTINCT sdate FROM shoots WHERE operator=? AND sdate LIKE ? AND status='active'",
        (person, ym + "%")).fetchall()
    out.update(r["sdate"] for r in shoot_rows if r["sdate"])
    req_rows = conn.execute(
        "SELECT odate FROM offsite_requests WHERE person=? AND odate LIKE ? AND status='approved'",
        (person, ym + "%")).fetchall()
    out.update(r["odate"] for r in req_rows)
    return out


def _month_attendance_days(conn, name, today):
    """Oy boshidan `today`gacha (yakshanbasiz) har bir ish kunini toifalaydi:
    o'z vaqtida / kech / kelmadi / otpuskda. Tasdiqlangan otpusk kunlari —
    checkin bo'lmasa ham — har doim 'on_time' deb hisoblanadi (jarimasiz,
    Fiksa/Intizomga ham zarar keltirmaydi), lekin alohida ham sanaladi."""
    ym = today.strftime("%Y-%m")
    otpusk = _otpusk_dates_set(conn, name, ym)
    offsite = _offsite_dates_set(conn, name, ym)
    first = _effective_month_start(name, today)
    rows = {r["adate"]: dict(r) for r in conn.execute(
        "SELECT * FROM attendance WHERE person=? AND adate LIKE ?", (name, ym + "%")).fetchall()}
    on_time, late, absent, otp = [], [], [], []
    d = first
    end = _effective_month_end(name, today)
    while d <= end:
        if d.weekday() != 6:
            iso = d.isoformat()
            if iso in otpusk:
                otp.append(iso)
            else:
                r = rows.get(iso)
                if not r:
                    # Syomka/tashqarida kuni (WiFi kerak emas) — real
                    # checkin bo'lmasa ham to'liq o'z vaqtida hisoblanadi.
                    if iso in offsite:
                        on_time.append(iso)
                    else:
                        absent.append(iso)
                elif r["on_time"]:
                    on_time.append(iso)
                else:
                    late.append(iso)
        d += datetime.timedelta(days=1)
    return {"on_time": on_time, "late": late, "absent": absent, "otpusk": otp}


def _ontime_days(conn, name, today):
    """Shu oyda o'z vaqtida kelgan ish kunlari soni. Otpusk kunlari BONUS
    hisoblanmaydi — ular butunlay hisobdan chiqib ketadi (na foyda, na zarar):
    jarima yo'q, lekin Intizom ham qo'shilmaydi (ishga kelmagan)."""
    d = _month_attendance_days(conn, name, today)
    return len(d["on_time"])


def _attended_days(conn, name, today):
    """Shu oyda ishga kelgan kunlar soni (vaqtidan qat'i nazar — Fiksa uchun,
    Intizomdan farqli, kech kelgan kun ham hisobga olinadi). Otpusk kunlari
    kiritilmaydi — ishga kelmagani uchun Fiksa ham hisoblanmaydi."""
    d = _month_attendance_days(conn, name, today)
    return len(d["on_time"]) + len(d["late"])


def _sunday_worked_days(conn, name, today):
    """Shu oyda yakshanba kuni ishga kelib (dumaloq video tashlab) belgilangan
    kunlar ro'yxati — yakshanba oddiy ish kuni emas (_month_attendance_days
    uni butunlay tashlab ketadi), shuning uchun alohida, to'g'ridan-to'g'ri
    `attendance` jadvalidan hisoblanadi."""
    ym = today.strftime("%Y-%m")
    rows = conn.execute(
        "SELECT adate FROM attendance WHERE person=? AND adate LIKE ? AND adate<=?",
        (name, ym + "%", _effective_month_end(name, today).isoformat())).fetchall()
    return [r["adate"] for r in rows if datetime.date.fromisoformat(r["adate"]).weekday() == 6]


def _workdays_in_month(yy, mm):
    """Oydagi 'to'lanadigan' ish kunlari — kunlik stavka maxraji. Haqiqiy
    kalendar kunlari emas, balki BELGILANGAN siyosat (WORKDAYS_PER_MONTH,
    Intizom ham shu bilan hisoblanadi) — shunda Fiksa/bonus kunlik stavkasi
    har doim aniq, yaxlit son bo'ladi (masalan 500 000/25 = 20 000/kun),
    oyning necha kunligiga (28/30/31) qarab o'zgarib turmaydi."""
    return WORKDAYS_PER_MONTH


def _record_attendance(conn, person, source):
    """Bugun uchun birinchi kelishni yozadi. Takror bo'lsa — o'zgartirmaydi."""
    today = uz_today().isoformat()
    ex = conn.execute("SELECT id FROM attendance WHERE person=? AND adate=?", (person, today)).fetchone()
    if ex:
        return None  # bugun allaqachon belgilangan
    now = uz_now()
    ctime = now.strftime("%H:%M")
    on_time = 1 if ctime <= ON_TIME_LIMIT else 0
    conn.execute(
        "INSERT INTO attendance (person, adate, checkin_time, on_time, source) VALUES (?,?,?,?,?)",
        (person, today, ctime, on_time, source),
    )
    tag = "o'z vaqtida" if on_time else "kech"
    log_audit(conn, person, "ishga keldi", f"{ctime} ({tag}, {source})")
    return {"time": ctime, "on_time": on_time}


def _save_last_webhook(update):
    """Diagnostika: oxirgi kelgan xabar xulosasini saqlaydi (nima kelganini ko'rish uchun)."""
    try:
        msg = (update or {}).get("message") or (update or {}).get("edited_message") \
            or (update or {}).get("channel_post") or {}
        frm = msg.get("from") or {}
        summary = {
            "ts": now_local(),
            "username": frm.get("username"),
            "name": frm.get("first_name"),
            "video_note": bool(msg.get("video_note")),
            "video": bool(msg.get("video")),
            "chat_id": (msg.get("chat") or {}).get("id"),
            "thread_id": msg.get("message_thread_id"),
            "keys": list(msg.keys())[:15],
        }
        conn = get_db()
        conn.execute("DELETE FROM settings WHERE skey='last_webhook'")
        conn.execute("INSERT INTO settings (skey, svalue) VALUES ('last_webhook', ?)", (json.dumps(summary),))
        conn.commit()
        conn.close()
    except Exception:
        pass




def api_debug_send_message(b):
    """VAQTINCHALIK: CEO tasdiqlagan bitta martalik matnni guruhga yuboradi
    (Umidning tabrik xabari, Oygulnikidan 1 soat keyin, qo'lda ishga tushiriladi)."""
    text = (b or {}).get("text") or ""
    if not text:
        return {"error": "text kerak"}
    send_telegram(text)
    return {"ok": True}




def api_last_webhook():
    conn = get_db()
    row = conn.execute("SELECT svalue FROM settings WHERE skey='last_webhook'").fetchone()
    conn.close()
    if not row or not row["svalue"]:
        return {"empty": True, "note": "Hali hech qanday xabar kelmagan"}
    try:
        return json.loads(row["svalue"])
    except (ValueError, TypeError):
        return {"empty": True}


def api_webhook_info():
    """Telegram getWebhookInfo — webhook sog'ligi, xatolar, kutayotgan xabarlar."""
    if not TELEGRAM_BOT_TOKEN:
        return {"error": "TELEGRAM_BOT_TOKEN yo'q"}
    try:
        import urllib.request
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getWebhookInfo"
        with urllib.request.urlopen(url, timeout=10) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        return {"error": str(e)}




def api_telegram_webhook(update):
    """Telegram botdan keladigan yangilanishlar. 'ish voxti' topikdagi kruzhok (video_note)
    ma'lum foydalanuvchidan kelsa — o'sha kishi ishga keldi deb belgilanadi."""
    try:
        _save_last_webhook(update)
        msg = (update or {}).get("message") or (update or {}).get("edited_message") or {}
        uname = ((msg.get("from") or {}).get("username") or "").lower()
        chat = msg.get("chat") or {}
        # CEO botga shaxsiy yozganda — chat_id'ni avtomatik ulab qo'yamiz
        # (keyinchalik ertangi kun reja xabarlarini shu yerga yuborish uchun).
        # Aniq CEO_TELEGRAM_USERNAME'dan kelgan xabargina qabul qilinadi —
        # aks holda istalgan begona botga yozib, o'zini CEO deb belgilatib
        # olishi mumkin edi.
        if chat.get("type") == "private" and uname == CEO_TELEGRAM_USERNAME:
            conn = get_db()
            _set_ceo_chat_id(conn, chat.get("id"))
            conn.commit()
            conn.close()
        if not msg.get("video_note"):
            return {"ok": True}
        person = TELEGRAM_ATTEND.get(uname)
        if not person:
            return {"ok": True}
        if not VIDEO_CHECKIN_ENABLED and person not in VIDEO_CHECKIN_EXEMPT:
            return {"ok": True}
        conn = get_db()
        rec = _record_attendance(conn, person, "bot")
        alert_color, alert_text = (None, None)
        if rec and not rec["on_time"] and person not in LATE_SCHEDULE_EXEMPT:
            alert_color, alert_text = _lateness_alert(conn, person, uz_today())
        conn.commit()
        conn.close()
        if rec:
            if rec["on_time"]:
                send_telegram(f"🟢 <b>{person}</b> ishga keldi — {rec['time']} (✅ o'z vaqtida)")
            elif person in LATE_SCHEDULE_EXEMPT:
                # Individual jadval (masalan kun yarmidan/institutdan keyin) —
                # "kech" degan tavsif va jarima ogohlantirishi mos emas.
                send_telegram(f"🟢 <b>{person}</b> ishga keldi — {rec['time']}")
            else:
                send_telegram(f"{alert_color or '🟡'} <b>{person}</b> ishga keldi — {rec['time']} (kech)\n{alert_text or ''}")
    except Exception:
        pass  # webhook hech qachon xato qaytarmasligi kerak
    return {"ok": True}


def api_geofence_ping(token, event, extra=None):
    """iPhone 'Shortcuts' avtomatlashtiruvidan keladi — telefon studiya
    hududiga kirganda (Arrive) chaqiriladi. Token orqali shaxs aniqlanadi,
    auth header shart emas (webhook)."""
    person = GEOFENCE_TOKENS.get(token or "")
    if not person:
        return {"ok": True}
    if event == "status":
        # Faqat o'qish — hech narsani o'zgartirmaydi. Sinovdan oldin bugungi
        # yozuv bor-yo'qligini xavfsiz tekshirish uchun.
        conn = get_db()
        row = conn.execute(
            "SELECT person, adate, checkin_time, on_time, source FROM attendance WHERE person=? AND adate=?",
            (person, uz_today().isoformat())).fetchone()
        conn.close()
        return {"ok": True, "today": dict(row) if row else None}
    if event == "reset":
        # Faqat pilot-sinov davri uchun: bugungi yozuvni tozalab qayta
        # sinash imkonini beradi (o'zining tokeni bilan, faqat bugungi kun).
        conn = get_db()
        conn.execute("DELETE FROM attendance WHERE person=? AND adate=?", (person, uz_today().isoformat()))
        conn.commit()
        conn.close()
        return {"ok": True, "reset": person}
    if event == "set":
        # Faqat pilot-sinov davri uchun: sinovdan keyin asl (to'g'ri) yozuvni
        # aniq qiymatlar bilan tiklash (CEO curl orqali, extra=time,on_time,source).
        ctime, on_time_s, source = (extra or ("", "1", "bot"))
        conn = get_db()
        today = uz_today().isoformat()
        conn.execute("DELETE FROM attendance WHERE person=? AND adate=?", (person, today))
        conn.execute(
            "INSERT INTO attendance (person, adate, checkin_time, on_time, source) VALUES (?,?,?,?,?)",
            (person, today, ctime, 1 if on_time_s == "1" else 0, source),
        )
        conn.commit()
        conn.close()
        return {"ok": True, "restored": person, "time": ctime}
    if event != "arrive":
        return {"ok": True}
    conn = get_db()
    rec = _record_attendance(conn, person, "geofence")
    alert_color, alert_text = (None, None)
    if rec and not rec["on_time"] and person not in LATE_SCHEDULE_EXEMPT:
        alert_color, alert_text = _lateness_alert(conn, person, uz_today())
    conn.commit()
    conn.close()
    if rec:
        if rec["on_time"]:
            send_telegram(f"📍 <b>{person}</b> ishga keldi — {rec['time']} (GPS, avtomatik ✅)")
        elif person in LATE_SCHEDULE_EXEMPT:
            send_telegram(f"📍 <b>{person}</b> ishga keldi — {rec['time']} (GPS, avtomatik)")
        else:
            send_telegram(f"📍 <b>{person}</b> ishga keldi — {rec['time']} (GPS, avtomatik, kech)\n{alert_text or ''}")
    return {"ok": True}


def _attend_month(conn, name, today):
    ym = today.strftime("%Y-%m")
    rows = {r["adate"]: dict(r) for r in conn.execute(
        "SELECT * FROM attendance WHERE person=? AND adate LIKE ?", (name, ym + "%")).fetchall()}
    tstr = today.isoformat()
    t = rows.get(tstr)
    d = _month_attendance_days(conn, name, today)
    on_time, late, absent, otpusk = len(d["on_time"]), len(d["late"]), len(d["absent"]), len(d["otpusk"])
    denom = on_time + late + absent  # otpusk kunlari % hisobiga kirmaydi (jarimasiz)
    pct = round(100 * on_time / denom) if denom else 100
    att_pen, _ = _attendance_penalty(conn, name, today)
    warn_color, warn_text = _lateness_alert(conn, name, today)
    brief_missed = _brief_missing_days(conn, name, today) if name in ATTENDANCE_USERS else []
    # Intizom maoshda faqat SALARY'da "Intizom" komponenti bor xodimlarda (Xayrulloh, Fazliddin kabilarda yo'q)
    has_intizom = "Intizom" in ((SALARY.get(name) or {}).get("som") or {})
    # Intizom — faqat brifi yozilgan o'z vaqtidagi kunlar (maosh bilan bir xil qoida)
    intizom_days = len([x for x in d["on_time"] if x not in set(brief_missed)])
    brief_raw = [dict(r) for r in conn.execute(
        "SELECT for_date, submitted_at FROM daily_briefs WHERE person=? AND for_date LIKE ? ORDER BY for_date",
        (name, ym[:4] + "%")).fetchall()] if name in ATTENDANCE_USERS else []
    return {
        "name": name, "onTimeDays": on_time, "lateDays": late, "absentDays": absent,
        "otpuskDays": otpusk, "pct": pct,
        "todayIn": bool(t), "todayTime": (t["checkin_time"] if t else None),
        "todayOnTime": (bool(t["on_time"]) if t else None),
        "intizom": min(intizom_days * INTIZOM_PER_DAY, INTIZOM_FULL) if has_intizom else 0,
        "hasIntizom": has_intizom,
        "attendancePenalty": att_pen,
        "warnColor": warn_color, "warnText": warn_text,
        "briefMissedDates": brief_missed,
        "briefRaw": brief_raw,
    }


def api_attendance(user):
    conn = get_db()
    today = uz_today()
    am = is_attend_user(user) and user["name"] in _office_roster(today)
    res = {"today": today.isoformat(), "limit": ON_TIME_LIMIT, "amAttend": am}
    if am:
        res["me"] = _attend_month(conn, user["name"], today)
    if user["role"] == "ceo":
        res["overview"] = [_attend_month(conn, nm, today) for nm in _office_roster(today)]
    conn.close()
    return res


def api_clear_attendance(user, b):
    """CEO — noto'g'ri belgilangan kelishni tozalaydi (person + sana)."""
    person = b.get("person") or ""
    adate = b.get("date") or uz_today().isoformat()
    conn = get_db()
    conn.execute("DELETE FROM attendance WHERE person=? AND adate=?", (person, adate))
    log_audit(conn, user["name"], "kelishni tozaladi", f"{person} · {adate}")
    conn.commit()
    conn.close()
    return {"ok": True}


def api_forgive_attendance(user, b):
    """CEO — davomat kechikish/kelmaslik jarimasini kechiradi.
    `date` berilsa — FAQAT o'sha bitta kun kechiriladi. Berilmasa — hozircha
    jarimaga sanaladigan (shu vaqtgacha to'plangan) barcha kunlar bir yo'la
    kechiriladi. Ikkala holatda ham bu — FAQAT o'tmishga tegishli: bundan
    keyingi yangi kechikish/kelmaslik kunlari bunga kirmaydi, qayta hisoblana
    boshlaydi (butun oy uchun abadiy kechirilmaydi)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    if person not in ATTENDANCE_USERS:
        return {"error": "Xodim topilmadi"}, 400
    conn = get_db()
    today = uz_today()
    date_str = (b.get("date") or "").strip()
    if date_str:
        try:
            datetime.date.fromisoformat(date_str)
        except ValueError:
            conn.close()
            return {"error": "Sana noto'g'ri"}, 400
        dates = [date_str]
    else:
        _, late_counted = _attendance_penalty(conn, person, today)
        dates = late_counted
    for d in dates:
        ex = conn.execute("SELECT id FROM attendance_forgiven WHERE person=? AND adate=?", (person, d)).fetchone()
        if not ex:
            conn.execute(
                "INSERT INTO attendance_forgiven (person, adate, created_by, created_at) VALUES (?,?,?,?)",
                (person, d, user["name"], now_local()))
    log_audit(conn, user["name"], "davomat jarimasini kechirdi", f"{person} · {', '.join(dates) if dates else 'kun yoʻq'}")
    conn.commit()
    conn.close()
    return {"ok": True, "person": person, "forgivenDates": dates}


def api_unforgive_attendance(user, b):
    """CEO — avval kechirilgan aniq bir kunni qaytadan jarimaga sanaladigan
    holatga qaytaradi (kechirishni bekor qiladi, faqat o'sha bitta kun uchun)."""
    if user["role"] != "ceo":
        return {"error": "Ruxsat yo'q"}, 403
    person = (b.get("person") or "").strip()
    date_str = (b.get("date") or "").strip()
    if not person or not date_str:
        return {"error": "Xodim va sana kerak"}, 400
    conn = get_db()
    conn.execute("DELETE FROM attendance_forgiven WHERE person=? AND adate=?", (person, date_str))
    log_audit(conn, user["name"], "davomat kechirimini bekor qildi", f"{person} · {date_str}")
    conn.commit()
    conn.close()
    return {"ok": True, "person": person, "date": date_str}


def api_setup_webhook(user):
    """CEO — botning webhook manzilini Telegramga ro'yxatdan o'tkazadi."""
    base = os.environ.get("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    if not base:
        return {"error": "RENDER_EXTERNAL_URL topilmadi (Render env)"}
    if not TELEGRAM_BOT_TOKEN:
        return {"error": "TELEGRAM_BOT_TOKEN sozlanmagan"}
    hook = f"{base}/api/telegram/webhook"
    try:
        import urllib.request
        import urllib.parse
        api_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/setWebhook"
        data = urllib.parse.urlencode({
            "url": hook,
            "allowed_updates": json.dumps(["message", "edited_message"]),
        }).encode()
        with urllib.request.urlopen(api_url, data=data, timeout=10) as r:
            res = json.loads(r.read().decode())
        return {"ok": res.get("ok", False), "webhook": hook, "telegram": res}
    except Exception as e:
        return {"error": str(e), "webhook": hook}


# ------------------------------------------------------------
#  HTTP Handler
# ------------------------------------------------------------
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8", ".json": "application/json",
    ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon",
}


# PROXY REJIMI: PROXY_TARGET env o'rnatilsa (faqat ESKI Oregon xizmatda), bu xizmat hamma so'rovni
# o'sha manzilga (Frankfurt'dagi asosiy xizmatga) uzatadi — eski havola (telefonlar, cron, webhook)
# o'zgarmaydi, bazaga esa asosiy xizmat yaqin masofadan murojaat qiladi. Env bo'lmasa — oddiy ish rejimi.
PROXY_TARGET = os.environ.get("PROXY_TARGET", "").strip().rstrip("/")
_PROXY_SKIP = {"host", "connection", "content-length", "accept-encoding", "transfer-encoding", "keep-alive",
               "upgrade", "te", "trailer", "proxy-authorization", "proxy-authenticate"}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None   # yo'naltirishni o'zimiz kuzatmaymiz — mijozga o'z holicha uzatamiz


_PROXY_OPENER = urllib.request.build_opener(_NoRedirect)


def _ping_proxy_target():
    try:
        _PROXY_OPENER.open(urllib.request.Request(PROXY_TARGET + "/api/ping"), timeout=60).read()
    except Exception:
        pass


def _db_error_info():
    """Bazaga ulanishni sinaydi. (ok, ma'lumot) — parol/maxfiy qismlarsiz."""
    info = {"engine": "postgres" if IS_PG else "sqlite", "databaseUrlSet": bool(DATABASE_URL)}
    if IS_PG:
        host = ""
        try:
            host = (urlparse(DATABASE_URL).hostname or "").lower()
        except Exception:
            pass
        info["dbProvider"] = ("neon" if "neon.tech" in host else "render" if "render.com" in host else
                              "supabase" if "supabase" in host else "boshqa" if host else "noma'lum")
    # Qaysi xizmat javob berayotgani va sozlamalar mavjudligi (qiymatlarsiz, faqat bor/yo'qligi)
    info["service"] = os.environ.get("RENDER_SERVICE_NAME", "")
    info["envPresent"] = {k: bool(os.environ.get(k)) for k in
                          ("DATABASE_URL", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "OPENAI_API_KEY", "CRM_TOPIC_ID")}
    t0 = time.time()
    try:
        conn = get_db()
        conn.execute("SELECT 1").fetchone()
        # bazaga bitta so'rovning o'rtacha vaqti (server↔baza masofasi): Oregon↔Frankfurt ~150ms, bir regionda ~1-5ms
        t1 = time.time()
        for _ in range(3):
            conn.execute("SELECT 1").fetchone()
        info["queryMs"] = round((time.time() - t1) / 3 * 1000, 1)
        conn.close()
        info["ok"] = True
    except Exception as e:
        msg = re.sub(r"postgres(ql)?://\S+", "<url>", str(e))
        msg = re.sub(r"password=\S+", "password=***", msg)
        info.update({"ok": False, "error": type(e).__name__, "message": msg[:1800]})
    info["ms"] = int((time.time() - t0) * 1000)
    return info


class Handler(BaseHTTPRequestHandler):
    def _guarded(self, fn):
        """Kutilmagan xato (masalan baza ulanmasa) — 502 emas, tushunarli JSON javob."""
        try:
            fn()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            import traceback
            traceback.print_exc()
            name = type(e).__name__
            db_down = name in ("OperationalError", "InterfaceError", "PoolTimeout") or "psycopg" in type(e).__module__
            try:
                if db_down:
                    self._json({"error": "Baza vaqtincha ishlamayapti (ulanib bo'lmadi). Birozdan keyin urinib ko'ring.", "kind": "db_down"}, 503)
                else:
                    self._json({"error": "Server xatosi. Qayta urinib ko'ring.", "kind": name}, 500)
            except Exception:
                pass

    def do_GET(self):
        self._guarded((lambda: self._proxy("GET")) if PROXY_TARGET else self._do_GET)

    def do_OPTIONS(self):
        # CORS preflight — faqat ochiq sayt formasi uchun
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        self._guarded((lambda: self._proxy("POST")) if PROXY_TARGET else self._do_POST)

    def do_PUT(self):
        self._guarded((lambda: self._proxy("PUT")) if PROXY_TARGET else self._do_PUT)

    def do_DELETE(self):
        self._guarded((lambda: self._proxy("DELETE")) if PROXY_TARGET else self._do_DELETE)

    def _proxy(self, method):
        """Asosiy (Frankfurt) xizmatga to'liq shaffof uzatish: usul, yo'l, sarlavhalar, tana, status, javob."""
        path = urlparse(self.path).path
        if method == "GET" and path == "/api/ping":
            # Keep-alive: o'zimiz javob beramiz; kunduzi (06:00–24:00 Toshkent) asosiy xizmatni ham uyg'otamiz,
            # tunda esa uxlashiga yo'l qo'yamiz (bepul reja soatlarini tejash uchun)
            if 6 <= uz_now().hour < 24:
                threading.Thread(target=_ping_proxy_target, daemon=True).start()
            return self._json({"ok": True, "proxy": True, "ts": now_local()})
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n > 0 else None
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in _PROXY_SKIP}
        hdrs["Accept-Encoding"] = "identity"
        # Asl mijoz IP saqlanadi (sayt formasi IP-limiti hamma uchun bitta bo'lib qolmasin)
        hdrs["X-Forwarded-For"] = self.headers.get("X-Forwarded-For") or self.client_address[0]
        req = urllib.request.Request(PROXY_TARGET + self.path, data=body, headers=hdrs, method=method)
        try:
            resp = _PROXY_OPENER.open(req, timeout=95)
        except urllib.error.HTTPError as e:
            resp = e            # 4xx/5xx/3xx — o'z holicha uzatamiz
        except Exception:
            return self._json({"error": "Asosiy server vaqtincha javob bermayapti. Birozdan keyin urinib ko'ring.",
                               "kind": "proxy_down"}, 502)
        data = resp.read()
        code = getattr(resp, "status", None) or resp.code
        self.send_response(code)
        for k, v in resp.headers.items():
            if k.lower() in _PROXY_SKIP or k.lower() in ("server", "date"):
                continue
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Proxied-By", "kadr-media")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, data, code=200):
        # Funksiya ({...}, kod) tuple qaytarsa — statusni ajratamiz (xato javoblari uchun).
        if isinstance(data, tuple) and len(data) == 2 and isinstance(data[1], int):
            data, code = data
        # default=str — Postgres'dan keladigan sana-vaqt (datetime) obyektlarini
        # matnga aylantiradi, aks holda JSON serializatsiya xato beradi.
        body = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if getattr(self, "_cors", False):
            self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def _serve_static(self, path):
        if path == "/" or path == "":
            path = "/index.html"
        safe = os.path.normpath(path).lstrip("/")
        full = os.path.join(PUBLIC_DIR, safe)
        if safe == "ofis":   # virtual ofis sahifasi (nisbiy fayllari uchun oxirida / kerak)
            if not path.endswith("/"):
                self.send_response(302)
                self.send_header("Location", "/ofis/")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            full = os.path.join(full, "index.html")
        if not full.startswith(PUBLIC_DIR) or not os.path.isfile(full):
            full = os.path.join(PUBLIC_DIR, "index.html")  # SPA fallback
        ext = os.path.splitext(full)[1]
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        if safe.startswith("ofis/vendor/"):   # 3D kutubxona o'zgarmaydi: telefonda har safar qayta yuklanmasin
            self.send_header("Cache-Control", "public, max-age=2592000")
        self.end_headers()
        self.wfile.write(data)

    def _auth(self):
        return user_from_token(self.headers.get("X-Token", ""))

    @staticmethod
    def _int(s):
        try:
            return int(s)
        except (ValueError, TypeError):
            return None

    def _forbid(self):
        return self._json({"error": "Ruxsat yo'q"}, 403)

    def _cron_guard(self, path):
        """Cron/telegram GET'larini himoya qiladi. CRON_SECRET env o'rnatilmagan bo'lsa
        eski xatti-harakat saqlanadi (cron-job.org uzilmaydi). O'rnatilgach token
        (?token= yoki X-Cron-Token) majburiy."""
        secret = os.environ.get("CRON_SECRET", "").strip()
        if not secret:
            return True
        if not (path.startswith("/api/cron/") or path in ("/api/telegram/test", "/api/telegram/digest")):
            return True
        qs = parse_qs(urlparse(self.path).query or "")
        given = (qs.get("token") or [""])[0] or (self.headers.get("X-Cron-Token") or "")
        return hmac.compare_digest(given.encode(), secret.encode())

    def _do_GET(self):
        path = urlparse(self.path).path
        if not self._cron_guard(path):
            return self._forbid()
        # --- Ochiq (auth shart emas) ---
        if path == "/api/ping":
            # Serverni uxlatmaslik uchun yengil ping (bazaga tegmaydi)
            return self._json({"ok": True, "ts": now_local()})
        if path == "/api/health":
            return self._json(_db_error_info())
        if path == "/api/tiers":
            return self._json(api_tiers())
        if path == "/api/ranks":
            return self._json(api_ranks())
        if path == "/api/telegram/test":
            return self._json(api_telegram_test())
        if path == "/api/telegram/digest":
            return self._json(api_telegram_digest())
        if path == "/api/cron/daily-check":
            return self._json(api_cron_daily_check())
        if path == "/api/cron/kassa-check":
            return self._json(api_cron_kassa_check())
        if path == "/api/cron/inactive-projects":
            return self._json(api_cron_inactive_projects())
        if path == "/api/cron/deadline-check":
            return self._json(api_cron_deadline_check())
        if path == "/api/cron/morning-digest":
            return self._json(api_cron_morning_digest())
        if path == "/api/cron/backstage-check":
            return self._json(api_cron_backstage_check())
        if path == "/api/cron/service-check":
            return self._json(api_cron_service_check())
        if path == "/api/cron/brief-check":
            return self._json(api_cron_brief_check())
        if path == "/api/cron/absence-check":
            return self._json(api_cron_absence_check())
        if path == "/api/cron/crm-followup-check":
            return self._json(api_cron_crm_followup_check())
        if path == "/api/cron/planyorka-check":
            return self._json(api_cron_planyorka_check())
        if path == "/api/cron/monthly-report":
            return self._json(api_cron_monthly_report())
        if path == "/api/geofence":
            qs = parse_qs(urlparse(self.path).query or "")
            token = (qs.get("token") or [""])[0]
            event = (qs.get("event") or [""])[0]
            extra = (
                (qs.get("time") or [""])[0],
                (qs.get("on_time") or ["1"])[0],
                (qs.get("source") or ["bot"])[0],
            )
            return self._json(api_geofence_ping(token, event, extra))
        if path == "/api/studio/timelapse-pending":
            token = (parse_qs(urlparse(self.path).query or "").get("token") or [""])[0]
            return self._json(api_studio_timelapse_pending(token))
        if not path.startswith("/api/"):
            return self._serve_static(path)

        # --- Auth talab qilinadi ---
        if path == "/api/ofis":
            user = _ofis_user(self.headers.get("X-Token", ""))
            return self._json(*(api_ofis(user) if user else ({"error": "Avtorizatsiya kerak"}, 401)))
        user = self._auth()
        if not user:
            return self._json({"error": "Avtorizatsiya kerak"}, 401)
        seg = [s for s in path.split("/") if s]
        role = user["role"]
        show_all = "all=1" in (urlparse(self.path).query or "")

        if path == "/api/me":
            return self._json(public_user(user))
        if path == "/api/telegram/last":
            return self._forbid() if role != "ceo" else self._json(api_last_webhook())
        if path == "/api/telegram/webhook-info":
            return self._forbid() if role != "ceo" else self._json(api_webhook_info())
        if path == "/api/team":
            return self._json(api_team())
        if path == "/api/clients":
            return self._json(api_clients())
        if path == "/api/projects":
            return self._json(visible_projects(user, show_all))
        if path == "/api/stats":
            return self._json(api_stats(user, show_all))
        if path == "/api/scripts":
            return self._json(api_scripts(user, show_all))
        if path == "/api/script-stats":
            return self._json(api_script_stats())
        if path == "/api/videos":
            return self._json(api_videos(user, show_all))
        if path == "/api/my-tasks":
            return self._json(api_my_tasks(user))
        if path == "/api/qc":
            return self._forbid() if not is_qc_approver(user) else self._json(api_qc(user))
        if path == "/api/payments":
            return self._json(api_payments(user))
        if path == "/api/cabinet":
            return self._json(api_editor_cabinet(user))
        if path == "/api/editors":
            return self._forbid() if role not in APPROVER_ROLES else self._json(api_editors(user))
        if path == "/api/audit":
            return self._forbid() if role not in ADMIN_ROLES else self._json(api_audit())
        if path == "/api/attendance/range":
            if role != "ceo":
                return self._forbid()
            qs = parse_qs(urlparse(self.path).query or "")
            f = (qs.get("from") or [""])[0]
            t = (qs.get("to") or [""])[0]
            if not f or not t:
                return self._json({"error": "from/to kerak"}, 400)
            conn = get_db()
            rows = [dict(r) for r in conn.execute(
                "SELECT person, adate, checkin_time, on_time, source FROM attendance "
                "WHERE adate>=? AND adate<=? ORDER BY person, adate", (f, t)).fetchall()]
            conn.close()
            return self._json({"from": f, "to": t, "limit": ON_TIME_LIMIT,
                                "people": list(ATTENDANCE_USERS), "rows": rows})
        if path == "/api/cash/day-detail":
            if not can_cash(user):
                return self._forbid()
            qs = parse_qs(urlparse(self.path).query or "")
            d = (qs.get("date") or [""])[0]
            if not d:
                return self._json({"error": "date kerak"}, 400)
            return self._json(api_cash_day_detail(d))
        if path == "/api/finance":
            return self._forbid() if role != "ceo" else self._json(api_finance())
        if path == "/api/cashflow":
            return self._forbid() if role != "ceo" else self._json(api_cashflow(user))
        if path == "/api/cashflow/payments":
            if role != "ceo":
                return self._forbid()
            project = (parse_qs(urlparse(self.path).query).get("project") or [""])[0]
            return self._json(api_client_payments(user, project))
        if path == "/api/advisor":
            return self._forbid() if role != "ceo" else self._json(api_advisor(user))
        if path == "/api/cash/today":
            return self._forbid() if not can_cash(user) else self._json(api_cash_today(user))
        if path == "/api/cash/history":
            return self._forbid() if not can_cash(user) else self._json(api_cash_history(user))
        if path == "/api/cash/day":
            date = (parse_qs(urlparse(self.path).query).get("date") or [""])[0]
            return self._forbid() if not can_cash(user) else self._json(api_cash_day(user, date))
        if path == "/api/finance/image":
            if not can_cash(user):
                return self._forbid()
            iid = self._int((parse_qs(urlparse(self.path).query).get("id") or ["0"])[0])
            return self._json(api_finance_image(user, iid))
        if path == "/api/control-center":
            return self._forbid() if role not in ("ceo", "coordinator", "lead") else self._json(api_control_center(user))
        if path == "/api/late-videos":
            return self._forbid() if role != "ceo" else self._json(api_late_videos(user))
        if path == "/api/archives":
            return self._forbid() if role != "ceo" else self._json(api_archives(user))
        if path == "/api/project-periods":
            pid = self._int((parse_qs(urlparse(self.path).query).get("pid") or [""])[0])
            return self._json(api_project_periods(user, pid))
        if path == "/api/archive":
            ym = (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]
            return self._forbid() if role != "ceo" else self._json(api_archive_get(user, ym))
        if path == "/api/income-ledger":
            return self._forbid() if role != "ceo" else self._json(api_income_ledger(user))
        if path == "/api/studio":
            return self._forbid() if not can_view_studio(user) else self._json(api_studio(user))
        if path == "/api/studio/finance":
            return self._forbid() if not can_edit_studio(user) else self._json(api_studio_finance(user))
        if path == "/api/studio/expenses":
            return self._forbid() if not can_edit_studio(user) else self._json(api_studio_expenses(user))
        if path == "/api/budget":
            if role != "ceo" and not _is_budget_user(user["name"]):
                return self._forbid()
            return self._json(api_budget(user))
        if path == "/api/shoots":
            return self._forbid() if role not in APPROVER_ROLES else self._json(api_shoots(user, show_all))
        if path == "/api/brief/today":
            return self._json(api_brief_today(user))
        if path == "/api/playbooks":
            return self._json(api_playbooks(user))
        if path == "/api/scenarist":
            return self._forbid() if not is_scenarist(user) else self._json(api_scenarist(user))
        if path == "/api/reports/overview":
            return self._json(api_report_overview(user, (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]))
        if path == "/api/reports/month":
            q = parse_qs(urlparse(self.path).query)
            return self._json(api_report_month(user, (q.get("client") or [""])[0], (q.get("ym") or [""])[0]))
        if path == "/api/reports/agreement":
            return self._json(api_report_agreement_get(user, (parse_qs(urlparse(self.path).query).get("client") or [""])[0]))
        if path == "/api/penalties":
            ym = (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]
            res = api_penalties(user, ym)
            return self._json(*res) if isinstance(res, tuple) else self._json(res)
        if path == "/api/payroll":
            if role != "ceo" and user["name"] not in SALARY:
                return self._forbid()
            ym = (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]
            return self._json(api_payroll(user, ym))
        if path == "/api/creative":
            return self._json(api_creative(user))
        if path == "/api/goals":
            return self._json(api_goals(user))
        if path == "/api/promo":
            return self._json(api_promo(user))
        if path == "/api/admin/monthly-report-preview":
            if role != "ceo":
                return self._forbid()
            ym = (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]
            return self._json(api_admin_monthly_report_preview(user, ym))
        if path == "/api/admin/backstage-unpenalize":
            if role != "ceo":
                return self._forbid()
            date_str = (parse_qs(urlparse(self.path).query).get("date") or [""])[0]
            return self._json(api_admin_unpenalize_backstage(user, date_str))
        if path == "/api/admin/planyorka-unpenalize":
            if role != "ceo":
                return self._forbid()
            date_str = (parse_qs(urlparse(self.path).query).get("date") or [""])[0]
            return self._json(api_admin_unpenalize_planyorka(user, date_str))
        if path == "/api/payroll/my-history":
            return self._json(api_my_salary_history(user))
        if path == "/api/crm/leads":
            stage = (parse_qs(urlparse(self.path).query).get("stage") or [""])[0]
            return self._json(api_list_leads(user, stage))
        if len(seg) == 4 and seg[1] == "crm" and seg[2] == "leads":
            lid = self._int(seg[3])
            res = api_get_lead(user, lid) if lid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if path == "/api/crm/stats":
            return self._json(api_crm_stats(user))
        if path == "/api/daily":
            if not is_daily_user(user) and role != "ceo":
                return self._forbid()
            return self._json(api_daily(user))
        if path == "/api/checklist":
            person = (parse_qs(urlparse(self.path).query).get("person") or [""])[0]
            return self._json(api_checklist_get(user, person))
        if path == "/api/tasks":
            q = parse_qs(urlparse(self.path).query)
            return self._json(api_assigned_list(user, (q.get("person") or [""])[0], (q.get("date") or [""])[0]))
        if path == "/api/month-stats":
            if role not in APPROVER_ROLES:
                return self._forbid()
            ym = (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]
            return self._json(api_month_stats(user, ym))
        if path == "/api/shoot-stats":
            ym = (parse_qs(urlparse(self.path).query).get("ym") or [""])[0]
            return self._json(api_shoot_stats(user, ym))
        if path == "/api/leaderboard":
            if role not in APPROVER_ROLES:
                return self._forbid()
            return self._json(api_leaderboard(user))
        if path == "/api/charity":
            return self._forbid() if not is_charity_user(user) else self._json(api_charity(user))
        if path == "/api/safari-wallet":
            return self._forbid() if role != "ceo" else self._json(api_safari_wallet(user))
        if path == "/api/attendance":
            if not is_attend_user(user) and role != "ceo":
                return self._forbid()
            return self._json(api_attendance(user))
        if path == "/api/otpusk":
            if not is_attend_user(user) and role != "ceo":
                return self._forbid()
            return self._json(api_otpusk_list(user))
        if path == "/api/offsite":
            if not is_attend_user(user) and role != "ceo":
                return self._forbid()
            return self._json(api_offsite_list(user))
        if path == "/api/planyorka":
            if user["name"] != PLANYORKA_PERSON and role != "ceo":
                return self._forbid()
            return self._json(api_planyorka_status(user))
        if path == "/api/smm":
            if not is_smm_user(user) and role != "ceo":
                return self._forbid()
            return self._json(api_smm(user))
        if path == "/api/file-archive/today":
            return self._json(api_file_archive_today(user))
        if len(seg) == 4 and seg[1] == "scripts" and seg[3] == "versions":
            sid = self._int(seg[2])
            return self._json(api_script_versions(sid)) if sid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "projects":
            pid = self._int(seg[2])
            row = api_get_project(pid) if pid else None
            return self._json(row) if row else self._json({"error": "Topilmadi"}, 404)
        return self._json({"error": "Topilmadi"}, 404)

    def _do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/login":
            res = api_login(self._body())
            return self._json(res) if res else self._json({"error": "Login yoki parol noto'g'ri"}, 401)
        # Telegram webhook — ochiq (bot chaqiradi, auth yo'q)
        if path == "/api/telegram/webhook":
            return self._json(api_telegram_webhook(self._body()))
        # Premium landing sayt formasi — ochiq (CORS, auth yo'q)
        # AI operator Madina (ElevenLabs) — o'z tokeni / HMAC imzosi bilan
        if path == "/api/ai-operator/tool":
            k = (parse_qs(urlparse(self.path).query).get("k") or [""])[0]
            return self._json(api_ai_operator_tool(k, self._body()))
        if path == "/api/ai-operator/post-call":
            n = min(int(self.headers.get("Content-Length") or 0), 5_000_000)
            raw = self.rfile.read(n) if n else b""
            return self._json(api_ai_operator_post_call(raw, self.headers.get("ElevenLabs-Signature", "")))
        # Kadr Studio Meta lid-forma (Make.com) — o'z tokeni bilan
        if path == "/api/integrations/studio-lead":
            k = (parse_qs(urlparse(self.path).query).get("k") or [""])[0]
            return self._json(api_studio_lead(k, self._body()))
        if path == "/api/public/lead":
            self._cors = True
            ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
            return self._json(api_public_lead(self._body(), ip))
        # Kadr Jarvis OS (mini PC) — o'z tokeni bilan, sessiya auth shart emas
        if path == "/api/studio/timelapse-done":
            b0 = self._body()
            return self._json(api_studio_timelapse_done(b0.get("token") or "", b0))
        if path == "/api/studio/timelapse-upload":
            b0 = self._body()
            return self._json(api_studio_timelapse_upload(b0.get("token") or "", b0))

        user = self._auth()
        if not user:
            return self._json({"error": "Avtorizatsiya kerak"}, 401)
        b = self._body()
        if path == "/api/ofis/kor":
            res, code = api_ofis_kor(user, b)
            return self._json(res, code)
        seg = [s for s in path.split("/") if s]
        r = user["role"]

        if path == "/api/logout":
            return self._json(api_logout(self.headers.get("X-Token", "")))
        if path == "/api/change-password":
            return self._json(api_change_password(user, b))
        if path == "/api/avatar":
            return self._json(api_set_avatar(user, b))
        if path == "/api/projects/reset-stats":
            return self._json(api_reset_project_stats(user))
        if len(seg) == 4 and seg[1] == "projects" and seg[3] == "reset":
            pid = self._int(seg[2])
            return self._json(api_reset_single_project(user, pid)) if pid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "projects" and seg[3] == "freeze":
            pid = self._int(seg[2])
            return self._json(api_toggle_freeze(user, pid)) if pid else self._json({"error": "Topilmadi"}, 404)
        if path == "/api/archive":
            return self._json(api_archive_month(user, b))
        if path == "/api/admin/monthly-report-send":
            return self._json(api_admin_monthly_report_send(user, (b or {}).get("ym")))
        if path == "/api/promo/manual":
            return self._json(api_promo_manual_submit(user, b or {}))
        if path == "/api/promo/credit":
            return self._json(api_promo_credit_add(user, b or {}))
        if len(seg) == 4 and seg[1] == "promo" and seg[2] == "manual" and seg[3].isdigit():
            return self._json(api_promo_manual_decide(user, int(seg[3]), b or {}))
        if len(seg) == 4 and seg[1] == "promo" and seg[2] == "credit" and seg[3].isdigit():
            return self._json(api_promo_credit_update(user, int(seg[3]), b or {}))
        if len(seg) == 4 and seg[1] == "goals" and seg[2] == "credit":
            gid = self._int(seg[3])
            return self._json(api_goal_credit(user, gid, b or {})) if gid else self._json({"error": "Topilmadi"}, 404)
        if path == "/api/creative/ideas":
            return self._json(api_creative_submit(user, b or {}))
        if len(seg) == 5 and seg[1] == "creative" and seg[2] == "ideas" and seg[4] in ("decide", "used", "delete"):
            iid = self._int(seg[3])
            if not iid:
                return self._json({"error": "Topilmadi"}, 404)
            if seg[4] == "decide":
                return self._json(api_creative_decide(user, iid, b or {}))
            if seg[4] == "used":
                return self._json(api_creative_used(user, iid, b or {}))
            return self._json(api_creative_delete(user, iid))
        if path == "/api/debug/send-message":
            return self._forbid() if r != "ceo" else self._json(api_debug_send_message(b))
        if path == "/api/editors/recompute":
            return self._json(api_recompute_editor(user, (b.get("editor") or "").strip()))
        if path == "/api/videos/backfill":
            return self._json(api_backfill_videos(user, b))
        if path == "/api/videos/set-project":
            return self._json(api_set_video_project(user, b))
        if path == "/api/penalty/waive":
            return self._json(api_waive_penalty(user, b))
        if path == "/api/otpusk/request":
            return self._json(api_request_otpusk(user, b))
        if path == "/api/otpusk/decide":
            return self._json(api_otpusk_decide(user, b))
        if path == "/api/offsite/request":
            return self._json(api_request_offsite(user, b))
        if path == "/api/offsite/decide":
            return self._json(api_offsite_decide(user, b))
        if path == "/api/videos/clear-post-queue":
            return self._json(api_clear_post_queue(user, b))
        if path == "/api/attendance/forgive":
            return self._json(api_forgive_attendance(user, b))
        if path == "/api/attendance/unforgive":
            return self._json(api_unforgive_attendance(user, b))
        if path == "/api/planyorka/confirm":
            return self._json(api_confirm_planyorka(user))
        if path == "/api/reels-quota/forgive":
            return self._json(api_forgive_reels_quota(user, b))
        if path == "/api/cash/expense":
            return self._json(api_cash_expense(user, b))
        if path == "/api/cash/close":
            return self._json(api_cash_close(user, b))
        if path == "/api/playbooks":
            return self._json(api_playbook_save(user, b))
        if path == "/api/onboarding":
            return self._json(api_onboarding_tick(user, b))
        if path == "/api/projects":
            if r not in APPROVER_ROLES:
                return self._forbid()
            b["_actor"] = user["name"]
            return self._json(api_create_project(b), 201)
        if path == "/api/crm/leads":
            return self._json(api_create_lead(user, b))
        if len(seg) == 5 and seg[1] == "crm" and seg[2] == "leads" and seg[4] == "notes":
            lid = self._int(seg[3])
            return self._json(api_create_lead_note(user, lid, b)) if lid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 5 and seg[1] == "crm" and seg[2] == "leads" and seg[4] == "followups":
            lid = self._int(seg[3])
            return self._json(api_create_lead_followup(user, lid, b)) if lid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 7 and seg[1] == "crm" and seg[2] == "leads" and seg[4] == "followups" and seg[6] == "done":
            fid = self._int(seg[5])
            return self._json(api_done_lead_followup(user, fid)) if fid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 5 and seg[1] == "crm" and seg[2] == "leads" and seg[4] == "call":
            lid = self._int(seg[3])
            return self._json(api_lead_call_upload(user, lid, b)) if lid else self._json({"error": "Topilmadi"}, 404)
        if path == "/api/scripts":
            if r == "client":
                return self._forbid()
            return self._json(api_create_script(user, b), 201)
        if path == "/api/videos":
            if r not in APPROVER_ROLES:
                return self._forbid()
            return self._json(api_create_video(user, b), 201)
        if path == "/api/payments":
            if r not in ADMIN_ROLES:
                return self._forbid()
            return self._json(api_create_payment(user, b), 201)
        if path == "/api/cashflow/pay":
            if r != "ceo":
                return self._forbid()
            return self._json(api_mark_client_payment(user, b))
        if path == "/api/scripts/pay-debt":
            if r != "ceo":
                return self._forbid()
            return self._json(api_pay_script_debt(user, b))
        if path == "/api/studio":
            if not can_edit_studio(user):
                return self._forbid()
            return self._json(api_create_studio_booking(user, b), 201)
        if path == "/api/studio/expenses":
            if not can_edit_studio(user):
                return self._forbid()
            return self._json(api_create_studio_expense(user, b), 201)
        if path == "/api/budget/set":
            if r != "ceo":
                return self._forbid()
            return self._json(api_set_budget(user, b))
        if path == "/api/budget/delete":
            if r != "ceo":
                return self._forbid()
            return self._json(api_delete_budget(user, b))
        if path == "/api/budget/spend":
            return self._json(api_budget_spend(user, b))
        if len(seg) == 4 and seg[1] == "studio" and seg[3] == "pay":
            if not can_edit_studio(user):
                return self._forbid()
            bid = self._int(seg[2])
            res = api_studio_pay(user, bid, b) if bid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "studio" and seg[3] == "cancel":
            if not can_edit_studio(user):
                return self._forbid()
            bid = self._int(seg[2])
            res = api_cancel_studio_booking(user, bid) if bid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if path == "/api/shoots":
            if r not in APPROVER_ROLES:
                return self._forbid()
            return self._json(api_create_shoot(user, b), 201)
        if len(seg) == 4 and seg[1] == "shoots" and seg[3] == "cancel":
            if r not in APPROVER_ROLES:
                return self._forbid()
            sid = self._int(seg[2])
            res = api_cancel_shoot(user, sid) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "shoots" and seg[3] == "videos":
            if r not in APPROVER_ROLES:
                return self._forbid()
            sid = self._int(seg[2])
            res = api_shoot_videos(user, sid, b) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "shoots" and seg[3] == "backstage":
            sid = self._int(seg[2])
            res = api_shoot_backstage_ready(user, sid) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "studio" and seg[3] == "backstage":
            sid = self._int(seg[2])
            res = api_studio_backstage_ready(user, sid) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "studio" and seg[3] == "service":
            sid = self._int(seg[2])
            res = api_studio_service_ready(user, sid) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if path == "/api/brief/submit":
            return self._json(api_brief_submit(user, b))
        if path == "/api/scenarist":
            if not is_scenarist(user):
                return self._forbid()
            return self._json(api_create_scenarist_script(user, b), 201)
        if path == "/api/settings/usd-rate":
            if r != "ceo":
                return self._forbid()
            return self._json(api_set_usd_rate(user, b))
        if path == "/api/daily/close":
            if not is_daily_user(user):
                return self._forbid()
            return self._json(api_close_day(user, b))
        if path == "/api/daily/reopen":
            return self._json(api_reopen_day(user, b))
        if path == "/api/checklist/add":
            return self._json(api_checklist_add(user, b))
        if path == "/api/checklist/update":
            return self._json(api_checklist_update(user, b))
        if path == "/api/checklist/delete":
            return self._json(api_checklist_delete(user, b))
        if path == "/api/tasks/assign":
            return self._json(api_assign_task(user, b))
        if path == "/api/smm/toggle":
            if not is_smm_user(user):
                return self._forbid()
            return self._json(api_smm_toggle(user, b))
        if path == "/api/file-archive/mark":
            return self._json(api_file_archive_mark(user))
        if path == "/api/checklist/backfill":
            return self._json(api_checklist_backfill(user, b))
        if path == "/api/smm/backfill":
            return self._json(api_smm_backfill(user, b))
        if path == "/api/charity":
            if r != "ceo":
                return self._forbid()
            return self._json(api_charity_add(user, b))
        if path == "/api/safari-wallet":
            return self._forbid() if r != "ceo" else self._json(api_safari_wallet_add(user, b or {}))
        if len(seg) == 4 and seg[1] == "safari-wallet" and seg[3] == "delete" and seg[2].isdigit():
            return self._forbid() if r != "ceo" else self._json(api_safari_wallet_delete(user, int(seg[2])))
        if path == "/api/telegram/setup-webhook":
            if r != "ceo":
                return self._forbid()
            return self._json(api_setup_webhook(user))
        if path == "/api/attendance/clear":
            if r != "ceo":
                return self._forbid()
            return self._json(api_clear_attendance(user, b))
        if path == "/api/reports/agreement":
            return self._json(api_report_agreement_save(user, b or {}))
        if path == "/api/reports/followers":
            return self._json(api_report_followers_save(user, b or {}))
        if path == "/api/reports/done":
            return self._json(api_report_done_save(user, b or {}))
        if path == "/api/reports/send-image":
            return self._json(api_report_send_image(user, b or {}))
        if path == "/api/penalties":
            if r != "ceo":
                return self._forbid()
            res = api_penalty_add(user, b or {})
            return self._json(*res) if isinstance(res, tuple) else self._json(res)
        if len(seg) == 4 and seg[1] == "penalties" and seg[3] == "cancel" and seg[2].isdigit():
            if r != "ceo":
                return self._forbid()
            res = api_penalty_cancel(user, int(seg[2]))
            return self._json(*res) if isinstance(res, tuple) else self._json(res)
        if len(seg) == 4 and seg[1] == "scenarist" and seg[3] == "cancel":
            if not is_scenarist(user):
                return self._forbid()
            sid = self._int(seg[2])
            res = api_cancel_scenarist_script(user, sid) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "scripts" and seg[3] == "action":
            sid = self._int(seg[2])
            res = api_script_action(user, sid, b) if sid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "videos" and seg[3] == "action":
            vid = self._int(seg[2])
            res = api_video_action(user, vid, b) if vid else None
            return self._json(res) if res else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "videos" and seg[3] == "restore-pay":
            vid = self._int(seg[2])
            return self._json(api_restore_video_pay(user, vid)) if vid else self._json({"error": "Topilmadi"}, 404)
        return self._json({"error": "Topilmadi"}, 404)

    def _do_PUT(self):
        path = urlparse(self.path).path
        user = self._auth()
        if not user:
            return self._json({"error": "Avtorizatsiya kerak"}, 401)
        b = self._body()
        seg = [s for s in path.split("/") if s]
        if len(seg) == 3 and seg[1] == "projects":
            pid = self._int(seg[2])
            if pid is None:
                return self._json({"error": "Topilmadi"}, 404)
            b["_actor"] = user["name"]
            row = api_update_project(pid, b, user)
            return self._json(row) if row else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "videos":
            vid = self._int(seg[2])
            if vid is None:
                return self._json({"error": "Topilmadi"}, 404)
            row = api_update_video(user, vid, b)
            return self._json(row) if row else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "scripts":
            sid = self._int(seg[2])
            if sid is None:
                return self._json({"error": "Topilmadi"}, 404)
            row = api_update_script(user, sid, b)
            return self._json(row) if row else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "studio":
            if not can_edit_studio(user):
                return self._forbid()
            bid = self._int(seg[2])
            if bid is None:
                return self._json({"error": "Topilmadi"}, 404)
            row = api_update_studio_booking(user, bid, b)
            return self._json(row) if row else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "cash" and seg[2] == "expense":
            eid = self._int(seg[3])
            if eid is None:
                return self._json({"error": "Topilmadi"}, 404)
            return self._json(api_cash_expense_update(user, eid, b))
        if len(seg) == 3 and seg[1] == "payments":
            pid = self._int(seg[2])
            if pid is None:
                return self._json({"error": "Topilmadi"}, 404)
            return self._json(api_update_payment(user, pid, b))
        if len(seg) == 4 and seg[1] == "crm" and seg[2] == "leads":
            lid = self._int(seg[3])
            if lid is None:
                return self._json({"error": "Topilmadi"}, 404)
            row = api_update_lead(user, lid, b)
            return self._json(row) if row else self._json({"error": "Topilmadi"}, 404)
        return self._json({"error": "Topilmadi"}, 404)

    def _do_DELETE(self):
        path = urlparse(self.path).path
        user = self._auth()
        if not user:
            return self._json({"error": "Avtorizatsiya kerak"}, 401)
        seg = [s for s in path.split("/") if s]
        r = user["role"]
        if len(seg) == 3 and seg[1] == "projects":
            if r not in APPROVER_ROLES:
                return self._forbid()
            pid = self._int(seg[2])
            return self._json(api_delete_project(pid)) if pid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "videos":
            if r not in ADMIN_ROLES:
                return self._forbid()
            vid = self._int(seg[2])
            return self._json(api_delete_video(user, vid)) if vid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "tasks":
            tid = self._int(seg[2])
            return self._json(api_delete_assigned_task(user, tid)) if tid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "income":
            lid = self._int(seg[2])
            return self._json(api_delete_income(user, lid)) if lid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "payments":
            pid = self._int(seg[2])
            return self._json(api_delete_payment(user, pid)) if pid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "client-payments":
            cpid = self._int(seg[2])
            return self._json(api_delete_client_payment(user, cpid)) if cpid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "studio" and seg[2] == "expenses":
            if not can_edit_studio(user):
                return self._forbid()
            eid = self._int(seg[3])
            return self._json(api_delete_studio_expense(user, eid)) if eid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "cash" and seg[2] == "expense":
            eid = self._int(seg[3])
            return self._json(api_cash_expense_delete(user, eid)) if eid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "studio":
            if not can_edit_studio(user):
                return self._forbid()
            bid = self._int(seg[2])
            return self._json(api_delete_studio_booking(user, bid)) if bid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "shoots":
            if r not in APPROVER_ROLES:
                return self._forbid()
            sid = self._int(seg[2])
            return self._json(api_delete_shoot(user, sid)) if sid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 3 and seg[1] == "scenarist":
            if not is_scenarist(user):
                return self._forbid()
            sid = self._int(seg[2])
            return self._json(api_delete_scenarist_script(user, sid)) if sid else self._json({"error": "Topilmadi"}, 404)
        if len(seg) == 4 and seg[1] == "crm" and seg[2] == "leads":
            lid = self._int(seg[3])
            return self._json(api_delete_lead(user, lid)) if lid else self._json({"error": "Topilmadi"}, 404)
        return self._json({"error": "Topilmadi"}, 404)

    def log_message(self, *args):
        pass  # konsolni toza ushlab turamiz


def local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def _init_db_with_retry():
    """Baza vaqtincha ishlamasa ham server o'chib qolmasin: xatoni yozib, har 60 soniyada qayta urinadi.
    (Server tirik tursa /api/health aniq sababni ko'rsatadi, baza tiklanishi bilan o'zi ishga tushadi.)"""
    try:
        init_db()
        return True
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"  ⚠️ init_db xato ({type(e).__name__}) — server baza'siz ishga tushdi, 60 soniyadan keyin qayta uriniladi")

        def _retry():
            while True:
                time.sleep(60)
                try:
                    init_db()
                    print("  ✅ init_db qayta urinishda muvaffaqiyatli")
                    return
                except Exception as e2:
                    print(f"  ⚠️ init_db yana xato: {type(e2).__name__}")
        threading.Thread(target=_retry, daemon=True).start()
        return False


if __name__ == "__main__":
    _init_db_with_retry()
    print("\n  ✅ Kadr Media Dashboard ishga tushdi")
    print(f"  \U0001F310 Shu kompyuterda:  http://localhost:{PORT}")
    print(f"  \U0001F4F1 Telefonda (bir Wi-Fi):  http://{local_ip()}:{PORT}")
    print("  (To'xtatish uchun: Control + C)\n")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
