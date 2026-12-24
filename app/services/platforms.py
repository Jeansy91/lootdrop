"""Platform taxonomy (system and store groups), name normalisation and subscriber filtering."""
import re
from typing import List

from ..models import Giveaway, Subscriber

# ── Plattform-Dimensionen ─────────────────────────────────────────────────────

# Spieleplattform: auf welchem System wird gespielt
SYSTEM_GROUPS: dict[str, list[str]] = {
    "PC":              ["Steam", "Epic Games Store", "GOG", "Ubisoft Connect", "PC", "itch.io", "IndieGala"],
    "PS5":             ["PS5"],
    "PS4":             ["PS4"],
    "Xbox Series X/S": ["Xbox Series X/S"],
    "Xbox One":        ["Xbox One"],
    "Nintendo Switch": ["Nintendo Switch"],
    "Android":         ["Android"],
    "iOS":             ["iOS"],
    "VR":              ["VR"],
}

# Store/Download-Plattform: wo wird es bezogen
STORE_GROUPS: dict[str, list[str]] = {
    "Steam":            ["Steam"],
    "Epic Games Store": ["Epic Games Store"],
    "GOG":              ["GOG"],
    "Ubisoft Connect":  ["Ubisoft Connect"],
    "itch.io":          ["itch.io"],
    "IndieGala":        ["IndieGala"],
    "PlayStation Store":["PS5", "PS4"],
    "Xbox Store":       ["Xbox Series X/S", "Xbox One"],
    "Nintendo eShop":   ["Nintendo Switch"],
    "Google Play":      ["Android"],
    "App Store":        ["iOS"],
    "Stove":            ["Stove"],
}

# Für E-Mail-Subscriber-Filterung (Systemgruppen)
PLATFORM_GROUPS = SYSTEM_GROUPS

# Reihenfolge der Badges: System-/Geräteplattformen zuerst, dann Stores
_PLATFORM_ORDER: list[str] = [
    # System / Gerät
    "PC", "PS5", "PS4", "Xbox Series X/S", "Xbox One",
    "Nintendo Switch", "Android", "iOS", "VR",
    # Store / Download-Plattform
    "Steam", "Epic Games Store", "GOG", "Ubisoft Connect",
    "itch.io", "IndieGala", "Stove",
]

_PLATFORM_MAP: dict[str, str] = {
    # PC
    "steam":                 "Steam",
    "epic games store":      "Epic Games Store",
    "epic games":            "Epic Games Store",
    "epic":                  "Epic Games Store",
    "gog":                   "GOG",
    "gog.com":               "GOG",
    "ubisoft connect":       "Ubisoft Connect",
    "ubisoft":               "Ubisoft Connect",
    "pc":                    "PC",
    "drm-free":              "PC",
    "drm free":              "PC",
    "itch.io":               "itch.io",
    "itch":                  "itch.io",
    "indiegala":             "IndieGala",
    # PlayStation
    "ps5":                   "PS5",
    "playstation 5":         "PS5",
    "ps4":                   "PS4",
    "playstation 4":         "PS4",
    "playstation":           "PS4",
    # Xbox
    "xbox series xs":        "Xbox Series X/S",
    "xbox series x/s":       "Xbox Series X/S",
    "xbox series x":         "Xbox Series X/S",
    "xbox one":              "Xbox One",
    "xbox":                  "Xbox One",
    # Nintendo
    "switch":                "Nintendo Switch",
    "nintendo switch":       "Nintendo Switch",
    # Mobile
    "android":               "Android",
    "ios":                   "iOS",
    "iphone":                "iOS",
    "ipad":                  "iOS",
    # VR
    "vr":                    "VR",
    "oculus":                "VR",
    "oculus rift":           "VR",
    "rift":                  "VR",
    "meta quest":            "VR",
    # Mobile (generisch)
    "mobile":                "Android",   # wird als Android gewertet
    # Weitere Stores
    "stove":                 "Stove",
}

_PLATFORM_DETECT = re.compile(
    r"^(steam|epic games? store|epic games?|epic|gog(?:\.com)?|"
    r"ubisoft(?: connect)?|drm.?free|itch\.?io|indiegala|"
    r"ps5|playstation ?5|ps4|playstation ?4|playstation|"
    r"xbox series x[/s]*|xbox one|xbox|"
    r"nintendo switch|switch|"
    r"android|ios|iphone|ipad|mobile|"
    r"vr|oculus(?: rift)?|rift|meta quest|"
    r"stove)$",
    re.IGNORECASE,
)


def normalize(raw: str) -> str | None:
    return _PLATFORM_MAP.get(raw.strip().lower())


def is_platform_content(text: str) -> bool:
    return all(
        _PLATFORM_DETECT.fullmatch(p.strip())
        for p in text.split(",") if p.strip()
    )


def extract_platforms(api_platforms: str, raw_title: str) -> list[str]:
    found: set[str] = set()
    for p in api_platforms.split(","):
        n = normalize(p.strip())
        if n:
            found.add(n)
    for m in re.finditer(r"\(([^)]+)\)", raw_title):
        for part in m.group(1).split(","):
            n = normalize(part.strip())
            if n:
                found.add(n)
    return sorted(found, key=lambda x: (
        _PLATFORM_ORDER.index(x) if x in _PLATFORM_ORDER else 99,
        x,
    ))


def filter_for_subscriber(
    giveaways: List[Giveaway], subscriber: Subscriber
) -> List[Giveaway]:
    """Return only giveaways matching the subscriber's platform preferences.
    Empty subscriber_platforms means all platforms."""
    if not subscriber.subscriber_platforms:
        return giveaways

    selected_groups = [g.strip() for g in subscriber.subscriber_platforms.split(",") if g.strip()]
    allowed: set[str] = set()
    for group in selected_groups:
        allowed.update(PLATFORM_GROUPS.get(group, []))

    return [
        g for g in giveaways
        if allowed & {p.strip() for p in g.platforms.split(",") if p.strip()}
    ]
