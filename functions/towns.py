import math
import re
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
    "parallove": "paralovo",
    "konarevo": "kraljevo",
}

# delovi velikih gradova (opstine i naselja) koji se spajaju u grad, uz pocetak postanskog broja tog grada;
# Palilula postoji i u Beogradu i u Nisu, pa odlucuje postanski broj
CITY_PARTS = {
    "beograd": ("11", {
        "barajevo", "vozdovac", "vracar", "grocka", "zvezdara", "zemun", "lazarevac", "mladenovac",
        "novi beograd", "obrenovac", "palilula", "rakovica", "savski venac", "sopot", "stari grad",
        "surcin", "cukarica", "borca", "krnjaca", "ovca", "vrcin", "kaludjerica", "batajnica",
        "zemun polje", "zeleznik", "umka", "ripanj", "jajinci", "mirijevo", "karaburma", "dobanovci",
    }),
    "nis": ("18", {"crveni krst", "medijana", "palilula", "pantelej", "niska banja"}),
}

# srpski nazivi za prikaz (kljuc je normalizovan naziv)
TOWN_NAMES = {
    "beograd": "Beograd", "novi sad": "Novi Sad", "nis": "Niš", "kragujevac": "Kragujevac",
    "subotica": "Subotica", "kraljevo": "Kraljevo", "cacak": "Čačak", "cajetina": "Čajetina",
    "cuprija": "Ćuprija", "paracin": "Paraćin", "pozarevac": "Požarevac", "presevo": "Preševo",
    "razanj": "Ražanj", "lucani": "Lučani", "sid": "Šid", "sasinci": "Šašinci", "zeljusa": "Željuša",
    "backi petrovac": "Bački Petrovac", "vrnjacka banja": "Vrnjačka Banja", "sabac": "Šabac",
    "pancevo": "Pančevo", "krusevac": "Kruševac", "uzice": "Užice", "zajecar": "Zaječar",
    "vrsac": "Vršac", "indjija": "Inđija", "arandjelovac": "Aranđelovac", "becej": "Bečej",
    "pristina": "Priština", "urosevac": "Uroševac", "gnjilane": "Gnjilane", "suva reka": "Suva Reka",
    "kosovo polje": "Kosovo Polje", "lipljan": "Lipljan", "glogovac": "Glogovac", "gracanica": "Gračanica",
    "pec": "Peć", "djakovica": "Đakovica", "kosovska mitrovica": "Kosovska Mitrovica",
    "paralovo": "Paralovo",
}

