"""Seed phrase board. Copied into data/phrases.json on first run, then editable."""
from __future__ import annotations

CATEGORIES = [
    {"id": "quick",     "icon": "!",  "en": "Quick",      "hil": "Dasig",       "tl": "Mabilis"},
    {"id": "needs",     "icon": "*",  "en": "Needs",      "hil": "Kinahanglan", "tl": "Kailangan"},
    {"id": "greetings", "icon": "@",  "en": "Greetings",  "hil": "Pangabay",    "tl": "Pagbati"},
    {"id": "feelings",  "icon": "~",  "en": "Feelings",   "hil": "Balatyagon",  "tl": "Damdamin"},
    {"id": "health",    "icon": "+",  "en": "Health",     "hil": "Lawas",       "tl": "Kalusugan"},
    {"id": "food",      "icon": "o",  "en": "Food",       "hil": "Pagkaon",     "tl": "Pagkain"},
    {"id": "people",    "icon": "&",  "en": "People",     "hil": "Mga Tawo",    "tl": "Mga Tao"},
    {"id": "places",    "icon": ">",  "en": "Places",     "hil": "Mga Lugar",   "tl": "Mga Lugar"},
    {"id": "custom",    "icon": "#",  "en": "My phrases", "hil": "Akon hambal", "tl": "Sarili ko"},
]

