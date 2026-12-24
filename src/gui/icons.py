# Gömülü yazı tipleri ve FontAwesome 6 ikon yardımcıları

import json
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPainter,
    QPixmap,
)

FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"

_FONTS_LOADED = False
_FA_FAMILY = "Font Awesome 6 Free Solid"
_SERIF_FAMILY = "Lora"
_SANS_FAMILY = "Plus Jakarta Sans"
_CHARMAP: dict[str, str] = {}
_ICON_CACHE: dict[tuple[str, str, int], QIcon] = {}


def load_bundled_fonts() -> tuple[str, str]:
    # Proje içindeki Lora, Plus Jakarta Sans ve FontAwesome 6 fontlarını sisteme kurmadan yükle
    global _FONTS_LOADED, _FA_FAMILY, _SERIF_FAMILY, _SANS_FAMILY, _CHARMAP
    if _FONTS_LOADED:
        return _SERIF_FAMILY, _SANS_FAMILY

    lora_path = FONTS_DIR / "Lora-Variable.ttf"
    if lora_path.exists():
        fid = QFontDatabase.addApplicationFont(str(lora_path))
        fams = QFontDatabase.applicationFontFamilies(fid)
        if fams:
            _SERIF_FAMILY = fams[0]

    sans_path = FONTS_DIR / "PlusJakartaSans-Variable.ttf"
    if sans_path.exists():
        fid = QFontDatabase.addApplicationFont(str(sans_path))
        fams = QFontDatabase.applicationFontFamilies(fid)
        if fams:
            _SANS_FAMILY = fams[0]

    fa_path = FONTS_DIR / "fa6-solid.ttf"
    if fa_path.exists():
        fid = QFontDatabase.addApplicationFont(str(fa_path))
        fams = QFontDatabase.applicationFontFamilies(fid)
        if fams:
            _FA_FAMILY = fams[0]

    cmap_path = FONTS_DIR / "fa6-solid-charmap.json"
    if cmap_path.exists():
        _CHARMAP = json.loads(cmap_path.read_text(encoding="utf-8"))

    _FONTS_LOADED = True
    return _SERIF_FAMILY, _SANS_FAMILY


def serif_font(pixel_size: int = 20, weight: QFont.Weight = QFont.Weight.Bold) -> QFont:
    load_bundled_fonts()
    font = QFont(_SERIF_FAMILY)
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    return font


def sans_font(pixel_size: int = 13, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    load_bundled_fonts()
    font = QFont(_SANS_FAMILY)
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    return font


def fa_pixmap(name: str, color: str = "#231F1D", size: int = 16) -> QPixmap:
    # FontAwesome 6 ikonunu 2x HiDPI keskinliğinde QPixmap olarak çiz
    load_bundled_fonts()
    scale = 2
    px_size = size * scale
    pixmap = QPixmap(px_size, px_size)
    pixmap.fill(Qt.GlobalColor.transparent)

    hex_code = _CHARMAP.get(name)
    if not hex_code:
        return pixmap

    glyph = chr(int(hex_code, 16))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

    font = QFont(_FA_FAMILY)
    font.setPixelSize(int(px_size * 0.84))
    font.setWeight(QFont.Weight.Black)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRect(0, 0, px_size, px_size), Qt.AlignmentFlag.AlignCenter, glyph)
    painter.end()

    pixmap.setDevicePixelRatio(float(scale))
    return pixmap


def fa_icon(name: str, color: str = "#231F1D", size: int = 16) -> QIcon:
    # Önbellekli FontAwesome 6 QIcon üreticisi
    cache_key = (name, color, size)
    cached = _ICON_CACHE.get(cache_key)
    if cached is not None:
        return cached

    icon = QIcon(fa_pixmap(name, color=color, size=size))
    _ICON_CACHE[cache_key] = icon
    return icon
