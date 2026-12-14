"""Umrechnung zwischen Modbus-Registern (16-Bit-Wörtern) und echten Werten.

Ein Modbus-Register enthält immer genau 16 Bit. Größere Werte (32-Bit-Zahlen,
Gleitkommazahlen, Texte) sind über mehrere Register verteilt. Hersteller
legen die Reihenfolge der Wörter und Bytes unterschiedlich fest. Deshalb
gibt es hier die Parameter ``word_order`` und ``byte_order``.
"""
from __future__ import annotations

import math
import struct

# Anzahl Register pro Datentyp (None = variabel, z.B. Text)
TYPE_SIZES: dict[str, int | None] = {
    "uint16": 1,
    "int16": 1,
    "uint32": 2,
    "int32": 2,
    "float32": 2,
    "uint64": 4,
    "int64": 4,
    "float64": 4,
    "string": None,
    "bool": 1,
}

TYPE_LABELS = {
    "uint16": "uint16 – Ganzzahl 0…65535",
    "int16": "int16 – Ganzzahl ±32767",
    "uint32": "uint32 – Ganzzahl (2 Register)",
    "int32": "int32 – Ganzzahl ± (2 Register)",
    "float32": "float32 – Kommazahl (2 Register)",
    "uint64": "uint64 – Ganzzahl (4 Register)",
    "int64": "int64 – Ganzzahl ± (4 Register)",
    "float64": "float64 – Kommazahl (4 Register)",
    "string": "string – Text",
    "bool": "bool – Ein/Aus",
}

_STRUCT = {
    "uint16": "H", "int16": "h",
    "uint32": "I", "int32": "i", "float32": "f",
    "uint64": "Q", "int64": "q", "float64": "d",
}

# Werte, die viele Geräte (u.a. SunSpec) für "nicht vorhanden" benutzen
NOT_AVAILABLE = {
    "uint16": 0xFFFF, "int16": -0x8000,
    "uint32": 0xFFFFFFFF, "int32": -0x80000000,
}


def register_count(dtype: str, count: int | None = None) -> int:
    size = TYPE_SIZES.get(dtype)
    if size is None:
        return max(1, int(count or 1))
    return size


def regs_to_bytes(regs, word_order: str = "big", byte_order: str = "big") -> bytes:
    words = list(regs)
    if word_order == "little":
        words.reverse()
    out = bytearray()
    for w in words:
        hi, lo = (w >> 8) & 0xFF, w & 0xFF
        out += bytes((hi, lo)) if byte_order == "big" else bytes((lo, hi))
    return bytes(out)


def bytes_to_regs(data: bytes, word_order: str = "big", byte_order: str = "big") -> list[int]:
    regs = []
    for i in range(0, len(data), 2):
        a, b = data[i], data[i + 1]
        regs.append((a << 8) | b if byte_order == "big" else (b << 8) | a)
    if word_order == "little":
        regs.reverse()
    return regs


def decode_raw(regs, dtype: str, word_order: str = "big", byte_order: str = "big"):
    """Wandelt Register in den Rohwert um (ohne Faktor)."""
    if dtype == "bool":
        return bool(regs[0])
    if dtype == "string":
        data = regs_to_bytes(regs, "big", byte_order)
        # 0x00 und 0xFF gelten als Füllzeichen (manche Geräte füllen mit 0xFFFF)
        return data.split(b"\x00")[0].rstrip(b"\xff").decode("latin-1").strip()
    n = TYPE_SIZES[dtype]
    if len(regs) < n:
        raise ValueError(f"{dtype} braucht {n} Register, erhalten: {len(regs)}")
    data = regs_to_bytes(regs[:n], word_order, byte_order)
    return struct.unpack(">" + _STRUCT[dtype], data)[0]


def decode(regs, dtype: str, word_order: str = "big", byte_order: str = "big",
           scale: float = 1.0, offset: float = 0.0):
    """Wandelt Register in den fertigen Wert um (mit Faktor und Offset)."""
    raw = decode_raw(regs, dtype, word_order, byte_order)
    if isinstance(raw, (str, bool)):
        return raw
    if scale != 1 or offset:
        value = raw * scale + offset
        if isinstance(value, float) and value.is_integer() and abs(value) < 1e15 and scale >= 1:
            return int(value)
        return value
    return raw


def is_not_available(regs, dtype: str, word_order="big", byte_order="big") -> bool:
    if dtype == "string":
        return bool(regs) and all(r == 0xFFFF for r in regs)
    try:
        raw = decode_raw(regs, dtype, word_order, byte_order)
    except Exception:
        return False
    if isinstance(raw, float):
        return math.isnan(raw)
    return dtype in NOT_AVAILABLE and raw == NOT_AVAILABLE[dtype]


def encode(value, dtype: str, word_order: str = "big", byte_order: str = "big",
           scale: float = 1.0, offset: float = 0.0, count: int | None = None) -> list[int]:
    """Wandelt einen Wert in Register um (Umkehrung von decode)."""
    if dtype == "bool":
        return [1 if value in (True, 1, "1", "true", "True", "ein", "an", "on") else 0]
    if dtype == "string":
        n = register_count("string", count)
        data = str(value).encode("latin-1")[: n * 2].ljust(n * 2, b"\x00")
        return bytes_to_regs(data, "big", byte_order)
    raw = (float(value) - offset) / (scale or 1.0)
    if not dtype.startswith("float"):
        raw = int(round(raw))
    data = struct.pack(">" + _STRUCT[dtype], raw)
    return bytes_to_regs(data, word_order, byte_order)


def format_value(value, decimals: int = 3) -> str:
    if isinstance(value, bool):
        from .i18n import tr
        return tr("EIN") if value else tr("AUS")
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        text = f"{value:.{decimals}f}".rstrip("0").rstrip(".")
        from .i18n import decimal_comma
        if not text:
            return "0"
        return text.replace(".", ",") if decimal_comma() else text
    return str(value)


def ascii_of(reg: int) -> str:
    chars = []
    for b in ((reg >> 8) & 0xFF, reg & 0xFF):
        chars.append(chr(b) if 32 <= b < 127 else "·")
    return "".join(chars)


def interpretations(regs: list[int], start_address: int) -> list[dict]:
    """Zeigt jedes Register in allen gängigen Deutungen.

    Damit sieht man auch ohne Handbuch schnell, welche Deutung "vernünftig"
    aussieht (z.B. 230,4 bei einer Spannung).
    """
    rows = []
    for i, reg in enumerate(regs):
        row = {
            "address": start_address + i,
            "raw": reg,
            "hex": f"0x{reg:04X}",
            "uint16": reg,
            "int16": reg - 0x10000 if reg & 0x8000 else reg,
            "ascii": ascii_of(reg),
        }
        pair = regs[i:i + 2]
        if len(pair) == 2:
            for label, wo in (("ABCD", "big"), ("CDAB", "little")):
                row[f"uint32_{label}"] = decode_raw(pair, "uint32", wo)
                row[f"int32_{label}"] = decode_raw(pair, "int32", wo)
                f = decode_raw(pair, "float32", wo)
                row[f"float32_{label}"] = f
        rows.append(row)
    return rows


def plausible_float(f: float) -> bool:
    """Grobe Heuristik: sieht eine float32 wie ein echter Messwert aus?"""
    if math.isnan(f) or math.isinf(f):
        return False
    return f == 0.0 or 1e-4 <= abs(f) <= 1e9
