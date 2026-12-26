# Gömülü yazı tipleri ve Lucide tarzı ince çizgili vektör SVG ikon motoru

from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QFont, QFontDatabase, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"

_FONTS_LOADED = False
_SERIF_FAMILY = "Lora"
_SANS_FAMILY = "Plus Jakarta Sans"
_ICON_CACHE: dict[tuple[str, str, int], QIcon] = {}
_PIXMAP_CACHE: dict[tuple[str, str, int], QPixmap] = {}

# Lucide-style 24x24 outline SVG paths (1.75px rounded strokes)
SVG_PATHS: dict[str, str] = {
    "brand-owl": (
        '<path d="M5 10.5C5 6.8 7.8 4.5 12 4.5s7 2.3 7 6v2.2c0 3.7-2.8 6.8-7 6.8s-7-3.1-7-6.8z"/>'
        '<circle cx="9.2" cy="11.2" r="2.2"/><circle cx="14.8" cy="11.2" r="2.2"/>'
        '<path d="M11.4 11.2h1.2"/><path d="M11.2 14.5l.8 1.2.8-1.2"/>'
        '<path d="M6.2 6.6L4.5 4.2"/><path d="M17.8 6.6l1.7-2.4"/>'
    ),
    "gauge-high": (
        '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/>'
        '<path d="M9.5 21v-6.5h5V21"/>'
    ),
    "book-open": (
        '<path d="M2 5.5A2.5 2.5 0 0 1 4.5 3H12v16H4.5A2.5 2.5 0 0 0 2 21.5z"/>'
        '<path d="M22 5.5A2.5 2.5 0 0 0 19.5 3H12v16h7.5A2.5 2.5 0 0 1 22 21.5z"/>'
    ),
    "book": (
        '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>'
    ),
    "users": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "right-left": (
        '<path d="M16 3l4 4-4 4"/><path d="M20 7H4"/>'
        '<path d="M8 21l-4-4 4-4"/><path d="M4 17h16"/>'
    ),
    "bookmark": (
        '<path d="M19 21l-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>'
    ),
    "chart-column": (
        '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>'
    ),
    "chart-bar": (
        '<path d="M3 3v18h18"/><path d="M7 16h8"/><path d="M7 11h12"/><path d="M7 6h5"/>'
    ),
    "chart-pie": (
        '<path d="M21.21 15.89A10 10 0 1 1 8 2.83"/>'
        '<path d="M22 12A10 10 0 0 0 12 2v10z"/>'
    ),
    "user-shield": (
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'
        '<circle cx="12" cy="10" r="2.2"/><path d="M8.8 15.5a3.5 3.5 0 0 1 6.4 0"/>'
    ),
    "shield-halved": (
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 2v20"/>'
    ),
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "plus": '<path d="M12 5v14"/><path d="M5 12h14"/>',
    "feather-pointed": (
        '<path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L5 10.5V19h8.5z"/>'
        '<path d="M16 8L2 22"/><path d="M17.5 15H9"/>'
    ),
    "tags": (
        '<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/>'
        '<circle cx="7" cy="7" r="1.2"/>'
    ),
    "pen-to-square": (
        '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>'
        '<path d="M18.5 2.5a2.12 2.12 0 0 1 3 3L12 15l-4 1 1-4z"/>'
    ),
    "trash-can": (
        '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/>'
        '<path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
        '<path d="M10 11v6"/><path d="M14 11v6"/>'
    ),
    "magnifying-glass": (
        '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/>'
    ),
    "filter-circle-xmark": (
        '<path d="M22 3H2l8 9.46V19l4 2v-8.54L22 3z"/>'
    ),
    "bolt": '<path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>',
    "arrows-rotate": (
        '<path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/>'
        '<path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/>'
        '<path d="M16 16h5v5"/>'
    ),
    "rotate-left": (
        '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>'
    ),
    "coins": (
        '<circle cx="9" cy="9" r="6"/><path d="M15.47 10.53A6 6 0 1 1 10.53 15.47"/>'
        '<path d="M9 6.5v5"/><path d="M7.5 8.5h3"/>'
    ),
    "hand-holding": (
        '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H19v16H6.5a2.5 2.5 0 0 0-2.5 1.5z"/>'
        '<path d="M12 7v6"/><path d="M9 10l3-3 3 3"/>'
    ),
    "user-plus": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="8.5" cy="7" r="4"/>'
        '<path d="M20 8v6"/><path d="M23 11h-6"/>'
    ),
    "user-pen": (
        '<path d="M12 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="8.5" cy="7" r="4"/>'
        '<path d="M18.5 11.5a2 2 0 0 1 2.8 2.8L15 20.6l-3.5.9.9-3.5z"/>'
    ),
    "user-xmark": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="8.5" cy="7" r="4"/>'
        '<path d="M18 8l5 5"/><path d="M23 8l-5 5"/>'
    ),
    "user-tie": (
        '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
        '<circle cx="12" cy="7" r="4"/>'
    ),
    "ban": '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/>',
    "triangle-exclamation": (
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<path d="M12 9v4"/><path d="M12 17h.01"/>'
    ),
    "globe": (
        '<circle cx="12" cy="12" r="9"/><path d="M3.6 9h16.8"/><path d="M3.6 15h16.8"/>'
        '<path d="M12 3a13.5 13.5 0 0 0 0 18"/><path d="M12 3a13.5 13.5 0 0 1 0 18"/>'
    ),
    "key": (
        '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.8 12.2L21 2"/>'
        '<path d="M17 6l3 3"/><path d="M14 9l2 2"/>'
    ),
    "lock": (
        '<rect x="4" y="11" width="16" height="10" rx="2"/>'
        '<path d="M8 11V7a4 4 0 0 1 8 0v4"/>'
    ),
    "arrow-right-from-bracket": (
        '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>'
        '<path d="M16 17l5-5-5-5"/><path d="M21 12H9"/>'
    ),
    "code": '<path d="M16 18l6-6-6-6"/><path d="M8 6l-6 6 6 6"/>',
    "file-csv": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 2v6h6"/><path d="M8 13h8"/><path d="M8 17h8"/>'
    ),
    "file-pdf": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 2v6h6"/><path d="M12 18v-6"/><path d="M9 15l3 3 3-3"/>'
    ),
    "trophy": (
        '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/>'
        '<path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/>'
        '<path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/>'
        '<path d="M18 2H6v7a6 6 0 0 0 12 0V2z"/>'
    ),
    "calendar-plus": (
        '<rect x="3" y="4" width="18" height="18" rx="2"/>'
        '<path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>'
        '<path d="M12 14v4"/><path d="M10 16h4"/>'
    ),
    "circle-xmark": (
        '<circle cx="12" cy="12" r="9"/><path d="M15 9l-6 6"/><path d="M9 9l6 6"/>'
    ),
    "money-bill-wave": (
        '<rect x="2" y="6" width="20" height="12" rx="2"/>'
        '<circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01"/><path d="M18 12h.01"/>'
    ),
    "hand-holding-dollar": (
        '<circle cx="12" cy="12" r="9"/><path d="M12 7v10"/>'
        '<path d="M15 9.5a2.5 2.5 0 0 0-5 0c0 2 5 1.5 5 3.5a2.5 2.5 0 0 1-5 0"/>'
    ),
}


