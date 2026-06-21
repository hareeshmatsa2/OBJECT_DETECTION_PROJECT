# Professional Dark Mode Stylesheet and Theme Definitions
# Implements modern tech styling (Indigo, Teal, Emerald, Dark Slate) and Inter-like font styling.

COLOR_PALETTE = {
    'bg_main': '#0c0c0e',         # Ultra dark main app background
    'bg_card': '#16161f',         # Card background
    'bg_hover': '#22222e',        # Hover states
    'border': '#272735',          # Subtle boundaries
    'accent_indigo': '#6366f1',   # Primary button / active states
    'accent_teal': '#06b6d4',     # Secondary / highlight indicators
    'success_emerald': '#10b981', # Green status / verified objects
    'warning_orange': '#f97316',  # Alert/Manual mode indicators
    'danger_red': '#ef4444',      # Stop / cancel actions
    'text_primary': '#f8fafc',    # Sharp off-white body text
    'text_secondary': '#94a3b8',  # Faded slate secondary info
}

STYLE_SHEET = """
QMainWindow {
    background-color: %(bg_main)s;
}

QWidget {
    font-family: 'Segoe UI', 'SF Pro Display', 'Outfit', sans-serif;
    color: %(text_primary)s;
}

/* Sidebar Panel */
QFrame#sidebar {
    background-color: %(bg_card)s;
    border-right: 1px solid %(border)s;
    border-radius: 0px;
}

/* Rounded Cards */
QFrame#card {
    background-color: %(bg_card)s;
    border: 1px solid %(border)s;
    border-radius: 12px;
}

QFrame#card:hover {
    border-color: %(accent_indigo)s;
}

QFrame#divider {
    background-color: %(border)s;
    max-height: 1px;
    margin: 8px 0px;
}

/* Text Headings */
QLabel#title {
    font-size: 20px;
    font-weight: bold;
    color: %(text_primary)s;
    letter-spacing: 0.5px;
}

QLabel#subtitle {
    font-size: 12px;
    color: %(text_secondary)s;
}

QLabel#step_header {
    font-size: 12px;
    font-weight: bold;
    color: %(accent_indigo)s;
    text-transform: uppercase;
    letter-spacing: 1px;
}

QLabel#kpi_value {
    font-size: 20px;
    font-weight: bold;
    color: %(accent_teal)s;
}

QLabel#kpi_label {
    font-size: 11px;
    font-weight: 600;
    color: %(text_secondary)s;
    text-transform: uppercase;
}

/* Buttons Styling */
QPushButton {
    background-color: %(bg_hover)s;
    border: 1px solid %(border)s;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: bold;
    font-size: 12px;
    color: %(text_primary)s;
}

QPushButton:hover {
    background-color: #1e1e2c;
    border-color: %(accent_teal)s;
    color: #ffffff;
}

QPushButton:pressed {
    background-color: %(bg_main)s;
}

QPushButton:disabled {
    background-color: #101016;
    border-color: #1a1a24;
    color: #475569;
}

QPushButton#btn_primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 %(accent_indigo)s, stop:1 #4f46e5);
    border: 1px solid %(accent_indigo)s;
    color: #ffffff;
}

QPushButton#btn_primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4f46e5, stop:1 #6366f1);
    border-color: #6366f1;
}

QPushButton#btn_primary:pressed {
    background-color: #4338ca;
}

QPushButton#btn_success {
    background-color: %(success_emerald)s;
    border: 1px solid %(success_emerald)s;
    color: #ffffff;
}

QPushButton#btn_success:hover {
    background-color: #059669;
    border-color: #059669;
}

QPushButton#btn_success:pressed {
    background-color: #047857;
}

QPushButton#btn_danger {
    background-color: %(danger_red)s;
    border: 1px solid %(danger_red)s;
    color: #ffffff;
}

QPushButton#btn_danger:hover {
    background-color: #dc2626;
    border-color: #dc2626;
}

QPushButton#btn_danger:pressed {
    background-color: #b91c1c;
}

/* Custom Status Badge */
QLabel#status_badge {
    background-color: #111827;
    border: 1px solid %(border)s;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: bold;
    font-size: 11px;
}

/* Sliders */
QSlider::groove:horizontal {
    border: 1px solid %(border)s;
    height: 6px;
    background: %(bg_main)s;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: %(accent_indigo)s;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #ffffff;
    border: 2px solid %(accent_indigo)s;
    width: 16px;
    height: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: %(accent_teal)s;
    border-color: %(accent_teal)s;
}

/* Dropdowns / ComboBox */
QComboBox {
    background-color: %(bg_main)s;
    border: 1px solid %(border)s;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 12px;
    color: %(text_primary)s;
}

QComboBox:hover {
    border-color: %(accent_indigo)s;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 25px;
    border-left-width: 0px;
}

QComboBox QAbstractItemView {
    background-color: %(bg_card)s;
    border: 1px solid %(border)s;
    selection-background-color: %(accent_indigo)s;
    selection-color: #ffffff;
    border-radius: 6px;
}

/* Tab Widget Styling */
QTabWidget::pane {
    border: 1px solid %(border)s;
    background-color: %(bg_card)s;
    border-radius: 12px;
    top: -1px;
}

QTabBar::tab {
    background-color: %(bg_main)s;
    color: %(text_secondary)s;
    border: 1px solid %(border)s;
    border-bottom-color: transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 20px;
    margin-right: 4px;
    font-weight: bold;
    font-size: 12px;
}

QTabBar::tab:selected {
    background-color: %(bg_card)s;
    color: %(accent_teal)s;
    border-bottom-color: %(bg_card)s;
    border-top: 3px solid %(accent_indigo)s;
}

QTabBar::tab:hover {
    background-color: %(bg_hover)s;
    color: %(text_primary)s;
}

/* Slim, modern scrollbars */
QScrollBar:vertical {
    border: none;
    background: %(bg_main)s;
    width: 8px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: %(border)s;
    min-height: 20px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: %(accent_indigo)s;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QScrollBar:horizontal {
    border: none;
    background: %(bg_main)s;
    height: 8px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background: %(border)s;
    min-width: 20px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background: %(accent_indigo)s;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
}
""" % COLOR_PALETTE
