# Cyberpunk/Sci-Fi Theme Definitions - Titanium & Carbon Orange Tech
# Implements high-tech masculine styling (Tactical Cyber Orange, Deep Ice Blue, Titanium Gray, Carbon Black)

COLOR_PALETTE = {
    'bg_main': '#080c14',         # Gunmetal dark space background
    'bg_card': '#121824',         # Steel blue/titanium card background
    'bg_hover': '#1c2536',        # Dark carbon hover state
    'border': '#26334a',          # Steel blue borders
    'accent_indigo': '#ff6600',   # Tactical Cyber Orange / Amber (Vibrant primary)
    'accent_teal': '#00a8ff',     # Deep Ice Blue / Steel Cyan (Secondary)
    'success_emerald': '#00e676', # Tactical Green
    'warning_orange': '#ffd700',  # Solar Gold
    'danger_red': '#ff3366',      # Crimson Red
    'text_primary': '#e2e8f0',    # Metallic Silver / Off-white
    'text_secondary': '#8a9ab8',  # Slate Secondary text
}

STYLE_SHEET = """
QMainWindow {
    background-color: %(bg_main)s;
}

QWidget {
    font-family: 'Century Gothic', 'SF Pro Display', 'Outfit', 'Trebuchet MS', sans-serif;
    color: %(text_primary)s;
}

/* Sidebar Panel */
QFrame#sidebar {
    background-color: %(bg_card)s;
    border-right: 2px solid %(border)s;
    border-radius: 0px;
}

/* Rounded Cards */
QFrame#card {
    background-color: %(bg_card)s;
    border: 1px solid %(border)s;
    border-radius: 12px;
}

QFrame#card:hover {
    border-color: %(accent_teal)s;
    background-color: %(bg_hover)s;
}

QFrame#divider {
    background-color: %(border)s;
    max-height: 1px;
    margin: 8px 0px;
}

/* Text Headings */
QLabel#title {
    font-size: 22px;
    font-weight: bold;
    color: %(accent_indigo)s;
    letter-spacing: 1.5px;
    font-family: 'Century Gothic', 'Trebuchet MS', sans-serif;
}

QLabel#subtitle {
    font-size: 11px;
    color: %(text_secondary)s;
    font-weight: 500;
}

QLabel#step_header {
    font-size: 12px;
    font-weight: bold;
    color: %(accent_teal)s;
    text-transform: uppercase;
    letter-spacing: 1.5px;
}

QLabel#kpi_value {
    font-size: 20px;
    font-weight: bold;
    color: %(accent_teal)s;
    font-family: 'Consolas', monospace;
}

QLabel#kpi_label {
    font-size: 10px;
    font-weight: 600;
    color: %(text_secondary)s;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Buttons Styling */
QPushButton {
    background-color: %(bg_hover)s;
    border: 1px solid %(border)s;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: bold;
    font-size: 11px;
    color: %(text_primary)s;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QPushButton:hover {
    background-color: #222d42;
    border-color: %(accent_teal)s;
    color: #ffffff;
}

QPushButton:pressed {
    background-color: %(bg_main)s;
}

QPushButton:disabled {
    background-color: #0b101c;
    border-color: #172133;
    color: #495873;
}

QPushButton#btn_primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 %(accent_indigo)s, stop:1 #ff8800);
    border: 1px solid %(accent_indigo)s;
    color: #ffffff;
}

QPushButton#btn_primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ff8800, stop:1 %(accent_indigo)s);
    border-color: %(accent_teal)s;
}

QPushButton#btn_primary:pressed {
    background-color: #d35400;
}

QPushButton#btn_success {
    background-color: %(success_emerald)s;
    border: 1px solid %(success_emerald)s;
    color: #000000;
}

QPushButton#btn_success:hover {
    background-color: #00c853;
    border-color: #00ff88;
}

QPushButton#btn_danger {
    background-color: %(danger_red)s;
    border: 1px solid %(danger_red)s;
    color: #ffffff;
}

QPushButton#btn_danger:hover {
    background-color: #e11d48;
}

/* Custom Status Badge */
QLabel#status_badge {
    background-color: #05080e;
    border: 1px solid %(border)s;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: bold;
    font-size: 11px;
    color: %(accent_teal)s;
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
    font-size: 11px;
    text-transform: uppercase;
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
