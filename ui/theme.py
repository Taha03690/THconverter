"""Dark & Light QSS themes."""
from __future__ import annotations


DARK = {
    "bg":        "#0f1020",
    "surface":   "#181a2e",
    "surface2":  "#20223a",
    "surface3":  "#2a2c48",
    "border":    "#2f3150",
    "text":      "#ecedf7",
    "text_dim":  "#9a9cb8",
    "text_faint":"#6c6e8c",
    "success":   "#22c55e",
    "warning":   "#f59e0b",
    "danger":    "#ef4444",
}

LIGHT = {
    "bg":        "#f4f5fb",
    "surface":   "#ffffff",
    "surface2":  "#eef0f8",
    "surface3":  "#e3e6f2",
    "border":    "#d6d9e8",
    "text":      "#171827",
    "text_dim":  "#5b5d75",
    "text_faint":"#8b8da5",
    "success":   "#16a34a",
    "warning":   "#d97706",
    "danger":    "#dc2626",
}


def build_stylesheet(mode: str = "dark", accent: str = "#6C5CE7") -> str:
    c = DARK if mode == "dark" else LIGHT
    acc = accent
    acc_dim = _mix(accent, c["bg"], 0.7)
    acc_hover = _mix(accent, "#ffffff", 0.15)
    acc_press = _mix(accent, "#000000", 0.2)

    return f"""
    * {{ font-family: "Segoe UI", "Inter", "DejaVu Sans", sans-serif; }}
    QWidget {{
        background: transparent;
        color: {c['text']};
        font-size: 13px;
    }}
    QMainWindow, QDialog {{
        background: {c['bg']};
    }}
    QFrame#TopBar {{
        background: {c['surface']};
        border-bottom: 1px solid {c['border']};
    }}
    QFrame#Card {{
        background: {c['surface']};
        border: 1px solid {c['border']};
        border-radius: 14px;
    }}
    QFrame#SubCard {{
        background: {c['surface2']};
        border: 1px solid {c['border']};
        border-radius: 10px;
    }}
    QLabel#Title {{
        font-size: 20px;
        font-weight: 700;
        color: {c['text']};
    }}
    QLabel#Subtitle {{
        font-size: 13px;
        color: {c['text_dim']};
    }}
    QLabel#Brand {{
        font-size: 18px;
        font-weight: 800;
        letter-spacing: 1px;
        color: {c['text']};
    }}
    QLabel#BrandAccent {{
        font-size: 18px;
        font-weight: 800;
        letter-spacing: 1px;
        color: {acc};
    }}
    QLabel#SectionLabel {{
        font-size: 11px;
        font-weight: 700;
        color: {c['text_faint']};
        letter-spacing: 2px;
        text-transform: uppercase;
    }}
    QLabel#Dim {{ color: {c['text_dim']}; }}
    QLabel#Faint {{ color: {c['text_faint']}; font-size: 11px; }}

    /* ---------- Buttons ---------- */
    QPushButton {{
        background: {c['surface2']};
        color: {c['text']};
        border: 1px solid {c['border']};
        border-radius: 10px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton:hover {{ background: {c['surface3']}; }}
    QPushButton:pressed {{ background: {c['border']}; }}
    QPushButton:disabled {{ color: {c['text_faint']}; background: {c['surface']}; }}

    QPushButton#Accent {{
        background: {acc};
        color: #ffffff;
        border: 1px solid {acc};
        padding: 10px 22px;
        font-weight: 700;
    }}
    QPushButton#Accent:hover {{ background: {acc_hover}; border-color: {acc_hover}; }}
    QPushButton#Accent:pressed {{ background: {acc_press}; border-color: {acc_press}; }}
    QPushButton#Accent:disabled {{ background: {acc_dim}; border-color: {acc_dim}; color: {c['text_faint']}; }}

    QPushButton#Danger {{
        background: transparent;
        color: {c['danger']};
        border: 1px solid {c['danger']};
    }}
    QPushButton#Danger:hover {{ background: {c['danger']}; color: #ffffff; }}

    QPushButton#IconButton {{
        background: transparent;
        border: none;
        border-radius: 8px;
        padding: 6px;
        font-size: 16px;
    }}
    QPushButton#IconButton:hover {{ background: {c['surface2']}; }}

    QPushButton#Tab {{
        background: transparent;
        color: {c['text_dim']};
        border: none;
        border-bottom: 3px solid transparent;
        border-radius: 0px;
        padding: 12px 22px;
        font-size: 13px;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    QPushButton#Tab:hover {{ color: {c['text']}; background: {c['surface2']}; }}
    QPushButton#Tab:checked {{
        color: {acc};
        border-bottom: 3px solid {acc};
        background: {c['surface2']};
    }}

    /* ---------- Inputs ---------- */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background: {c['surface2']};
        color: {c['text']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 7px 10px;
        selection-background-color: {acc};
        min-height: 22px;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 1px solid {acc};
    }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox::down-arrow {{
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid {c['text_dim']};
        margin-right: 8px;
    }}
    QComboBox QAbstractItemView {{
        background: {c['surface']};
        border: 1px solid {c['border']};
        selection-background-color: {acc};
        selection-color: #ffffff;
        outline: none;
        padding: 4px;
    }}

    QCheckBox, QRadioButton {{ spacing: 8px; color: {c['text']}; }}
    QCheckBox::indicator, QRadioButton::indicator {{
        width: 16px; height: 16px;
        border: 1px solid {c['border']};
        background: {c['surface2']};
        border-radius: 4px;
    }}
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
        background: {acc};
        border-color: {acc};
    }}
    QRadioButton::indicator {{ border-radius: 8px; }}

    /* ---------- Lists ---------- */
    QListWidget {{
        background: {c['surface']};
        border: 1px solid {c['border']};
        border-radius: 10px;
        padding: 4px;
        outline: none;
    }}
    QListWidget::item {{
        background: {c['surface2']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 8px;
        margin: 3px;
    }}
    QListWidget::item:selected {{
        border: 1px solid {acc};
        background: {c['surface3']};
    }}

    /* ---------- Progress ---------- */
    QProgressBar {{
        background: {c['surface2']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        text-align: center;
        color: {c['text']};
        font-size: 11px;
        font-weight: 700;
        min-height: 18px;
    }}
    QProgressBar::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {acc}, stop:1 {acc_hover});
        border-radius: 8px;
    }}

    /* ---------- Scrollbars ---------- */
    QScrollBar:vertical, QScrollBar:horizontal {{
        background: transparent;
        width: 10px; height: 10px;
        margin: 0;
    }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {c['surface3']};
        border-radius: 5px;
        min-height: 20px;
        min-width: 20px;
    }}
    QScrollBar::handle:hover {{ background: {acc_dim}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ background: none; height: 0; width: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

    /* ---------- Misc ---------- */
    QSplitter::handle {{ background: transparent; }}
    QToolTip {{
        background: {c['surface3']};
        color: {c['text']};
        border: 1px solid {c['border']};
        padding: 4px;
    }}
    QTabWidget::pane {{ border: none; }}
    QTabBar::tab {{
        background: {c['surface2']};
        color: {c['text_dim']};
        padding: 8px 16px;
        border: 1px solid {c['border']};
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
    }}
    QTabBar::tab:selected {{ background: {c['surface']}; color: {c['text']}; }}
    """


def _mix(a: str, b: str, ratio: float) -> str:
    """Mix two hex colors: ratio=0 -> a, ratio=1 -> b."""
    a = a.lstrip("#")
    b = b.lstrip("#")
    if len(a) == 3: a = "".join(ch * 2 for ch in a)
    if len(b) == 3: b = "".join(ch * 2 for ch in b)
    ar, ag, ab = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
    br, bg, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    r = round(ar + (br - ar) * ratio)
    g = round(ag + (bg - ag) * ratio)
    bl = round(ab + (bb - ab) * ratio)
    return f"#{r:02x}{g:02x}{bl:02x}"