import unicodedata

CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "c", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s", "đ": "dj",
}

# Words OCM adds around a town name: "Novi Sad Municipality", "Градска општина Гроцка".
NOISE_WORDS = ("urban municipality", "municipality", "gradska opstina")

TOWN_ALIASES = {
    "belgrade": "beograd",
    "belgrad": "beograd",
    "prishtina": "pristina",
    "prishtine": "pristina",
    "cagllavice (prishtine)": "pristina",
    "ferizaj": "urosevac",
    "gjilan": "gnjilane",
    "suhareke": "suva reka",
    "fushe kosove": "kosovo polje",
    "lipjan": "lipljan",
    "komuna e drenasit / opstina glogovac": "glogovac",
}

# Serbian postal codes 11000-11999 belong to the City of Belgrade.
BELGRADE_POSTCODE_PREFIX = "11"


def normalize_town(text):
    """'  Београд ', 'Belgrade', 'BEOGRAD' -> 'beograd'. Used both when writing and when searching."""
    text = (text or "").strip().lower()
    text = "".join(CYRILLIC_TO_LATIN.get(char, char) for char in text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))

    for word in NOISE_WORDS:
        text = text.replace(word, " ")
    text = " ".join(text.split())

    return TOWN_ALIASES.get(text, text)


def town_from_address(address):
    """The town we store for a charger: OCM's town text, normalized."""
    town = normalize_town(address.get("Town"))
    if town:
        return town

    postcode = (address.get("Postcode") or "").strip()
    if len(postcode) == 5 and postcode[:2] == BELGRADE_POSTCODE_PREFIX:
        return "beograd"

    return ""