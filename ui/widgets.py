import sys
import cv2
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QHBoxLayout, QFrame, QPlainTextEdit, QSizePolicy
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QImage, QPixmap, QColor
import matplotlib
matplotlib.use('QtAgg')
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np
import datetime

class KpiCard(QFrame):
    """
    Sleek, premium key performance indicator (KPI) card.
    Displays values (e.g., FPS, Latency, Object Counts) with color-coded accent bars.
    """
    def __init__(self, title, val_text, accent_color="#00bcd4", parent=None):
        super(KpiCard, self).__init__(parent)
        self.setObjectName("card")
        self.setFrameShape(QFrame.StyledPanel)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        
        # Color bar indicator on the left
        self.accent_bar = QFrame()
        self.accent_bar.setFixedWidth(4)
        self.accent_bar.setStyleSheet(f"background-color: {accent_color}; border-radius: 2px;")
        
        # Text layout
        self.layout_text = QVBoxLayout()
        self.layout_text.setContentsMargins(15, 12, 15, 12)
        self.layout_text.setSpacing(4)
        
        self.lbl_val = QLabel(val_text)
        self.lbl_val.setObjectName("kpi_value")
        self.lbl_val.setStyleSheet(f"color: {accent_color}; font-size: 18px; font-weight: bold;")
        
        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("kpi_label")
        self.lbl_title.setStyleSheet("font-size: 11px; color: #94a3b8; text-transform: uppercase; font-weight: bold;")
        
        self.layout_text.addWidget(self.lbl_val)
        self.layout_text.addWidget(self.lbl_title)
        
        # Main layout
        self.layout_main = QHBoxLayout(self)
        self.layout_main.setContentsMargins(0, 0, 0, 0)
        self.layout_main.setSpacing(0)
        
        self.layout_main.addWidget(self.accent_bar)
        self.layout_main.addLayout(self.layout_text)

    def update_value(self, val_text):
        self.lbl_val.setText(val_text)


class LiveFeedLabel(QLabel):
    """
    Optimized OpenCV-to-QImage display label that scales and maintains aspect ratio.
    """
    def __init__(self, placeholder_text="Feed Inactive", parent=None):
        super(LiveFeedLabel, self).__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(QSize(320, 240))
        self.setStyleSheet("background-color: #08080a; border: 1px solid #1a1a24; border-radius: 10px; color: #64748b; font-size: 12px;")
        self.setText(placeholder_text)
        self.setScaledContents(False)
        self.raw_frame = None

    def set_cv_image(self, cv_img):
        """Converts BGR image from OpenCV to QPixmap and displays it."""
        self.raw_frame = cv_img.copy()
        h, w, c = cv_img.shape
        bytes_per_line = c * w
        
        # Convert BGR to RGB
        rgb_img = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB) if c == 3 else cv_img.copy()
        
        q_img = QImage(rgb_img.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_img)
        
        # Scale pixmap maintaining aspect ratio to fit the current label size
        scaled_pixmap = pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.setPixmap(scaled_pixmap)

    def resizeEvent(self, event):
        """Redraws image on window resize to fit the new size constraints."""
        super(LiveFeedLabel, self).resizeEvent(event)
        if self.raw_frame is not None:
            self.set_cv_image(self.raw_frame)


