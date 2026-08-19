import os

from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "257252911").strip()

HH_USER_AGENT = "ValeriaJobBot/1.0 (daily job digest)"
HH_BASE = "https://api.hh.ru"

# Belarus = 16, Russia = 113. Ukraine (5) is never queried.
AREA_BELARUS = "16"
AREA_RUSSIA = "113"

MAX_SEND = 10
LOOKBACK_DAYS = 14

SEARCH_QUERIES = [
    'контент-менеджер OR "content manager" OR "AI-креатор" OR "AI creator"',
    "методист OR instructional designer OR сценарист OR копирайтер",
    '"creative producer" OR "нейросети" контент OR edtech OR "мобильн приложения"',
]

POSITIVE_PATTERNS = [
    (r"контент[-\s]?менедж", 8),
    (r"content manager", 8),
    (r"ai[-\s]?креатор|ai creator|нейросет", 7),
    (r"сценарист|тизер|teaser", 6),
    (r"методист|instructional|edtech|образовательн", 6),
    (r"мобильн|приложени|in-app|mobile app", 5),
    (r"фитнес|fitness", 4),
    (r"smm", 3),
    (r"копирайт|copywriter", 4),
    (r"figma", 3),
    (r"cms|json", 2),
    (r"английск|english", 2),
    (r"подкаст|elevenlabs|аудио", 3),
    (r"креативн продюс|creative producer", 6),
]

NEGATIVE_PATTERNS = [
    (r"бухгалтер|юрист|кассир|водитель|1с\b|кладовщик", 20),
    (r"python.?разработ|java.?разработ|devops|системн(ый|ого) админ", 16),
    (r"холодн(ые|ых) звонк|продажами на входящ", 12),
]

SKIP_EMPLOYERS = {
    "skelar",
    "leaply",
    "genesis",
}

UKRAINE_HINTS = (
    "украин",
    "україн",
    "ukraine",
    "киев",
    "київ",
    "kyiv",
    "kiev",
    "львов",
    "львів",
    "одесса",
    "одеса",
    "дніпро",
    "днепр",
    "харків",
    "харьков",
)

SCORE_THRESHOLD = 8
