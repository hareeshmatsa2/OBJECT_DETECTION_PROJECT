import os
import cv2
import time
import datetime
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QFrame, QPushButton, QSlider, QComboBox, QLabel, 
                             QFileDialog, QTabWidget, QSizePolicy, QMessageBox, QMenu,
                             QGraphicsOpacityEffect)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QPropertyAnimation
from PySide6.QtGui import QAction

from detector import ObjectDetector
from ui.theme import STYLE_SHEET
from ui.widgets import KpiCard, BeforeAfterViewer, LogConsole, AnalyticsChart
from ui.exporter import ReportExporter

class InferenceWorker(QThread):
    """
    Background worker thread running the object detection and image enhancement.
    Prevents PySide6 UI thread locking during CPU-heavy inference.
    """
    frame_processed = Signal(object, object, str, dict, list, dict) # raw, annotated, weather, counts, det, metrics
    status_changed = Signal(str, str) # message, level
    finished = Signal()

    def __init__(self, detector, source_type="webcam", filepath=None):
        super(InferenceWorker, self).__init__()
        self.detector = detector
        self.source_type = source_type
        self.filepath = filepath
        self.running = False
        
        # Configurations passed dynamically from sliders/toggles
        self.conf_threshold = 0.20
        self.iou_threshold = 0.45
        self.enabled_classes = None
        self.adaptive_mode = True
        self.manual_weather = None

    def run(self):
        self.running = True
        
        if self.source_type == "webcam":
            self.status_changed.emit("Initializing local camera...", "info_indigo")
            cap = cv2.VideoCapture(0)
        elif self.source_type == "video" and self.filepath:
            self.status_changed.emit(f"Video file selected: {self.filepath}", "info_indigo")
            cap = cv2.VideoCapture(self.filepath)
        else:
            cap = None

        if cap is not None and not cap.isOpened():
            self.status_changed.emit("Failed to load camera/video source.", "error")
            self.running = False

        self.status_changed.emit("Inference pipeline thread started.", "success")
        
        while self.running:
            if cap is not None:
                ret, frame = cap.read()
                if not ret:
                    if self.source_type == "video":
                        # Loop video files automatically
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue
                    else:
                        break
            else:
                break
                
            # Execute Pipeline: Classify -> Restore -> CWAD-YOLO Bbox
            try:
                annotated, enhanced, weather, weather_confs, counts, detections, metrics = self.detector.detect(
                    frame,
                    conf_thres=self.conf_threshold,
                    iou_thres=self.iou_threshold,
                    enabled_classes=self.enabled_classes,
                    adaptive_mode=self.adaptive_mode,
                    manual_weather=self.manual_weather,
                    is_webcam=(self.source_type == "webcam")
                )
                self.frame_processed.emit(frame, annotated, weather, counts, detections, metrics)
            except Exception as e:
                self.status_changed.emit(f"Inference Error: {e}", "error")
                break
                
            # Enforce small sleep to regulate FPS rate
            time.sleep(0.01)

        if cap is not None:
            cap.release()
            
        self.status_changed.emit("Inference pipeline thread terminated.", "warning")
        self.finished.emit()

    def stop(self):
        self.running = False
        self.wait()