# veci gradovi i mesta sa koordinatama: punjac bez grada dobija najblizi od njih ("Bolji grad")
TOWN_COORDINATES = [
    ("Beograd", 44.8176, 20.4569), ("Novi Sad", 45.2671, 19.8335), ("Niš", 43.3209, 21.8958),
    ("Kragujevac", 44.0128, 20.9114), ("Subotica", 46.1003, 19.6650), ("Zrenjanin", 45.3816, 20.3906),
    ("Pančevo", 44.8706, 20.6403), ("Čačak", 43.8914, 20.3497), ("Kraljevo", 43.7238, 20.6873),
    ("Novi Pazar", 43.1367, 20.5122), ("Kruševac", 43.5800, 21.3269), ("Smederevo", 44.6628, 20.9300),
    ("Leskovac", 42.9981, 21.9461), ("Valjevo", 44.2751, 19.8982), ("Vranje", 42.5514, 21.9003),
    ("Šabac", 44.7489, 19.6908), ("Užice", 43.8586, 19.8488), ("Sombor", 45.7742, 19.1122),
    ("Požarevac", 44.6213, 21.1878), ("Pirot", 43.1531, 22.5861), ("Zaječar", 43.9036, 22.2803),
    ("Kikinda", 45.8297, 20.4653), ("Sremska Mitrovica", 44.9764, 19.6122), ("Jagodina", 43.9771, 21.2612),
    ("Vršac", 45.1167, 21.3036), ("Bor", 44.0749, 22.0959), ("Loznica", 44.5333, 19.2258),
    ("Prokuplje", 43.2342, 21.5881), ("Inđija", 45.0482, 20.0816), ("Ruma", 45.0081, 19.8222),
    ("Stara Pazova", 44.9850, 20.1610), ("Nova Pazova", 44.9431, 20.2253), ("Bačka Topola", 45.8152, 19.6318),
    ("Bečej", 45.6166, 20.0333), ("Paraćin", 43.8606, 21.4078), ("Aleksinac", 43.5417, 21.7078),
    ("Negotin", 44.2269, 22.5308), ("Kladovo", 44.6069, 22.6128), ("Gornji Milanovac", 44.0256, 20.4614),
    ("Aranđelovac", 44.3069, 20.5600), ("Svrljig", 43.4153, 22.1253), ("Doljevac", 43.1967, 21.8331),
    ("Dimitrovgrad", 43.0167, 22.7778), ("Bajina Bašta", 43.9708, 19.5675), ("Kopaonik", 43.2856, 20.8122),
    ("Zlatibor", 43.7290, 19.7004), ("Vrnjačka Banja", 43.6233, 20.8936), ("Velika Plana", 44.3339, 21.0756),
    ("Lapovo", 44.1844, 21.0975), ("Priština", 42.6629, 21.1655), ("Prizren", 42.2139, 20.7397),
    ("Peć", 42.6593, 20.2883), ("Kosovska Mitrovica", 42.8914, 20.8660), ("Gnjilane", 42.4635, 21.4694),
    ("Uroševac", 42.3703, 21.1553), ("Đakovica", 42.3803, 20.4308), ("Gračanica", 42.6000, 21.1930),
    ("Podujevo", 42.9106, 21.1931),
    # manji gradovi i opstinska mesta, da punjac ne ode u dalji veci grad
    ("Trstenik", 43.6170, 21.0025), ("Brus", 43.3836, 21.0333), ("Raška", 43.2858, 20.6136),
    ("Kuršumlija", 43.1408, 21.2719), ("Blace", 43.2939, 21.2847), ("Ivanjica", 43.5814, 20.2297),
    ("Arilje", 43.7531, 20.0956), ("Požega", 43.8461, 20.0367), ("Kosjerić", 44.0003, 19.9089),
    ("Lučani", 43.8611, 20.1383), ("Topola", 44.2531, 20.6772), ("Rača", 44.2269, 20.9842),
    ("Batočina", 44.1531, 21.0806), ("Knić", 43.9256, 20.7186), ("Despotovac", 44.0911, 21.4428),
    ("Svilajnac", 44.2342, 21.1947), ("Ćuprija", 43.9275, 21.3700), ("Varvarin", 43.7244, 21.3647),
    ("Ćićevac", 43.7186, 21.4419), ("Sokobanja", 43.6431, 21.8697), ("Knjaževac", 43.5664, 22.2564),
    ("Majdanpek", 44.4219, 21.9356), ("Kučevo", 44.4778, 21.6719), ("Veliko Gradište", 44.7636, 21.5214),
    ("Golubac", 44.6528, 21.6319), ("Petrovac na Mlavi", 44.3772, 21.4189), ("Žabari", 44.3561, 21.2147),
    ("Smederevska Palanka", 44.3656, 20.9589), ("Obrenovac", 44.6550, 20.2003), ("Lazarevac", 44.3803, 20.2569),
    ("Mladenovac", 44.4369, 20.6928), ("Ub", 44.4558, 20.0736), ("Lajkovac", 44.3683, 20.1650),
    ("Ljig", 44.2264, 20.2389), ("Mionica", 44.2511, 20.0817), ("Osečina", 44.3728, 19.6017),
    ("Koceljeva", 44.4714, 19.8236), ("Vladimirci", 44.6136, 19.7856), ("Bogatić", 44.8378, 19.4808),
    ("Mali Zvornik", 44.3728, 19.1069), ("Krupanj", 44.3653, 19.3619), ("Ljubovija", 44.1878, 19.3728),
    ("Priboj", 43.5836, 19.5258), ("Prijepolje", 43.3894, 19.6481), ("Nova Varoš", 43.4597, 19.8133),
    ("Sjenica", 43.2731, 20.0019), ("Tutin", 42.9908, 20.3364), ("Aleksandrovac", 43.4592, 21.0458),
    ("Žitorađa", 43.1847, 21.7114), ("Merošina", 43.2833, 21.7167), ("Bela Palanka", 43.2181, 22.3125),
    ("Babušnica", 43.0681, 22.4114), ("Vlasotince", 42.9664, 22.1294), ("Lebane", 42.9167, 21.7333),
    ("Medveđa", 42.8433, 21.5850), ("Bojnik", 43.0142, 21.7181), ("Surdulica", 42.6906, 22.1706),
    ("Vladičin Han", 42.7081, 22.0644), ("Bujanovac", 42.4592, 21.7667), ("Preševo", 42.3089, 21.6492),
    ("Ražanj", 43.6731, 21.5483), ("Apatin", 45.6711, 18.9847), ("Kula", 45.6083, 19.5275),
    ("Vrbas", 45.5717, 19.6403), ("Bačka Palanka", 45.2500, 19.3917), ("Temerin", 45.4083, 19.8889),
    ("Žabalj", 45.3722, 20.0639), ("Titel", 45.2056, 20.2939), ("Senta", 45.9275, 20.0772),
    ("Ada", 45.8019, 20.1272), ("Kanjiža", 46.0667, 20.0500), ("Novi Bečej", 45.6000, 20.1333),
    ("Kovin", 44.7475, 20.9761), ("Bela Crkva", 44.8975, 21.4172), ("Alibunar", 45.0808, 20.9658),
    ("Kovačica", 45.1117, 20.6214), ("Šid", 45.1283, 19.2264), ("Irig", 45.1006, 19.8583),
    ("Pećinci", 44.9089, 19.9658), ("Vučitrn", 42.8231, 20.9675), ("Obilić", 42.6869, 21.0775),
    ("Orahovac", 42.3992, 20.6547), ("Dečani", 42.5381, 20.2886), ("Istok", 42.7808, 20.4875),
    ("Klina", 42.6219, 20.5778), ("Štrpce", 42.2394, 21.0272), ("Kačanik", 42.2319, 21.2594),
    ("Vitina", 42.3200, 21.3583), ("Leposavić", 43.1031, 20.8025), ("Zvečan", 42.9075, 20.8403),
    ("Zubin Potok", 42.9142, 20.6892), ("Srbica", 42.7500, 20.7833), ("Mališevo", 42.4831, 20.7458),
    ("Bački Petrovac", 45.3606, 19.5917), ("Čajetina", 43.7497, 19.7147), ("Kosovo Polje", 42.6406, 21.1031),
    ("Lipljan", 42.5217, 21.1222), ("Suva Reka", 42.3594, 20.8250),
]