class BeforeAfterViewer(QWidget):
    """
    Double-pane display showing Before (Raw Adverse Weather)
    and After (Weather-Adaptive Enhancement + Detection Bounding Boxes) side by side.
    """
    def __init__(self, parent=None):
        super(BeforeAfterViewer, self).__init__(parent)
        
        # Left Panel (Raw Feed)
        self.layout_left = QVBoxLayout()
        self.layout_left.setSpacing(8)
        self.lbl_title_raw = QLabel("📷 Original Camera View (Bad Weather)")
        self.lbl_title_raw.setStyleSheet("font-size: 12px; font-weight: bold; color: #94a3b8; text-transform: uppercase;")
        self.lbl_feed_raw = LiveFeedLabel("Camera screen inactive")
        self.layout_left.addWidget(self.lbl_title_raw)
        self.layout_left.addWidget(self.lbl_feed_raw)
        
        # Right Panel (Enhanced + Detected Bbox Feed)
        self.layout_right = QVBoxLayout()
        self.layout_right.setSpacing(8)
        self.lbl_title_enh = QLabel("✨ Smart AI View (Restored Visibility & Detected Objects)")
        self.lbl_title_enh.setStyleSheet("font-size: 12px; font-weight: bold; color: #06b6d4; text-transform: uppercase;")
        self.lbl_feed_enh = LiveFeedLabel("AI process inactive")
        self.layout_right.addWidget(self.lbl_title_enh)
        self.layout_right.addWidget(self.lbl_feed_enh)
        
        # Main Layout
        self.layout_main = QHBoxLayout(self)
        self.layout_main.setContentsMargins(10, 10, 10, 10)
        self.layout_main.setSpacing(15)
        self.layout_main.addLayout(self.layout_left, 1)
        self.layout_main.addLayout(self.layout_right, 1)

    def update_feeds(self, raw_frame, annotated_frame):
        """Updates both feed panes simultaneously."""
        self.lbl_feed_raw.set_cv_image(raw_frame)
        self.lbl_feed_enh.set_cv_image(annotated_frame)

    def clear_feeds(self):
        """Clears screens when input media terminates."""
        self.lbl_feed_raw.clear()
        self.lbl_feed_raw.setText("Camera screen inactive")
        self.lbl_feed_enh.clear()
        self.lbl_feed_enh.setText("AI process inactive")
        
        
class LogConsole(QPlainTextEdit):
    """
    Simplified activity logger that shows friendly status updates.
    """
    def __init__(self, parent=None):
        super(LogConsole, self).__init__(parent)
        self.setReadOnly(True)
        self.setStyleSheet("""
            background-color: #08080a;
            border: 1px solid #272735;
            border-radius: 8px;
            font-family: 'Segoe UI', sans-serif;
            font-size: 12px;
            color: #cbd5e1;
            padding: 10px;
        """)
        self.appendHtml("<font color='#6366f1'><b>✔ AI Detection System Ready</b>. Choose a camera, video, or picture to start!</font>")

    def log(self, text, level="info"):
        """Logs a timestamped event message to console."""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        color = "#cbd5e1"  # White/Gray
        prefix = "•"
        
        # Clean technical logs to make them user-friendly
        if "Inference pipeline thread started" in text:
            text = "AI Processing Started."
            prefix = "⚡"
            color = "#06b6d4"
        elif "Inference pipeline thread terminated" in text:
            text = "AI Processing Paused/Stopped."
            prefix = "⏹"
            color = "#ef4444"
        elif "Initializing local camera" in text:
            text = "Starting Web Camera Feed..."
            prefix = "📹"
            color = "#6366f1"
        elif "Video file selected" in text:
            file_name = text.split("\\")[-1].split("/")[-1]
            text = f"Loaded Video File: {file_name}"
            prefix = "🎬"
            color = "#6366f1"
        elif "Single image uploaded" in text:
            file_name = text.split("\\")[-1].split("/")[-1]
            text = f"Loaded Image File: {file_name}"
            prefix = "🖼"
            color = "#6366f1"
        elif "Inference Error" in text:
            text = "Error running AI. Make sure files are loaded correctly."
            prefix = "❌"
            color = "#ef4444"
        
        # Level customizations
        if level == "success":
            color = "#10b981"  # Emerald
            prefix = "✔"
        elif level == "warning":
            color = "#f97316"  # Orange
            prefix = "⚠"
        elif level == "error":
            color = "#ef4444"  # Red
            prefix = "❌"
        elif level == "info_indigo":
            color = "#a78bfa"  # Light purple
            prefix = "ℹ"
            
        html = f"<font color='#64748b'>[{timestamp}]</font> <font color='{color}'><b>{prefix}</b> {text}</font>"
        self.appendHtml(html)
        
        # Scroll to bottom
        scrollbar = self.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())