class DashboardWindow(QMainWindow):
    """
    Main Window containing all components of the Weather-Adaptive Enhanced CWAD-YOLO Dashboard.
    Redesigned to be extremely simple and friendly for non-technical users.
    """
    def __init__(self):
        super(DashboardWindow, self).__init__()
        self.setWindowTitle("Smart Weather-Adaptive AI Detector")
        self.resize(1280, 800)
        self.setStyleSheet(STYLE_SHEET)
        
        # Load object detector orchestrator
        self.detector = ObjectDetector()
        
        # Store detection logs for report exporting
        self.log_history = []
        self.worker = None
        
        # State tracking for event-driven logging
        self.last_weather = None
        self.last_alert_level = None
        self.last_human_detected = False
        self.last_detected_classes = set()
        
        # Session statistics for performance evaluation reports
        self.session_frames = 0
        self.session_latencies = []
        
        # UI components Setup
        self._init_ui()
        self.start_fade_in_animations()
        
        # Log evaluation metrics on startup to both console and UI
        self.console.log("AI Object Detector loaded. Benchmark metrics retrieved.", "success")
        report_lines = self.detector.print_model_metrics(self.detector.model_name)
        for line in report_lines:
            self.console.appendHtml(f"<font color='#10b981'><b>{line}</b></font>")

    def start_fade_in_animations(self):
        """Applies smooth fade-in animations to visual workspace on startup."""
        # 1. Fade-in for main visuals
        self.tab_opacity = QGraphicsOpacityEffect(self)
        self.tab_widget.setGraphicsEffect(self.tab_opacity)
        self.anim_tab = QPropertyAnimation(self.tab_opacity, b"opacity")
        self.anim_tab.setDuration(1000)
        self.anim_tab.setStartValue(0.0)
        self.anim_tab.setEndValue(1.0)
        self.anim_tab.start()
        
        # 2. Fade-in for console logs
        self.console_opacity = QGraphicsOpacityEffect(self)
        self.console.setGraphicsEffect(self.console_opacity)
        self.anim_console = QPropertyAnimation(self.console_opacity, b"opacity")
        self.anim_console.setDuration(1400)
        self.anim_console.setStartValue(0.0)
        self.anim_console.setEndValue(1.0)
        self.anim_console.start()

    def _init_ui(self):
        # 1. Main widget & layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        layout_outer = QHBoxLayout(main_widget)
        layout_outer.setContentsMargins(15, 15, 15, 15)
        layout_outer.setSpacing(15)
        
        # 2. Setup Left Control Sidebar
        sidebar = self._setup_sidebar()
        layout_outer.addWidget(sidebar, 1) # proportion 1 (narrower control panel)
        
        # 3. Setup Right Main Layout
        layout_right = QVBoxLayout()
        layout_right.setSpacing(15)
        
        # KPIs panel at top
        kpi_panel = self._setup_kpis()
        layout_right.addLayout(kpi_panel)
        
        # Central viewer panels (Dual tab: Live feed / Analytics)
        self.tab_widget = QTabWidget()
        
        self.feed_viewer = BeforeAfterViewer()
        self.tab_widget.addTab(self.feed_viewer, "🎥 Before & After Views (Visual Output)")
        
        self.chart_widget = AnalyticsChart()
        self.tab_widget.addTab(self.chart_widget, "📊 Analytics & Speed Charts")
        
        layout_right.addWidget(self.tab_widget, 3) # proportion 3 (takes up most vertical space)
        
        # Log console and Export panel
        bottom_panel = self._setup_bottom_panel()
        layout_right.addLayout(bottom_panel, 1) # proportion 1
        
        layout_outer.addLayout(layout_right, 3) # proportion 3 (wider results panel)
 
    def _setup_sidebar(self):
        frame = QFrame()
        frame.setObjectName("sidebar")
        
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 20, 15, 20)
        layout.setSpacing(15)
        
        # Title branding
        lbl_title = QLabel("🚗 Smart Vision AI")
        lbl_title.setObjectName("title")
        lbl_sub = QLabel("Weather-Adaptive Object Detector")
        lbl_sub.setObjectName("subtitle")
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_sub)
        
        # Divider line
        div1 = QFrame()
        div1.setObjectName("divider")
        layout.addWidget(div1)
        
        # Section: Media Controls
        lbl_step1 = QLabel("Step 1: Choose Input Source")
        lbl_step1.setObjectName("step_header")
        layout.addWidget(lbl_step1)
        
        self.btn_webcam = QPushButton("📹 Start Web Camera")
        self.btn_webcam.setObjectName("btn_primary")
        self.btn_webcam.clicked.connect(self.start_webcam)
        layout.addWidget(self.btn_webcam)
        
        self.btn_video = QPushButton("🎬 Choose a Video File")
        self.btn_video.clicked.connect(self.upload_video)
        layout.addWidget(self.btn_video)
        
        self.btn_image = QPushButton("🖼️ Choose an Image File")
        self.btn_image.clicked.connect(self.upload_image)
        layout.addWidget(self.btn_image)
        
        self.btn_stop = QPushButton("🛑 Stop AI Process")
        self.btn_stop.setObjectName("btn_danger")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_feed)
        layout.addWidget(self.btn_stop)
        
        # Divider line
        div2 = QFrame()
        div2.setObjectName("divider")
        layout.addWidget(div2)
        
        # Section: Config Parameters
        lbl_step2 = QLabel("Step 2: Settings (Optional)")
        lbl_step2.setObjectName("step_header")
        layout.addWidget(lbl_step2)
        
        # Weather Mode Dropdown
        lbl_weather_label = QLabel("Adverse Weather Mode:")
        lbl_weather_label.setStyleSheet("font-size: 11px; color: #94a3b8; font-weight: bold;")
        layout.addWidget(lbl_weather_label)
        
        self.combo_weather = QComboBox()
        self.combo_weather.addItems([
            "🔍 Auto-Detect (Smart Mode)",
            "☀️ Clear Weather (No Fix)",
            "🌫️ Foggy Weather (Dehaze)",
            "🌧️ Rainy Weather (Derain)",
            "🌙 Night / Low Light (Brighten)",
            "❄️ Snowy Weather (Glare Fix)"
        ])
        self.combo_weather.currentIndexChanged.connect(self.update_weather_mode)
        layout.addWidget(self.combo_weather)
        
        # Divider line
        div3 = QFrame()
        div3.setObjectName("divider")
        layout.addWidget(div3)
        
        # Section: AI Model Parameters
        lbl_step3 = QLabel("Step 3: Model Parameters")
        lbl_step3.setObjectName("step_header")
        layout.addWidget(lbl_step3)
        
        # Confidence Slider
        self.lbl_conf_val = QLabel("Confidence: 20%")
        self.lbl_conf_val.setStyleSheet("font-size: 11px; color: #8a9ab8; font-weight: bold;")
        layout.addWidget(self.lbl_conf_val)
        
        self.slider_conf = QSlider(Qt.Horizontal)
        self.slider_conf.setRange(5, 95)
        self.slider_conf.setValue(20)
        self.slider_conf.valueChanged.connect(self.update_thresholds)
        layout.addWidget(self.slider_conf)
        
        # IoU Slider
        self.lbl_iou_val = QLabel("IoU Overlap: 45%")
        self.lbl_iou_val.setStyleSheet("font-size: 11px; color: #8a9ab8; font-weight: bold;")
        layout.addWidget(self.lbl_iou_val)
        
        self.slider_iou = QSlider(Qt.Horizontal)
        self.slider_iou.setRange(5, 95)
        self.slider_iou.setValue(45)
        self.slider_iou.valueChanged.connect(self.update_thresholds)
        layout.addWidget(self.slider_iou)
        
        # Space fill
        layout.addStretch()
        
        # Status Badge
        self.lbl_status = QLabel("System Status: Ready ⚪")
        self.lbl_status.setObjectName("status_badge")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setStyleSheet("color: #94a3b8; font-weight: bold; background-color: #16161f;")
        layout.addWidget(self.lbl_status)
        
        return frame

    def _setup_kpis(self):
        layout = QHBoxLayout()
        layout.setSpacing(12)
        
        self.kpi_weather = KpiCard("Detected Weather", "Waiting... ⏳", "#ff6600") # Tactical Cyber Orange accent
        self.kpi_count = KpiCard("Objects Found", "None yet 🚗", "#00e676") # Tactical Green accent
        self.kpi_visibility = KpiCard("Visibility Status", "Waiting... ⏳", "#00a8ff") # Deep Ice Blue accent
        self.kpi_alert = KpiCard("Safety Alert Level", "All Clear ✅", "#ffd700") # Solar Gold accent
        
        layout.addWidget(self.kpi_weather)
        layout.addWidget(self.kpi_count)
        layout.addWidget(self.kpi_visibility)
        layout.addWidget(self.kpi_alert)
        
        return layout

    def _setup_bottom_panel(self):
        layout = QHBoxLayout()
        layout.setSpacing(12)
        
        # Left side: Log Console (QPlainTextEdit)
        self.console = LogConsole()
        layout.addWidget(self.console, 2) # proportion 2
        
        # Right side: Export Report and logs actions
        panel_actions = QFrame()
        panel_actions.setObjectName("card")
        layout_actions = QVBoxLayout(panel_actions)
        layout_actions.setContentsMargins(15, 15, 15, 15)
        layout_actions.setSpacing(10)
        
        lbl_reports = QLabel("EXPORT PERFORMANCE REPORTS")
        lbl_reports.setObjectName("kpi_label")
        layout_actions.addWidget(lbl_reports)
        
        # Export Actions Button
        self.btn_export = QPushButton("📥 Save Performance Report...")
        self.btn_export.setObjectName("btn_primary")
        self.btn_export.clicked.connect(self.show_export_menu)
        layout_actions.addWidget(self.btn_export)
        
        self.btn_clear_logs = QPushButton("🗑️ Clear Logs History")
        self.btn_clear_logs.clicked.connect(self.clear_history)
        layout_actions.addWidget(self.btn_clear_logs)
        
        layout.addWidget(panel_actions, 1) # proportion 1
        return layout

    # SLOTS AND CORE TRIGGERS
    
    @Slot()
    def update_thresholds(self):
        # Read parameters dynamically from the GUI sliders
        conf = self.slider_conf.value() / 100.0
        iou = self.slider_iou.value() / 100.0
        
        # Update slider label displays
        self.lbl_conf_val.setText(f"Confidence: {int(conf * 100)}%")
        self.lbl_iou_val.setText(f"IoU Overlap: {int(iou * 100)}%")
        
        # If worker is active, push configurations live
        if self.worker and self.worker.isRunning():
            self.worker.conf_threshold = conf
            self.worker.iou_threshold = iou

    @Slot()
    def update_weather_mode(self):
        mode = self.combo_weather.currentText()
        self.console.log(f"Weather Strategy Switched: {mode}", "info")
        
        # Determine adaptive mode and manual weather
        adaptive = "Auto-Detect" in mode
        
        manual_weather = None
        if not adaptive:
            mapping = {
                "Clear Weather": "Clear",
                "Foggy Weather": "Fog",
                "Rainy Weather": "Rain",
                "Night / Low Light": "Night",
                "Snowy Weather": "Snow"
            }
            # Find matching key using substring
            for key, val in mapping.items():
                if key in mode:
                    manual_weather = val
                    break
        
        if self.worker and self.worker.isRunning():
            self.worker.adaptive_mode = adaptive
            self.worker.manual_weather = manual_weather

    @Slot(str, str)
    def handle_worker_status(self, msg, level):
        self.console.log(msg, level)
        if level == "error":
            self.lbl_status.setText("System Status: Error ❌")
            self.lbl_status.setStyleSheet("color: #ef4444; font-weight: bold; background-color: #16161f;")
        elif level == "success":
            self.lbl_status.setText("System Status: Running 🟢")
            self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold; background-color: #16161f;")

    @Slot(object, object, str, dict, list, dict)
    def handle_frame_processed(self, raw, annotated, weather, counts, detections, metrics):
        # 1. Update Video Feed Pane
        self.feed_viewer.update_feeds(raw, annotated)
        
        # Increment session tracking
        self.session_frames += 1
        self.session_latencies.append(metrics)
        
        # 2. Update KPI cards
        # Format weather string with emoji
        weather_emojis = {
            'Clear': 'Clear ☀️',
            'Fog': 'Foggy 🌫️',
            'Rain': 'Rainy 🌧️',
            'Night': 'Night 🌙',
            'Snow': 'Snowy ❄️'
        }
        weather_text = weather_emojis.get(weather, f"{weather} 🌤️")
        self.kpi_weather.update_value(weather_text)
        
        # Object counts in plain English: e.g. "3 Cars, 1 Human"
        formatted_counts = []
        # Class rename mapping for non-IT user
        class_rename = {
            'person': 'Human',
            'car': 'Car',
            'truck': 'Truck',
            'bus': 'Bus',
            'motorcycle': 'Motorcycle',
            'bicycle': 'Bicycle',
            'traffic light': 'Traffic Light',
            'cell phone': 'Cell Phone'
        }
        
        for name, count in counts.items():
            friendly_name = class_rename.get(name.lower(), name.capitalize())
            if count > 1:
                # Pluralize simple cases
                if friendly_name.endswith('s') or friendly_name.endswith('ch') or friendly_name.endswith('sh'):
                    friendly_name += "es"
                else:
                    friendly_name += "s"
            formatted_counts.append(f"{count} {friendly_name}")
            
        counts_str = ", ".join(formatted_counts) if formatted_counts else "None 🚗"
        # Truncate if too long for KPI card
        if len(counts_str) > 28:
            counts_str = counts_str[:25] + "..."
        self.kpi_count.update_value(counts_str)
        
        # Visibility Status update based on weather
        visibility_map = {
            'Clear': 'Excellent ☀️',
            'Fog': 'Moderate / Foggy 🌫️',
            'Rain': 'Poor / Rainy 🌧️',
            'Night': 'Night Vision Active 🌙',
            'Snow': 'Reduced / Snowy ❄️'
        }
        visibility_text = visibility_map.get(weather, 'Normal 🌤️')
        self.kpi_visibility.update_value(visibility_text)
        
        # Check if humans are in counts
        has_human = False
        for name in counts.keys():
            if name.lower() == 'person':
                has_human = True
                break
                
        # Safety Alert Level calculation
        is_bad_weather = weather in ['Fog', 'Rain', 'Night', 'Snow']
        has_objects = len(counts) > 0
        
        if is_bad_weather:
            if has_human:
                alert_level = "High Alert 🚨"
                alert_style = "color: #ef4444; font-size: 18px; font-weight: bold;" # Red
            elif has_objects:
                alert_level = "Caution Required ⚠️"
                alert_style = "color: #f97316; font-size: 18px; font-weight: bold;" # Orange
            else:
                alert_level = "Low Visibility 🌫️"
                alert_style = "color: #a78bfa; font-size: 18px; font-weight: bold;" # Purple
        else:
            if has_human:
                alert_level = "Normal Traffic 🚶"
                alert_style = "color: #06b6d4; font-size: 18px; font-weight: bold;" # Cyan
            elif has_objects:
                alert_level = "Normal Traffic 🚗"
                alert_style = "color: #10b981; font-size: 18px; font-weight: bold;" # Green
            else:
                alert_level = "All Clear ✅"
                alert_style = "color: #10b981; font-size: 18px; font-weight: bold;" # Green
                
        self.kpi_alert.update_value(alert_level)
        self.kpi_alert.lbl_val.setStyleSheet(alert_style)
        
        # 3. Update Chart plotting variables (pass total count)
        total_count = sum(counts.values())
        self.chart_widget.update_charts(counts, total_count)
        
        # 4. Save to history list
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for d in detections:
            log_item = {
                'timestamp': timestamp,
                'weather': weather,
                'class': d['class'],
                'confidence': d['confidence']
            }
            self.log_history.append(log_item)
            
        # Limit history list size to avoid memory overflow (cap at 1000 logs)
        if len(self.log_history) > 1000:
            self.log_history.pop(0)
            
        # Event-driven activity logging to console
        # 4a. Weather change log
        if weather != self.last_weather:
            if self.last_weather is not None:
                self.console.log(f"Weather changed to {weather_text}. Restoration filters adjusted automatically.", "info_indigo")
            else:
                self.console.log(f"Initial Weather detected: {weather_text}", "info_indigo")
            self.last_weather = weather
            
        # 4b. Alert level change log
        if alert_level != self.last_alert_level:
            if self.last_alert_level is not None:
                log_style = "warning" if "Caution" in alert_level else ("error" if "High" in alert_level else "success")
                self.console.log(f"Safety Alert Level changed to: {alert_level}", log_style)
            self.last_alert_level = alert_level
            
        # 4c. Human activity log
        if has_human and not self.last_human_detected:
            if is_bad_weather:
                self.console.log("SAFETY WARNING: Human detected under low visibility conditions! Drive carefully.", "error")
            else:
                self.console.log("Activity: Human detected in camera view.", "success")
        elif not has_human and self.last_human_detected:
            self.console.log("Activity: Humans are no longer in camera view.", "info_indigo")
        self.last_human_detected = has_human

        # 4d. Detailed detections count & percentage logging when classes change
        current_classes = set(d['class'].lower() for d in detections)
        if current_classes != self.last_detected_classes:
            if detections:
                class_confidences = {}
                for d in detections:
                    cls_name = d['class']
                    class_confidences.setdefault(cls_name, []).append(d['confidence'])
                
                summary_items = []
                for cls_name, confs in class_confidences.items():
                    friendly_name = class_rename.get(cls_name.lower(), cls_name.capitalize())
                    count = len(confs)
                    max_conf = max(confs) * 100
                    
                    if count > 1:
                        if friendly_name.endswith('s') or friendly_name.endswith('ch') or friendly_name.endswith('sh'):
                            name_str = friendly_name + "es"
                        else:
                            name_str = friendly_name + "s"
                    else:
                        name_str = friendly_name
                    summary_items.append(f"{count} {name_str} ({max_conf:.0f}% confidence)")
                
                details_str = ", ".join(summary_items)
                self.console.log(f"Found: {details_str}", "success")
            else:
                if self.last_detected_classes:
                    self.console.log("No objects in view.", "info_indigo")
            self.last_detected_classes = current_classes

    # Media Source Load Actions
    
    def _prepare_worker(self, source_type, filepath=None):
        # Stop existing background execution
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            
        # Clear session statistics
        self.session_frames = 0
        self.session_latencies = []
        self.last_detected_classes = set()
        self.last_weather = None
        self.last_alert_level = None
        self.last_human_detected = False
            
        # Instantiate worker thread
        self.worker = InferenceWorker(self.detector, source_type=source_type, filepath=filepath)
        self.worker.frame_processed.connect(self.handle_frame_processed)
        self.worker.status_changed.connect(self.handle_worker_status)
        self.worker.finished.connect(self.on_worker_finished)
        
        # Push settings to worker
        self.update_thresholds()
        self.update_weather_mode()
        
        # Toggle control states
        self.btn_stop.setEnabled(True)
        self.lbl_status.setText("System Status: Connecting ⏳")
        self.lbl_status.setStyleSheet("color: #f97316; font-weight: bold; background-color: #16161f;")
        
        # Run thread
        self.worker.start()

    @Slot()
    def start_webcam(self):
        self.console.log("Initializing local camera...", "info")
        self._prepare_worker("webcam")

    @Slot()
    def upload_video(self):
        file_filter = "Video Files (*.mp4 *.avi *.mov *.mkv *.gif)"
        filepath, _ = QFileDialog.getOpenFileName(self, "Select Video File", "", file_filter)
        if filepath:
            self.console.log(f"Video file selected: {filepath}", "info")
            self._prepare_worker("video", filepath=filepath)

    @Slot()
    def upload_image(self):
        file_filter = "Image Files (*.jpg *.jpeg *.png *.webp *.bmp)"
        filepath, _ = QFileDialog.getOpenFileName(self, "Select Image File", "", file_filter)
        if filepath:
            self.console.log(f"Single image uploaded: {filepath}", "info")
            
            # Read and process image statically
            img = cv2.imread(filepath)
            if img is not None:
                self.lbl_status.setText("System Status: Finished 🟢")
                self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold; background-color: #16161f;")
                
                # Read thresholds dynamically from GUI sliders
                conf = self.slider_conf.value() / 100.0
                iou = self.slider_iou.value() / 100.0
                
                mode = self.combo_weather.currentText()
                adaptive = "Auto-Detect" in mode
                
                manual_weather = None
                if not adaptive:
                    mapping = {
                        "Clear Weather": "Clear",
                        "Foggy Weather": "Fog",
                        "Rainy Weather": "Rain",
                        "Night / Low Light": "Night",
                        "Snowy Weather": "Snow"
                    }
                    for key, val_w in mapping.items():
                        if key in mode:
                            manual_weather = val_w
                            break
                
                t_start = time.time()
                annotated, enhanced, weather, weather_confs, counts, detections, metrics = self.detector.detect(
                    img,
                    conf_thres=conf,
                    iou_thres=iou,
                    adaptive_mode=adaptive,
                    manual_weather=manual_weather,
                    is_webcam=False
                )
                
                self.handle_frame_processed(img, annotated, weather, counts, detections, metrics)
                self.console.log(f"Processed image successfully. Weather class: {weather}", "success")
                
                # Print image object percentage evaluation report neatly
                img_report_lines = [
                    "==================================================",
                    "       🖼️ IMAGE OBJECTS EVALUATION REPORT",
                    "==================================================",
                    f" • Weather Classified:            {weather}",
                    " • Objects Detected & Confidences:"
                ]
                if detections:
                    for d in detections:
                        img_report_lines.append(f"   - {d['class']}: {d['confidence']*100:.0f}% confidence")
                else:
                    img_report_lines.append("   - No objects detected.")
                img_report_lines.append("==================================================")
                
                for line in img_report_lines:
                    self.console.appendHtml(f"<font color='#10b981'><b>{line}</b></font>")
                    print(line)
            else:
                self.console.log("Failed to load selected image array.", "error")

    @Slot()
    def stop_feed(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.console.log("Inference pipeline thread terminated.", "warning")
            self.btn_stop.setEnabled(False)
            self.lbl_status.setText("System Status: Stopped 🛑")
            self.lbl_status.setStyleSheet("color: #ef4444; font-weight: bold; background-color: #16161f;")
            self.feed_viewer.clear_feeds()
            
            # Print evaluation report
            self.print_evaluation_report()

    @Slot()
    def on_worker_finished(self):
        self.btn_stop.setEnabled(False)
        self.lbl_status.setText("System Status: Standby ⚪")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-weight: bold; background-color: #16161f;")
        
        # Print evaluation report if stream finished on its own
        self.print_evaluation_report()

    def print_evaluation_report(self):
        if self.session_frames > 0:
            # Gather unique detected objects and their maximum confidence throughout the session
            unique_detections = {}
            for log in self.log_history:
                cls_name = log['class']
                conf = log['confidence']
                unique_detections.setdefault(cls_name, []).append(conf)
            
            report_lines = [
                "==================================================",
                "       📊 SESSION OBJECTS EVALUATION REPORT",
                "==================================================",
                f" • Total Frames Processed:        {self.session_frames}",
                " • Detected Objects & Peak Confidences:"
            ]
            
            if unique_detections:
                for cls_name, confs in unique_detections.items():
                    count = len(confs)
                    max_conf = max(confs) * 100
                    report_lines.append(f"   - {cls_name}: {count} detected (max confidence: {max_conf:.0f}%)")
            else:
                report_lines.append("   - No objects detected during session.")
                
            report_lines.append("==================================================")
            
            # Print to GUI console
            self.console.log("Session terminated. Objects evaluation report generated.", "info_indigo")
            for line in report_lines:
                # Add inline logs to GUI
                self.console.appendHtml(f"<font color='#a78bfa'><b>{line}</b></font>")
                # Print to terminal output
                print(line)
                
            # Clear stats
            self.session_frames = 0
            self.session_latencies = []

    # Export functions
    
    @Slot()
    def show_export_menu(self):
        if not self.log_history:
            QMessageBox.information(self, "No Data to Save", "No objects have been detected yet. Run the detector on an image or video first before saving a report.")
            return
            
        menu = QMenu(self)
        csv_action = QAction("Save as CSV File", self)
        xlsx_action = QAction("Save as Excel Spreadsheet", self)
        pdf_action = QAction("Save as PDF Document", self)
        
        csv_action.triggered.connect(lambda: self.trigger_export("csv"))
        xlsx_action.triggered.connect(lambda: self.trigger_export("xlsx"))
        pdf_action.triggered.connect(lambda: self.trigger_export("pdf"))
        
        menu.addAction(csv_action)
        menu.addAction(xlsx_action)
        menu.addAction(pdf_action)
        
        # Show menu below the export button
        menu.exec(self.btn_export.mapToGlobal(self.btn_export.rect().bottomLeft()))

    def trigger_export(self, file_type):
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if file_type == "csv":
            default_name = f"ai_detection_report_{timestamp}.csv"
            file_filter = "CSV Files (*.csv)"
            filepath, _ = QFileDialog.getSaveFileName(self, "Save CSV Report", default_name, file_filter)
            if filepath:
                success, msg = ReportExporter.export_csv(filepath, self.log_history)
                # Translate success message to friendly terms
                friendly_msg = "Successfully saved report to CSV file!" if success else f"Error saving file: {msg}"
                self.console.log(friendly_msg, "success" if success else "error")
                
        elif file_type == "xlsx":
            default_name = f"ai_detection_report_{timestamp}.xlsx"
            file_filter = "Excel Files (*.xlsx)"
            filepath, _ = QFileDialog.getSaveFileName(self, "Save Excel Report", default_name, file_filter)
            if filepath:
                success, msg = ReportExporter.export_excel(filepath, self.log_history)
                friendly_msg = "Successfully saved report to Excel file!" if success else f"Error saving file: {msg}"
                self.console.log(friendly_msg, "success" if success else "error")
                
        elif file_type == "pdf":
            default_name = f"ai_detection_report_{timestamp}.pdf"
            file_filter = "PDF Files (*.pdf)"
            filepath, _ = QFileDialog.getSaveFileName(self, "Save PDF Report", default_name, file_filter)
            if filepath:
                success, msg = ReportExporter.export_pdf(filepath, self.log_history)
                friendly_msg = "Successfully saved PDF report document!" if success else f"Error saving file: {msg}"
                self.console.log(friendly_msg, "success" if success else "error")

    @Slot()
    def clear_history(self):
        self.log_history.clear()
        self.console.log("Detection history logs cleared.", "warning")

    def closeEvent(self, event):
        # Make sure to close threads before closing app
        if self.worker and self.worker.isRunning():
            self.worker.stop()
        event.accept()