# (category, english, hiligaynon, tagalog)
_P = [
    # ---------------- quick replies ----------------
    ("quick", "Yes", "Huo", "Oo"),
    ("quick", "No", "Indi", "Hindi"),
    ("quick", "Thank you", "Salamat", "Salamat"),
    ("quick", "Please", "Palihog", "Pakiusap"),
    ("quick", "Maybe", "Siguro", "Siguro"),
    ("quick", "I do not know", "Wala ko kabalo", "Hindi ko alam"),
    ("quick", "I understand", "Nasabtan ko", "Naiintindihan ko"),
    ("quick", "I do not understand", "Wala ko kasabot", "Hindi ko maintindihan"),
    ("quick", "Please repeat that", "Palihog sulita", "Pakiulit nga"),
    ("quick", "Please speak slowly", "Palihog maghambal sing hinay-hinay", "Pakibagalan ang pagsasalita"),
    ("quick", "Wait a moment", "Hulat anay", "Maghintay lang"),
    ("quick", "Stop", "Untat", "Tumigil"),

    # ---------------- needs ----------------
    ("needs", "I am hungry", "Ginagutom ako", "Nagugutom ako"),
    ("needs", "I am thirsty", "Ginauhaw ako", "Nauuhaw ako"),
    ("needs", "I want water", "Gusto ko sang tubig", "Gusto ko ng tubig"),
    ("needs", "I want to eat", "Gusto ko magkaon", "Gusto kong kumain"),
    ("needs", "I need the bathroom", "Kinahanglan ko magkadto sa kasilyas", "Kailangan ko ang banyo"),
    ("needs", "I am tired", "Kapoy ako", "Pagod ako"),
    ("needs", "I want to sleep", "Gusto ko matulog", "Gusto kong matulog"),
    ("needs", "I want to rest", "Gusto ko magpahuway", "Gusto kong magpahinga"),
    ("needs", "Please help me", "Palihog buligi ako", "Tulungan mo ako"),
    ("needs", "I am cold", "Ginatugnaw ako", "Nilalamig ako"),
    ("needs", "I feel hot", "Mainit sa akon", "Naiinitan ako"),
    ("needs", "Please come here", "Palihog kadto diri", "Pakilapit dito"),

    # ---------------- greetings ----------------
    ("greetings", "Hello", "Kamusta", "Kumusta"),
    ("greetings", "Good morning", "Maayong aga", "Magandang umaga"),
    ("greetings", "Good afternoon", "Maayong hapon", "Magandang hapon"),
    ("greetings", "Good evening", "Maayong gab-i", "Magandang gabi"),
    ("greetings", "How are you?", "Kamusta ka?", "Kumusta ka?"),
    ("greetings", "I am fine", "Maayo man ako", "Ayos lang ako"),
    ("greetings", "What is your name?", "Ano ang imo ngalan?", "Ano ang pangalan mo?"),
    ("greetings", "Nice to meet you", "Nalipay ako nga nakilala ta ka", "Ikinagagalak kitang makilala"),
    ("greetings", "You are welcome", "Wala sang anuman", "Walang anuman"),
    ("greetings", "Excuse me", "Pasayloha ako", "Paumanhin"),
    ("greetings", "See you again", "Asta sa liwat", "Hanggang sa muli"),
    ("greetings", "Take care", "Halong", "Mag-iingat ka"),

    # ---------------- feelings ----------------
    ("feelings", "I am happy", "Nalipay ako", "Masaya ako"),
    ("feelings", "I am sad", "Masubo ako", "Malungkot ako"),
    ("feelings", "I am scared", "Hinadlukan ako", "Natatakot ako"),
    ("feelings", "I am angry", "Akig ako", "Galit ako"),
    ("feelings", "I am okay", "Okay lang ako", "Ayos lang ako"),
    ("feelings", "I am not okay", "Indi ako okay", "Hindi ako ayos"),
    ("feelings", "I love you", "Palangga ta ka", "Mahal kita"),
    ("feelings", "I miss you", "Ginahidlaw ako sa imo", "Namimiss kita"),
    ("feelings", "I am worried", "Nagakabalaka ako", "Nag-aalala ako"),
    ("feelings", "I am bored", "Ginaboring ako", "Nababagot ako"),
    ("feelings", "Thank you for helping me", "Salamat sa pagbulig sa akon", "Salamat sa pagtulong sa akin"),
    ("feelings", "I am sorry", "Pasensya na", "Patawad"),

    # ---------------- health ----------------
    ("health", "I am in pain", "Ginasakitan ako", "Nasasaktan ako"),
    ("health", "My head hurts", "Ginasakit ang akon ulo", "Masakit ang ulo ko"),
    ("health", "My stomach hurts", "Ginasakit ang akon tiyan", "Masakit ang tiyan ko"),
    ("health", "My chest hurts", "Ginasakit ang akon dughan", "Masakit ang dibdib ko"),
    ("health", "I feel dizzy", "Ginalipong ako", "Nahihilo ako"),
    ("health", "It is hard to breathe", "Budlay ako makaginhawa", "Hirap akong huminga"),
    ("health", "I need my medicine", "Kinahanglan ko ang akon bulong", "Kailangan ko ang gamot ko"),
    ("health", "Please call the doctor", "Palihog tawga ang doktor", "Pakitawag ang doktor"),
    ("health", "Please call my family", "Palihog tawga ang akon pamilya", "Pakitawag ang pamilya ko"),
    ("health", "Take me to the hospital", "Dalha ako sa ospital", "Dalhin mo ako sa ospital"),
    ("health", "Emergency! I need help!", "Emergency! Kinahanglan ko sang bulig!", "Emergency! Kailangan ko ng tulong!"),
    ("health", "I feel better now", "Mas maayo na ako subong", "Mas mabuti na ako ngayon"),

    # ---------------- food ----------------
    ("food", "Rice", "Kan-on", "Kanin"),
    ("food", "Water", "Tubig", "Tubig"),
    ("food", "Coffee", "Kape", "Kape"),
    ("food", "Bread", "Tinapay", "Tinapay"),
    ("food", "Fish", "Isda", "Isda"),
    ("food", "Chicken", "Manok", "Manok"),
    ("food", "Vegetables", "Utanon", "Gulay"),
    ("food", "Fruit", "Prutas", "Prutas"),
    ("food", "It is delicious", "Namit", "Masarap"),
    ("food", "More please", "Palihog dugangi", "Dagdagan pa, pakiusap"),
    ("food", "Enough, thank you", "Tama na, salamat", "Tama na, salamat"),
    ("food", "I am full", "Bus-og na ako", "Busog na ako"),

    # ---------------- people ----------------
    ("people", "Mother", "Nanay", "Nanay"),
    ("people", "Father", "Tatay", "Tatay"),
    ("people", "Brother", "Utod nga lalaki", "Kapatid na lalaki"),
    ("people", "Sister", "Utod nga bayi", "Kapatid na babae"),
    ("people", "Grandmother", "Lola", "Lola"),
    ("people", "Grandfather", "Lolo", "Lolo"),
    ("people", "Friend", "Abyan", "Kaibigan"),
    ("people", "Teacher", "Manunudlo", "Guro"),
    ("people", "Doctor", "Doktor", "Doktor"),
    ("people", "Nurse", "Nars", "Nars"),
    ("people", "Caregiver", "Manug-atipan", "Tagapag-alaga"),
    ("people", "Where is my family?", "Diin ang akon pamilya?", "Nasaan ang pamilya ko?"),

    # ---------------- places ----------------
    ("places", "I want to go home", "Gusto ko magpauli", "Gusto kong umuwi"),
    ("places", "I want to go outside", "Gusto ko magguwa", "Gusto kong lumabas"),
    ("places", "Take me to the bathroom", "Dalha ako sa kasilyas", "Dalhin mo ako sa banyo"),
    ("places", "I want to go to church", "Gusto ko magkadto sa simbahan", "Gusto kong pumunta sa simbahan"),
    ("places", "House", "Balay", "Bahay"),
    ("places", "School", "Eskwelahan", "Paaralan"),
    ("places", "Market", "Merkado", "Palengke"),
    ("places", "Hospital", "Ospital", "Ospital"),
    ("places", "Pharmacy", "Botika", "Botika"),
    ("places", "Please take me there", "Palihog dalha ako didto", "Pakidala ako doon"),
    ("places", "It is far", "Malayo ina", "Malayo iyon"),
    ("places", "It is near", "Malapit ina", "Malapit lang iyon"),
]


def build() -> dict:
    """Return the seed document written to data/phrases.json."""
    phrases = []
    for index, (cat, en, hil, tl) in enumerate(_P, start=1):
        phrases.append({
            "id": f"d{index:03d}",
            "cat": cat,
            "en": en,
            "hil": hil,
            "tl": tl,
            "custom": False,
        })
    return {"version": 1, "categories": CATEGORIES, "phrases": phrases}
