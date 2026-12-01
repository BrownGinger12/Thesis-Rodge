"""User-interface strings in English, Hiligaynon and Tagalog."""
from __future__ import annotations

STRINGS = {
    # ---- navigation -------------------------------------------------------
    "nav_phrases":   {"en": "Phrases",  "hil": "Mga Hambal", "tl": "Mga Parirala"},
    "nav_keyboard":  {"en": "Keyboard", "hil": "Teklado",    "tl": "Keyboard"},
    "nav_listen":    {"en": "Listen",   "hil": "Pamati",     "tl": "Makinig"},
    "nav_settings":  {"en": "Settings", "hil": "Setting",    "tl": "Setting"},
    "nav_exit":      {"en": "Exit",     "hil": "Guwa",       "tl": "Lumabas"},

    # ---- common actions ---------------------------------------------------
    "speak":         {"en": "Speak",       "hil": "Ihambal",     "tl": "Sabihin"},
    "stop":          {"en": "Stop",        "hil": "Untat",       "tl": "Itigil"},
    "clear":         {"en": "Clear",       "hil": "Panasa",      "tl": "Burahin"},
    "save":          {"en": "Save",       "hil": "I-save",      "tl": "I-save"},
    "cancel":        {"en": "Cancel",      "hil": "Kanselahon",  "tl": "Kanselahin"},
    "delete":        {"en": "Delete",      "hil": "Dulaon",      "tl": "Tanggalin"},
    "edit":          {"en": "Edit",        "hil": "Ilisan",      "tl": "Baguhin"},
    "done":          {"en": "Done",        "hil": "Human",       "tl": "Tapos"},
    "add":           {"en": "Add",         "hil": "Dugang",      "tl": "Magdagdag"},
    "back":          {"en": "Back",        "hil": "Balik",       "tl": "Bumalik"},
    "yes":           {"en": "Yes",         "hil": "Huo",         "tl": "Oo"},
    "no":            {"en": "No",          "hil": "Indi",        "tl": "Hindi"},

    # ---- phrase board -----------------------------------------------------
    "add_phrase":    {"en": "New phrase",   "hil": "Bag-o nga hambal", "tl": "Bagong parirala"},
    "edit_mode":     {"en": "Edit mode",    "hil": "Pag-ilis",         "tl": "Pag-edit"},
    "edit_mode_on":  {"en": "Edit mode ON - tap a phrase to change it",
                      "hil": "Pag-ilis ABLI - tandoga ang hambal agod ilisan",
                      "tl": "Pag-edit NAKABUKAS - pindutin ang parirala para baguhin"},
    "no_phrases":    {"en": "No phrases in this category yet.",
                      "hil": "Wala pa sang hambal sa sini nga kategorya.",
                      "tl": "Wala pang parirala sa kategoryang ito."},
    "favorites":     {"en": "Favourites",  "hil": "Pinalangga", "tl": "Paborito"},
    "recent":        {"en": "Recent",      "hil": "Bag-o lang", "tl": "Kasalukuyan"},

    # ---- keyboard ---------------------------------------------------------
    "type_here":     {"en": "Type your message here",
                      "hil": "I-type ang imo mensahe diri",
                      "tl": "I-type ang mensahe mo dito"},
    "save_as_phrase":{"en": "Save as phrase", "hil": "I-save bilang hambal", "tl": "I-save bilang parirala"},
    "space":         {"en": "space", "hil": "espasyo", "tl": "espasyo"},

    # ---- speech to text ---------------------------------------------------
    "tap_to_talk":   {"en": "Tap and speak", "hil": "Tandoga kag maghambal", "tl": "Pindutin at magsalita"},
    "listening":     {"en": "Listening...",  "hil": "Nagapamati...",        "tl": "Nakikinig..."},
    "processing":    {"en": "Processing...", "hil": "Ginaproseso...",       "tl": "Pinoproseso..."},
    "say_again":     {"en": "I did not catch that. Please try again.",
                      "hil": "Wala ko makuha. Palihog sulita.",
                      "tl": "Hindi ko naintindihan. Pakiulit."},
    "no_mic":        {"en": "No microphone found.",
                      "hil": "Wala sang mikropono nga nakit-an.",
                      "tl": "Walang nakitang mikropono."},
    "transcript":    {"en": "What I heard", "hil": "Ang akon nabatian", "tl": "Ang narinig ko"},
    "send_to_kb":    {"en": "Edit text",    "hil": "Ilisan ang teksto", "tl": "I-edit ang teksto"},

    # ---- settings ---------------------------------------------------------
    "language":        {"en": "Speaking language", "hil": "Lenguahe sa paghambal", "tl": "Wikang gagamitin"},
    "ui_language":     {"en": "Interface language",
                        "hil": "Lenguahe sang interface",
                        "tl": "Wika ng interface"},
    "ui_lang_en":      {"en": "Always English", "hil": "Pirme English", "tl": "Laging English"},
    "ui_lang_follow":  {"en": "Follow spoken language",
                        "hil": "Sunod sa ginahambal", "tl": "Sundan ang sinasalita"},
    "set_display":     {"en": "Display",        "hil": "Display",        "tl": "Display"},
    "set_speech":      {"en": "Speech output",  "hil": "Tingog",         "tl": "Tunog / Tinig"},
    "set_recognition": {"en": "Speech input",   "hil": "Pagpamati",      "tl": "Pakikinig"},
    "set_fullscreen":  {"en": "Fullscreen",     "hil": "Bug-os nga screen", "tl": "Buong screen"},
    "set_cursor":      {"en": "Hide mouse pointer", "hil": "Taguon ang pointer", "tl": "Itago ang pointer"},
    "set_icons":       {"en": "Show icons",     "hil": "Ipakita ang icon", "tl": "Ipakita ang icon"},
    "set_translations":{"en": "Show other languages on buttons",
                        "hil": "Ipakita ang iban nga lenguahe",
                        "tl": "Ipakita ang ibang wika"},
    "set_font":        {"en": "Text size",      "hil": "Kadaku sang teksto", "tl": "Laki ng teksto"},
    "set_rate":        {"en": "Speaking speed", "hil": "Kadasigon",      "tl": "Bilis ng pagsasalita"},
    "set_volume":      {"en": "Volume",         "hil": "Kabaskog",       "tl": "Lakas ng tunog"},
    "set_engine":      {"en": "Engine",         "hil": "Engine",         "tl": "Engine"},
    "set_mic":         {"en": "Microphone",     "hil": "Mikropono",      "tl": "Mikropono"},
    "whisper_size":    {"en": "Whisper model size",
                        "hil": "Kadaku sang Whisper model",
                        "tl": "Laki ng Whisper model"},
    "offline_only":    {"en": "Offline only (no internet)",
                        "hil": "Offline lang (wala sang internet)",
                        "tl": "Offline lang (walang internet)"},
    "set_snap":        {"en": "Match results to my phrases",
                        "hil": "Ipareho sa akon mga hambal",
                        "tl": "Itugma sa mga parirala ko"},
    "test":            {"en": "Test",           "hil": "Testingan",      "tl": "Subukan"},
    "about":           {"en": "About",          "hil": "Parte",          "tl": "Tungkol"},
    "auto":            {"en": "Automatic",      "hil": "Awtomatiko",     "tl": "Awtomatiko"},
    "none_found":      {"en": "not installed",  "hil": "wala na-install", "tl": "hindi naka-install"},
    "quit":            {"en": "Quit application", "hil": "Magguwa sa app", "tl": "Isara ang app"},
    "confirm_quit":    {"en": "Close the application?", "hil": "Isira ang app?", "tl": "Isara ang app?"},
    "confirm_delete":  {"en": "Delete this phrase?", "hil": "Dulaon ini nga hambal?", "tl": "Tanggalin ang pariralang ito?"},

    # ---- editor -----------------------------------------------------------
    "editor_title":  {"en": "Phrase editor", "hil": "Editor sang hambal", "tl": "Editor ng parirala"},
    "editor_hint":   {"en": "Fill in at least one language. Tap a tab to switch.",
                      "hil": "Sulati bisan isa nga lenguahe. Tandoga ang tab para magbaylo.",
                      "tl": "Punan ang kahit isang wika. Pindutin ang tab para magpalit."},
    "category":      {"en": "Category", "hil": "Kategorya", "tl": "Kategorya"},
    "saved":         {"en": "Saved", "hil": "Na-save", "tl": "Nai-save"},
    "empty_phrase":  {"en": "Type something first.", "hil": "Magsulat anay.", "tl": "Magsulat muna."},
}


def t(key: str, lang: str = "en") -> str:
    """Translate a UI key, falling back to English then to the key itself."""
    entry = STRINGS.get(key)
    if not entry:
        return key
    return entry.get(lang) or entry.get("en") or key
