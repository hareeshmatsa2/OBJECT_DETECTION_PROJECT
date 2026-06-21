import os
import argparse

# 1. Register custom blocks in Ultralytics before importing YOLO
from models.cwad_yolo import CBAM, LightSDI, DK_SCDown
try:
    import ultralytics.nn.modules as ultralytics_modules
    import ultralytics.nn.tasks as ultralytics_tasks
    
    setattr(ultralytics_modules, 'CBAM', CBAM)
    setattr(ultralytics_modules, 'LightSDI', LightSDI)
    setattr(ultralytics_modules, 'DK_SCDown', DK_SCDown)
    
    setattr(ultralytics_modules.block, 'CBAM', CBAM)
    setattr(ultralytics_modules.block, 'LightSDI', LightSDI)
    setattr(ultralytics_modules.block, 'DK_SCDown', DK_SCDown)
    
    setattr(ultralytics_tasks, 'CBAM', CBAM)
    setattr(ultralytics_tasks, 'LightSDI', LightSDI)
    setattr(ultralytics_tasks, 'DK_SCDown', DK_SCDown)
except Exception as e:
    print(f"[-] Warning: Failed to register custom modules: {e}")

from ultralytics import YOLO

def evaluate_model(model_path, dataset_yaml):
    """
    Run YOLO model validation on CPU and display precision, recall, and mAP metrics.
    Supports evaluating custom cwad_yolo weights files.
    """
    print("=" * 65)
    print("        OMNIDETECT - CUSTOM CWAD-YOLO MODEL EVALUATION")
    print("=" * 65)
    print(f"Loading Model Weights: {model_path}")
    print(f"Dataset Config: {dataset_yaml}")
    
    project_root = os.path.dirname(os.path.abspath(__file__))
    yaml_path = os.path.join(project_root, dataset_yaml)
    
    if not os.path.exists(yaml_path):
        # Fallback to check default coco128.yaml in datasets subfolder
        yaml_path = os.path.join(project_root, 'datasets', 'coco128', 'coco128.yaml')
        if not os.path.exists(yaml_path):
            print(f"[-] ERROR: Dataset config not found at: {yaml_path}")
            return
            
    try:
        # Load model with custom layers registered
        model = YOLO(model_path)
        
        print("[+] Running evaluation on validation split (CPU)...")
        metrics = model.val(data=yaml_path, device='cpu', verbose=False)
        
        results_dict = metrics.results_dict
        precision = results_dict.get('metrics/precision(B)', 0) * 100
        recall = results_dict.get('metrics/recall(B)', 0) * 100
        map50 = results_dict.get('metrics/mAP50(B)', 0) * 100
        map50_95 = results_dict.get('metrics/mAP50-95(B)', 0) * 100
        
        speed_pre = metrics.speed.get('preprocess', 0)
        speed_inf = metrics.speed.get('inference', 0)
        speed_post = metrics.speed.get('postprocess', 0)
        total_time = speed_pre + speed_inf + speed_post
        
        print("\n" + "=" * 65)
        print("                  EVALUATION METRICS REPORT")
        print("=" * 65)
        print(f"Target Weights:     {model_path}")
        print(f"Dataset YAML:       {dataset_yaml}")
        print("-" * 65)
        print(f"Accuracy & Precision Metrics:")
        print(f"  - Precision (P):        {precision:.2f}%")
        print(f"  - Recall (R):           {recall:.2f}%")
        print(f"  - mAP @ 0.50:           {map50:.2f}%")
        print(f"  - mAP @ 0.50-0.95:      {map50_95:.2f}%")
        print("-" * 65)
        print(f"CPU Inference Latency (per frame):")
        print(f"  - Pre-processing:       {speed_pre:.2f} ms")
        print(f"  - YOLO Inference:       {speed_inf:.2f} ms")
        print(f"  - Post-processing:      {speed_post:.2f} ms")
        print(f"  - Total Frame Latency:  {total_time:.2f} ms")
        print(f"  - Projected FPS:        {1000.0/max(1.0, total_time):.1f} FPS")
        print("=" * 65 + "\n")
        
    except Exception as e:
        print(f"[-] ERROR: Failed to run validation evaluation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="CWAD-YOLO Model Evaluation Utility")
    parser.add_argument('--model', type=str, default='yolov8n.pt',
                        help="Path to YOLO model weights (e.g. yolov8n.pt or runs/detect/cwad_yolo_train/weights/best.pt)")
    parser.add_argument('--dataset', type=str, default='datasets/coco128/coco128.yaml',
                        help="Path to dataset configuration YAML file")
                        
    args = parser.parse_args()
    evaluate_model(args.model, args.dataset)
