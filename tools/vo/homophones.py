"""Homophone table: how Whisper mishears a take, and the word it was actually going for.

`whisper_transcript` is *evidence* — what the machine heard — and is never rewritten. But a take
whose only difference from its `clip_text` is a homophone was scored `PARTIAL`, which reads as "the
recording may be wrong" when in fact the recording is right and the transcription is not. The owner
named three of these: «Считу» is «щиту», «Изда» is «пизда», «Свод подкатил» is «SWAT подкатил».

This module canonicalises *both* the expected and the heard words through one table, so a
consistent mishearing cancels out. `HOMOPHONES` is keyed by language and maps a heard spelling to
the intended one; `canon()` lowercases, folds ё, strips punctuation and respells word by word.

Adding a pair is how a new mishearing is recorded — prefer this to editing a transcript, which
would destroy the evidence the verdict rests on.
"""
from __future__ import annotations

import re

_WORD = re.compile(r"[a-zа-я0-9']+")

#: heard -> intended. One table per language; the same spelling in both is fine.
HOMOPHONES: dict[str, dict[str, str]] = {
    "en": {
        # unit names take the worst of it: ASR has no idea what a Dozer is
        "dosa": "dozer", "doza": "dozer", "doze": "dozer", "dozer": "dozer",
        "cloak": "cloaker", "cloca": "cloaker", "cloaker": "cloaker",
        "tays": "taser", "taysa": "taser", "tasa": "taser", "tase": "taser",
        "chaser": "taser", "josa": "dozer", "taser": "taser", "torrent": "turret",
        "card": "guard", "guards": "guard",
        # equipment and actions
        "cups": "cuffs", "cuff": "cuffs",
        "chopla": "chopper", "bane": "bain",
        "lost": "last",
        "chikot": "keycard", "keycard": "keycard",
        "arribus": "arivus",
    },
    "ru": {
        # the transcribers' spellings of words the takes say correctly
        "свад": "swat", "свод": "swat", "свата": "swat",
        "считавик": "щитовик", "щитавик": "щитовик", "шитовик": "щитовик",
        "считу": "щиту", "щиту": "щиту",
        "изда": "пизда",
        "гас": "газ",
        "мишки": "мешки",
        "ввях": "вверх",
        "оптечка": "аптечка", "обтечка": "аптечка",
        "считовик": "щитовик", "герайт": "геральт", "платва": "плотва",
        "гульдазер": "бульдозер", "снайкера": "снайпера", "нашал": "нашел",
        "роботает": "работает",
        "хуе": "хуя",
        "вохлатит": "хватит",
        "подождусь": "подожду",
        "застарим": "заставим",
        "вяжу": "вижу",
        "жило": "живо",
    },
}

#: how a *line* names a unit when it does not use the plain word — an inflected form, a nickname,
#: or (for the deliberate misreadings the owner corrected) a homophone of the unit word itself.
#: Keys are the unit after `mark.`/`kill.`; values are lowercase stems that count as naming it.
#: «Изда жирному» is «пизда жирному» and «Считу» is «щиту», so those two *do* name their unit;
#: only the medic line, a sarcastic "put a plantain on it", does not.
UNIT_WORDS: dict[str, tuple[str, ...]] = {
    "cloaker": ("cloak", "клок"),
    "dozer": ("dozer", "bulldoz", "бульдоз", "жирн"),
    "medic": ("medic", "медик"),
    "shield": ("shield", "щит", "шит", "счит", "считу"),
    "sniper": ("sniper", "снайпер"),
    "taser": ("taser", "tazer", "тейзер", "шокер"),
    "turret": ("turret", "турель"),
    "guard": ("guard", "охран"),
    "camera": ("camera", "камер"),
}


def names_unit(line: str, unit: str) -> bool:
    """Does this line name `unit` (after `mark.`/`kill.`), allowing inflection and nicknames?"""
    text = (line or "").lower().replace("ё", "е")
    return any(stem in text for stem in UNIT_WORDS.get(unit, ()))


#: multi-word mishearings, applied before the word table (language -> heard phrase -> intended)
PHRASES: dict[str, dict[str, str]] = {
    "en": {
        "those are neutralized": "dozer neutralized",
        "cloak unneutralized": "cloaker neutralized",
        "cloak is spotted": "cloaker spotted",
        "tays are down": "taser down",
        "tase it down": "taser down",
        "tays are spotted": "taser spotted",
        "tasa spotted": "taser spotted",
        "dosa spoted": "dozer spotted",
        "those are spotted": "dozer spotted",
        "doze is spotted": "dozer spotted",
        "a ride's here": "our ride's here",
        "got the key card": "got the keycard",
        "onto the next one": "on to the next one",
        "taking a loot": "taking our loot",
        "get the key card": "get the keycard",
        "going to": "gonna",          # ASR expands the contraction; the take says "gonna"
    },
    "ru": {
        "стой тот": "стой тут",
        "минустейзер": "минус тейзер",
        "копы в винтиляци": "копы в вентиляции",
        "внаручники": "в наручники",
        "не работает ни хуя": "не работает нихуя",
        "пристрелю на хуй": "пристрелю нахуй",
        "начнется экшн": "начнется экшен",
        "они забирают луд": "они забирают лут",
        "мет сумка сдесь": "мед сумка здесь",
        "не роботает не хуе": "не работает нихуя",
        "это вохлатит": "этого хватит",
        "считавик труп": "щитовик труп",
        "наручники живо": "наручники живо",
    },
}


def words(text: str) -> list[str]:
    """Lowercased, ё-folded word list: the comparison unit for both sides."""
    return _WORD.findall(text.lower().replace("ё", "е"))


def canon(text: str, language: str = "en") -> list[str]:
    """The words of `text` with every known mishearing respelled to the intended word."""
    flat = " ".join(words(text))
    for heard, intended in PHRASES.get(language, {}).items():
        flat = flat.replace(heard, intended)
    table = HOMOPHONES.get(language, {})
    return [table.get(w, w) for w in _WORD.findall(flat)]


def respellings(text: str, language: str = "en") -> list[tuple[str, str]]:
    """The (heard, intended) pairs `canon` actually applied to `text` — for the verdict note."""
    raw = words(text)
    fixed = canon(text, language)
    if len(raw) != len(fixed):        # a phrase was rewritten: report it whole
        return [(t, c) for t, c in PHRASES.get(language, {}).items() if t in " ".join(raw)]
    return [(a, b) for a, b in zip(raw, fixed) if a != b]