# dalje od ovoga punjac ostaje bez grada (km)
MAX_NEAREST_TOWN_KM = 30

# cirilica u srpsku latinicu, sa kvacicama (samo za prikaz; za pretragu je CYRILLIC_TO_LATIN)
CYRILLIC_TO_SERBIAN_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž", "з": "z",
    "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n", "њ": "nj", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "ć", "у": "u", "ф": "f", "х": "h", "ц": "c",
    "ч": "č", "џ": "dž", "ш": "š",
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
    postcode = (address.get("Postcode") or "").strip()
    town = merge_city_part(normalize_town(address.get("Town")), postcode)

    # poznat grad: ostaje kako je upisan
    if town in known_towns():
        return town

    # selo ili nepoznato mesto (Konarevo, Bikovo...): najblizi grad po koordinatama, ako ga ima
    if town:
        return nearest_town(address.get("Latitude"), address.get("Longitude"), postcode) or town

    # prvo koordinate; postanski broj samo kad njih nema, jer i Kosovo koristi brojeve 11xxx (Podujevo)
    town = nearest_town(address.get("Latitude"), address.get("Longitude"), postcode)
    if town:
        return town

    if len(postcode) == 5 and postcode[:2] == BELGRADE_POSTCODE_PREFIX:
        return "beograd"

    return ""


def distance_km(lat1, lon1, lat2, lon2):
    """udaljenost dve tacke na Zemlji (haversine formula)"""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def known_towns():
    """normalizovani nazivi svih gradova sa liste, plus gradovi u koje se spajaju opstine (beograd, nis)"""
    return {normalize_town(name) for name, _, _ in TOWN_COORDINATES} | set(CITY_PARTS)


def nearest_town(latitude, longitude, postcode=""):
    """grad iz koordinata: najblizi iz TOWN_COORDINATES, ako je blizi od MAX_NEAREST_TOWN_KM"""
    if latitude is None or longitude is None:
        return ""
    name, km = min(
        ((name, distance_km(float(latitude), float(longitude), lat, lon)) for name, lat, lon in TOWN_COORDINATES),
        key=lambda pair: pair[1],
    )
    return merge_city_part(normalize_town(name), postcode) if km <= MAX_NEAREST_TOWN_KM else ""


def merge_city_part(town, postcode=""):
    """'zemun' -> 'beograd', 'crveni krst' -> 'nis'; postanski broj odlucuje kad deo postoji u vise gradova"""
    for city, (prefix, parts) in CITY_PARTS.items():
        if town in parts and postcode.startswith(prefix):
            return city
    if not postcode:
        for city, (prefix, parts) in CITY_PARTS.items():
            if town in parts:
                return city
    return town


def town_for_search(text):
    """ono sto korisnik upise u pretragu: 'Zemun' trazi beogradske punjace"""
    return merge_city_part(normalize_town(text))


def to_serbian_latin(text):
    """'Нови Пазар' -> 'Novi Pazar' (cuva velika slova i kvacice)"""
    result = ""
    for char in text:
        latin = CYRILLIC_TO_SERBIAN_LATIN.get(char.lower())
        if latin is None:
            result += char
        elif char.isupper():
            result += latin[0].upper() + latin[1:]
        else:
            result += latin
    return result


def display_name(town, raw=None):
    """naziv grada za prikaz, na srpskom: 'pristina' -> 'Priština', 'Нови Пазар' -> 'Novi Pazar'"""
    if town in TOWN_NAMES:
        return TOWN_NAMES[town]
    for name, _, _ in TOWN_COORDINATES:
        if normalize_town(name) == town:
            return name

    # naziv sa ocm-a, ako je to bas taj grad (a ne npr. albanski ili engleski naziv)
    raw = to_serbian_latin(raw or "")
    raw = re.sub(r"urban municipality|municipality|gradska op[sš]tina", " ", raw, flags=re.IGNORECASE)
    raw = " ".join(raw.split())
    if raw and normalize_town(raw) == town:
        return raw.title() if raw.isupper() or raw.islower() else raw

    return town.title()