class AnalyticsChart(QWidget):
    """
    Matplotlib canvas integrated directly into QWidget.
    Displays:
      1. Barchart of active class frequencies (left side).
      2. Linechart of inference execution speeds over time (right side).
    """
    def __init__(self, parent=None):
        super(AnalyticsChart, self).__init__(parent)
        
        # Setup Figure
        self.figure = Figure(figsize=(7, 2.5), dpi=100, facecolor='#121824')
        self.canvas = FigureCanvas(self.figure)
        
        # Subplots configuration
        self.ax_bar = self.figure.add_subplot(121)
        self.ax_line = self.figure.add_subplot(122)
        
        self._format_axes(self.ax_bar, "Number of Objects Detected", "Count")
        self._format_axes(self.ax_line, "Objects Detected over Time", "Object Count")
        
        # Track history count
        self.count_history = []
        self.max_history_len = 30
        
        # Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def _format_axes(self, ax, title, ylabel):
        """Applies dark theme styles to Matplotlib axes."""
        ax.set_facecolor('#080c14')
        ax.set_title(title, fontsize=10, color='#ffffff', weight='bold', pad=10)
        ax.set_ylabel(ylabel, fontsize=9, color='#8a9ab8')
        ax.tick_params(colors='#8a9ab8', labelsize=8)
        
        # Border box spines adjustment
        for spine in ax.spines.values():
            spine.set_color('#26334a')
            
        ax.grid(True, color='#26334a', linestyle='--', linewidth=0.5)

    def update_charts(self, class_counts, total_count):
        """Redraws charts dynamically at set frame intervals."""
        # 1. Update line chart history
        self.count_history.append(total_count)
        if len(self.count_history) > self.max_history_len:
            self.count_history.pop(0)
            
        # 2. Clear subplots
        self.ax_bar.clear()
        self.ax_line.clear()
        
        self._format_axes(self.ax_bar, "Number of Objects Detected", "Count")
        self._format_axes(self.ax_line, "Objects Detected over Time", "Object Count")
        
        # 3. Plot Bar Chart (Class frequencies)
        if class_counts:
            class_rename = {
                'person': 'Human',
                'car': 'Car',
                'truck': 'Truck',
                'bus': 'Bus',
                'motorcycle': 'Motorcycle',
                'bicycle': 'Bicycle',
                'traffic light': 'Traffic Light'
            }
            classes = [class_rename.get(c.lower(), c.capitalize()) for c in class_counts.keys()]
            counts = list(class_counts.values())
            # Premium color palette assignment
            bar_colors = ['#ff6600', '#00a8ff', '#00e676', '#ffd700', '#8a9ab8']
            self.ax_bar.bar(classes, counts, color=bar_colors[:len(classes)], width=0.5, edgecolor='#26334a')
            self.ax_bar.set_xticks(range(len(classes)))
            self.ax_bar.set_xticklabels(classes, rotation=15, ha='right')
        else:
            self.ax_bar.text(0.5, 0.5, "No Active Detections", color='#475569',
                             horizontalalignment='center', verticalalignment='center', transform=self.ax_bar.transAxes)
                             
        # 4. Plot Line Chart (Object count history)
        if self.count_history:
            self.ax_line.plot(self.count_history, color='#00a8ff', linewidth=2.0, marker='o', markersize=3, markerfacecolor='#ffffff')
            self.ax_line.set_ylim(0, max(5, max(self.count_history) + 2))
        else:
            self.ax_line.text(0.5, 0.5, "Awaiting Processing Streams", color='#475569',
                             horizontalalignment='center', verticalalignment='center', transform=self.ax_line.transAxes)
                             
        # Refresh drawing
        self.figure.tight_layout()
        self.canvas.draw()
