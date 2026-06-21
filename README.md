# Weather-Adaptive Enhanced CWAD-YOLO for Robust Object Detection in Adverse Weather Conditions

This project implements a complete, research-grade Computer Vision system for autonomous driving object detection under adverse weather environments (Fog, Rain, Snow, Night, Low-light). It is built upon the **CWAD-YOLO** architecture (using YOLO11s as a base, with a Small Object Detection Layer, LightSDI feature fusion, DK_SCDown downsampling, and Wise-IoU v2 loss), and introduces novel **Weather-Adaptive Restorations** and **CBAM Attention** block features.

---

## 🚀 Key Architectural Innovations

1. **Weather Classification Module (lightweight CNN)**: A custom 5-class network that predicts the environment weather context (Fog, Rain, Snow, Night, Clear) in under 3ms on CPU.
2. **Weather-Adaptive Enhancement Module**: Dynamic routing pipelines:
   * **Fog**: Dark Channel Prior (DCP) + Guided Filter transmission map refinement.
   * **Rain**: High/Low-frequency guide splitting and directional stroke suppression.
   * **Night/Low-light**: LAB CLAHE + Retinex illumination estimation.
   * **Snow**: Saturation compensation and overexposure glare clipping.
3. **Enhanced CWAD-YOLO**:
   * **Small Object Detection Layer (SODL)**: Adds a 4th detection head at stride 4 (`P2`) to identify distant pedestrians and signs.
   * **LightSDI Feature Fusion**: Computes cross-scale spatial and depth-wise interaction maps with minimal parameters.
   * **DK_SCDown**: A channel split-and-shuffle block with parallel dilated convolutions to prevent feature loss during downsampling.
   * **Wise-IoU v2 Bbox Loss**: Utilizes a dynamic non-monotonic focusing coefficient based on IoU outlier distributions.
   * **CBAM Attention Blocks**: Embedded after downsampling and before neck fusion nodes to isolate features through fog and rain glare.

---

## 📂 Project Directory Structure

```text
├── models/
│   ├── cwad_yolo.py        # Implementation of CBAM, LightSDI, and DK_SCDown layers
│   ├── cwad_yolo.yaml      # Multi-scale 4-head YOLO11s configuration definition
│   ├── classifier.py       # Weather Classifier CNN architecture
│   ├── enhancement.py      # Weather enhancement algorithms: Dehaze, Derain, Low-light, Snow
│   └── wiou.py             # Wise-IoU v2 loss function
├── training/
│   ├── train_classifier.py # Weather classifier training workflow
│   ├── train_detector.py   # Enhanced CWAD-YOLO detector training workflow
│   └── augmentations.py    # Synthesized weather augmentations
├── ui/
│   ├── dashboard.py        # PySide6 main dashboard & worker threads
│   ├── widgets.py          # Custom KPI cards, feed splits, and charts
│   ├── theme.py            # Premium dark theme stylesheet
│   └── exporter.py         # CSV, Excel, and PDF report generators
├── app.py                  # PySide6 Desktop Application Launcher
├── detector.py             # Unified object detection pipeline wrapper
├── train.py                # Wrapper command to run training pipelines
├── val.py                  # Evaluation benchmark script (CPU optimized)
├── test_detector.py        # Verify pipeline on sample image
└── requirements.txt        # Package dependencies (PySide6, openpyxl, reportlab, etc.)
```

---

## 💻 Setup Instructions

Ensure you have Python 3.10+ installed. Install the package requirements:

```bash
pip install -r requirements.txt
```

---

## 📊 Running the Desktop Dashboard

The dashboard provides a premium dark theme to test object detection on live streams, video uploads, or images.

Run the launcher directly:
```bash
python app.py
```

### Dashboard Key Features:
* **Bimodal Feed Viewer**: Side-by-side display of the raw adverse weather feed and the enhanced/detected output feed.
* **Weather KPI metrics**: Displays active weather classes, FPS speed metrics, total object counts, and individual model timings.
* **Performance Charts**: Real-time histograms showing class category distribution and line plots tracking inference latency.
* **Export Subsystem**: Save stream logs directly to Excel (`openpyxl`), CSV, or print structured PDF reports with table matrices.

---

## 🛠️ Running CPU-Optimized Training

### 1. Training the Weather Classifier
To train the lightweight weather classifier (automatically creates mock datasets if data directories are not supplied):
```bash
python train.py --task classify --epochs 10 --batch 16
```
*Saves weights to `runs/classify/weather_classifier.pt`.*

### 2. Training the Enhanced CWAD-YOLO Detector
To train the customized detector with weather-simulation augmentations on your custom dataset:
```bash
python train.py --task detect --epochs 5 --batch 4 --dataset datasets/coco128/coco128.yaml
```
*Saves weights to `runs/detect/cwad_yolo_train/weights/best.pt`.*

---

## 📊 Benchmarking and Metrics Verification

Compute Precision, Recall, and mAP metrics of your trained models on CPU:

```bash
python val.py --model runs/detect/cwad_yolo_train/weights/best.pt --dataset datasets/coco128/coco128.yaml
```
