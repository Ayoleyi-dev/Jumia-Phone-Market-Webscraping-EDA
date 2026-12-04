"""Extract RAM, storage, screen and battery from Jumia phone listing titles.

Titles are written by sellers, not by Jumia, so there is no single format.
Formats observed in this dataset:

    "128GB ROM + 8GB RAM"        storage first, both labelled
    "8GBRAM/256GB ROM"           no space before RAM
    "(256GB + 8GB)"              unlabelled, storage first
    "128+4GB"                    unlabelled, unit only on the second number
    "12GB RAM - 512GB ROM"       labelled, dash separated
    "6GB/128GB"                  unlabelled, RAM first
    "256+8"                      unlabelled, no units at all
    "6G+128G"                    single-letter unit
    "2 Go De Ram/64 Go De Rom"   French
    "12GB - 1TB"                 terabyte storage

A trap worth naming: "4G" and "5G" are network generations, not capacities.
Accepting a bare "G" as gigabytes reads "Galaxy S20 5G" as 5GB of RAM, which
silently corrupts about a fifth of the rows. Bare "G" is therefore only
honoured inside an explicit pair such as "6G+128G".
"""
from __future__ import annotations

import re

# Capacities that are plausible on a phone, in GB.
RAM_VALUES = {1, 2, 3, 4, 5, 6, 8, 12, 16, 18, 24}
STORAGE_VALUES = {8, 16, 32, 64, 128, 256, 512, 1024, 2048}

# Bare "G" is deliberately excluded here. See the module docstring.
_UNIT = r"(?:GB|GO|TB)"
_RAM_WORD = r"(?:RAM|MEMORY)"
_ROM_WORD = r"(?:ROM|STORAGE|INTERNAL)"

_RAM_LABELLED = [
    re.compile(rf"(\d+(?:\.\d+)?)\s*(GB|GO|TB)\s*(?:DE\s*)?{_RAM_WORD}", re.I),
    re.compile(rf"{_RAM_WORD}\s*:?\s*(\d+(?:\.\d+)?)\s*(GB|GO|TB)", re.I),
]
_ROM_LABELLED = [
    re.compile(rf"(\d+(?:\.\d+)?)\s*(GB|GO|TB)\s*(?:DE\s*)?{_ROM_WORD}", re.I),
    re.compile(rf"{_ROM_WORD}\s*:?\s*(\d+(?:\.\d+)?)\s*(GB|GO|TB)", re.I),
]

_CAPACITY = re.compile(rf"(\d+(?:\.\d+)?)\s*({_UNIT})\b", re.I)
# "256+8", "6G+128G", "128/6GB" - a unit on either side is optional.
_BARE_PAIR = re.compile(r"\b(\d{1,4})\s*(?:GB|GO|G)?\s*[+/]\s*(\d{1,4})\s*(?:GB|GO|G|TB)?\b", re.I)
# A leading digit means this is part of a larger number: "55.5 inch" is a TV.
_SCREEN = re.compile(r"(?<!\d)(\d[.,]\d{1,2})\s*(?:''|\"|”|’’|inch|inches|\b)", re.I)
_BATTERY = re.compile(r"(\d{3,5})\s*mah", re.I)


def _to_gb(value: str, unit: str) -> float:
    """Normalise a capacity to GB. TB is treated as 1024 GB."""
    return float(value) * 1024 if unit.upper() == "TB" else float(value)


def _first_labelled(title: str, patterns: list[re.Pattern]) -> float | None:
    for pattern in patterns:
        found = pattern.search(title)
        if found:
            return _to_gb(found.group(1), found.group(2))
    return None


def _bare_pair_tokens(title: str) -> list[float]:
    """Capacities from an unlabelled pair such as "128+4GB" or "6G+128G".

    Camera specs look identical: "(50/8)MP" would otherwise contribute an 8
    and be mistaken for 8GB of RAM. A pair is only accepted when one side is
    a real storage size of 32GB or more, which camera megapixels never are.
    """
    tokens: list[float] = []
    for left, right in _BARE_PAIR.findall(title):
        pair = [float(left), float(right)]
        if any(int(v) in STORAGE_VALUES and v >= 32 for v in pair):
            tokens.extend(pair)
    return tokens


def _plausible(value: float | None, allowed: set[int]) -> float | None:
    if value is None or value != int(value):
        return None
    return value if int(value) in allowed else None


def parse_ram_storage(title: str) -> tuple[float | None, float | None]:
    """Return (ram_gb, storage_gb) for a listing title.

    Explicit RAM/ROM labels win. Whatever is still missing is taken from the
    remaining capacity tokens, where the larger plausible value becomes
    storage and the smaller becomes RAM.
    """
    if not isinstance(title, str) or not title.strip():
        return None, None

    ram = _plausible(_first_labelled(title, _RAM_LABELLED), RAM_VALUES)
    storage = _plausible(_first_labelled(title, _ROM_LABELLED), STORAGE_VALUES)
    if ram is not None and storage is not None:
        return ram, storage

    tokens = [_to_gb(num, unit) for num, unit in _CAPACITY.findall(title)]
    tokens += _bare_pair_tokens(title)
    if not tokens:
        return ram, storage

    if storage is None:
        options = [t for t in tokens if int(t) in STORAGE_VALUES and (ram is None or t > ram)]
        if options:
            storage = max(options)
    if ram is None:
        options = [t for t in tokens if int(t) in RAM_VALUES and (storage is None or t < storage)]
        if options:
            ram = min(options)
    return ram, storage


def parse_screen_inches(title: str) -> float | None:
    """Return screen size in inches when the title states a credible one."""
    if not isinstance(title, str):
        return None
    for raw in _SCREEN.findall(title):
        size = float(raw.replace(",", "."))
        if 3.0 <= size <= 8.5:
            return size
    return None


def parse_battery_mah(title: str) -> float | None:
    if not isinstance(title, str):
        return None
    found = _BATTERY.search(title)
    if not found:
        return None
    mah = float(found.group(1))
    return mah if 1000 <= mah <= 12000 else None


def has_5g(title: str) -> int:
    """1 when the title advertises 5G. Matched on the network token only."""
    return int(bool(isinstance(title, str) and re.search(r"(?<![\w.])5\s?G\b(?!B)", title, re.I)))


def is_tablet(title: str) -> int:
    return int(bool(isinstance(title, str) and re.search(r"\b(tab|tablet|ipad)\b", title, re.I)))


def model_key(brand: str, title: str) -> str:
    """Coarse model-family key used to group listings during validation.

    The same handset appears many times with different colours, sellers and
    bundles. Splitting those rows across train and test would leak the answer,
    so rows are grouped by brand plus the first few meaningful title tokens.
    """
    text = re.sub(r"\(.*?\)", " ", str(title).upper())
    text = re.sub(r"[^A-Z0-9 ]", " ", text)
    stop = {str(brand).upper(), "SMARTPHONE", "PHONE", "MOBILE", "DUAL", "SIM",
            "ANDROID", "NEW", "GB", "ROM", "RAM", "LTE"}
    kept = [w for w in text.split() if w not in stop and not (w.isdigit() and len(w) > 2)][:3]
    return f"{str(brand).upper()}|{' '.join(kept)}"