def load_bundled_fonts() -> tuple[str, str]:
    # Gömülü Lora ve Plus Jakarta Sans yazı tiplerini yükle
    global _FONTS_LOADED, _SERIF_FAMILY, _SANS_FAMILY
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


def fa_pixmap(name: str, color: str = "#5B4431", size: int = 16) -> QPixmap:
    # İnce çizgili vektör SVG ikonunu 2x HiDPI QPixmap olarak çiz
    cache_key = (name, color, size)
    cached = _PIXMAP_CACHE.get(cache_key)
    if cached is not None:
        return cached

    scale = 2
    px_size = size * scale
    pixmap = QPixmap(px_size, px_size)
    pixmap.fill(Qt.GlobalColor.transparent)

    inner = SVG_PATHS.get(name, SVG_PATHS["book"])
    svg_xml = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg_xml.encode("utf-8")))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, px_size, px_size))
    painter.end()

    pixmap.setDevicePixelRatio(float(scale))
    _PIXMAP_CACHE[cache_key] = pixmap
    return pixmap


def fa_icon(name: str, color: str = "#5B4431", size: int = 16) -> QIcon:
    # Önbellekli vektör QIcon üreticisi
    cache_key = (name, color, size)
    cached = _ICON_CACHE.get(cache_key)
    if cached is not None:
        return cached

    icon = QIcon(fa_pixmap(name, color=color, size=size))
    _ICON_CACHE[cache_key] = icon
    return icon
