
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent

# Data directories
DATA_DIR = BASE_DIR / "data"
PROFILES_DIR = DATA_DIR / "profiles"
LOGS_DIR = BASE_DIR / "logs"

# Database
DATABASE_URL = f"sqlite:///{DATA_DIR / 'crawler.db'}"

# Browser configuration
BROWSER_HEADLESS = False

# Crawling configuration
SCROLL_DELAY_SECONDS = 3
MAX_CONSECUTIVE_EMPTY_SCROLLS = 5

# Target Facebook profiles
FACEBOOK_PROFILES = [
    "https://www.facebook.com/TinyTrouble3/reels/",
    "https://www.facebook.com/digitalsophiaaa/reels/",
    "https://www.facebook.com/profile.php?id=61596767847159&sk=reels_tab",
    "https://www.facebook.com/Alexander.Blake5p/reels/",
    "https://www.facebook.com/profile.php?id=61596822062123&sk=reels_tab",
    "https://www.facebook.com/alexnazarovfilm/reels/",
    "https://www.facebook.com/profile.php?id=100046911284829&sk=reels_tab",
    "https://www.facebook.com/profile.php?id=61595419017309&sk=reels_tab"
]

# Create directories if they don't exist
for directory in [DATA_DIR, PROFILES_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

BROWSER_PROFILE_DIR = BASE_DIR / ".browser_profile"