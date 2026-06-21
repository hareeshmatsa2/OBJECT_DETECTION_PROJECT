import os
import sys
import argparse

# 1. Inject custom modules into Ultralytics namespace BEFORE importing YOLO
# This allows the YOLO parser to construct our custom modules from the YAML configuration.
from models.cwad_yolo import CBAM, LightSDI, DK_SCDown

try:
    import ultralytics.nn.modules as ultralytics_modules
    import ultralytics.nn.tasks as ultralytics_tasks
    
    # Register layers
    setattr(ultralytics_modules, 'CBAM', CBAM)
    setattr(ultralytics_modules, 'LightSDI', LightSDI)
    setattr(ultralytics_modules, 'DK_SCDown', DK_SCDown)
    
    setattr(ultralytics_modules.block, 'CBAM', CBAM)
    setattr(ultralytics_modules.block, 'LightSDI', LightSDI)
    setattr(ultralytics_modules.block, 'DK_SCDown', DK_SCDown)
    
    setattr(ultralytics_tasks, 'CBAM', CBAM)
    setattr(ultralytics_tasks, 'LightSDI', LightSDI)
    setattr(ultralytics_tasks, 'DK_SCDown', DK_SCDown)
    
    print("[+] Successfully registered custom modules (CBAM, LightSDI, DK_SCDown) in Ultralytics.")
except Exception as e:
    print(f"[-] Warning: Failed to register custom modules in Ultralytics: {e}")

from ultralytics import YOLO

def run_detector_training(epochs, batch_size, imgsz, lr0, dataset_yaml):
    """
    Runs training for the custom Weather-Adaptive Enhanced CWAD-YOLO model.
    Optimized for AMD Ryzen CPU configurations.
    """
    print("=" * 65)
    print("      OMNIDETECT - CUSTOM CWAD-YOLO TRAINING PIPELINE")
    print("=" * 65)
    print(f"Model Config: models/cwad_yolo.yaml")
    print(f"Dataset Config: {dataset_yaml}")
    print(f"Training Epochs: {epochs}")
    print(f"Batch Size: {batch_size}")
    print(f"Image Resolution: {imgsz}x{imgsz}")
    print(f"Initial Learning Rate: {lr0}")
    print("Device: CPU")
    print("=" * 65)

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    yaml_path = os.path.join(project_root, dataset_yaml)
    
    if not os.path.exists(yaml_path):
        # Fallback to check default coco128.yaml in datasets subfolder
        yaml_path = os.path.join(project_root, 'datasets', 'coco128', 'coco128.yaml')
        if not os.path.exists(yaml_path):
            raise FileNotFoundError(f"[-] ERROR: Dataset configuration YAML not found at: {dataset_yaml}")
            
    print(f"[+] Using dataset config: {yaml_path}")
    print("[+] Building custom CWAD-YOLO architecture from YAML structure...")

    # Load custom model structure
    cfg_path = os.path.join(project_root, 'models', 'cwad_yolo.yaml')
    model = YOLO(cfg_path)

    # Note: To utilize transfer learning from pretrained yolo11s weights:
    # We can load weights on top of the built model structure or train directly.
    # If the user has yolo11s.pt, we can load backbone weights.
    pretrained_weights = os.path.join(project_root, 'yolo11s.pt')
    if os.path.exists(pretrained_weights):
        print(f"[+] Found pretrained YOLO11s weights at {pretrained_weights}. Applying transfer learning...")
        try:
            # Load weights matching backbone parameters
            model.load(pretrained_weights)
            print("[+] Pretrained weights loaded successfully.")
        except Exception as e:
            print(f"[-] Warning: Partial weight matching failed (expected due to custom layers like DK_SCDown and CBAM): {e}")
            print("[+] Proceeding with architecture initialization.")
    else:
        print("[!] Pretrained weights yolo11s.pt not found. Initializing random weights.")

    # Training arguments optimized for physical CPU execution (prevent locks, memory limit)
    augment_args = {
        'hsv_h': 0.015,
        'hsv_s': 0.75,     # enhanced saturation for adverse weather
        'hsv_v': 0.45,     # enhanced brightness simulation
        'degrees': 10.0,
        'translate': 0.1,
        'scale': 0.5,
        'fliplr': 0.5,
        'mosaic': 1.0,     # Mosaic augmentation is highly effective
        'mixup': 0.15,
        'blur': 0.15       # Simulate driving motion blur
    }

    print("[+] Launching training loop on CPU physical cores...")
    
    try:
        model.train(
            data=yaml_path,
            epochs=epochs,
            batch=batch_size,
            imgsz=imgsz,
            lr0=lr0,
            device='cpu',
            workers=2,         # safe threading boundary to prevent locked CPU threads
            cache=False,       # guard RAM buffer size
            project=os.path.join(project_root, 'runs', 'detect'),
            name='cwad_yolo_train',
            **augment_args
        )
        print("[+] Training completed successfully.")
        
        # Save custom trained model evaluation summary
        best_weights = os.path.join(project_root, 'runs', 'detect', 'cwad_yolo_train', 'weights', 'best.pt')
        if os.path.exists(best_weights):
            print(f"[+] Loading best custom weights for final evaluation...")
            eval_model = YOLO(best_weights)
            metrics = eval_model.val(data=yaml_path, device='cpu', verbose=False)
            results_dict = metrics.results_dict
            
            p = results_dict.get('metrics/precision(B)', 0) * 100
            r = results_dict.get('metrics/recall(B)', 0) * 100
            map50 = results_dict.get('metrics/mAP50(B)', 0) * 100
            map50_95 = results_dict.get('metrics/mAP50-95(B)', 0) * 100
            
            print("\n" + "=" * 65)
            print("                 FINAL CWAD-YOLO MODEL METRICS")
            print("=" * 65)
            print(f"Precision (P):        {p:.2f}%")
            print(f"Recall (R):           {r:.2f}%")
            print(f"mAP @ 0.50:           {map50:.2f}%")
            print(f"mAP @ 0.50-0.95:      {map50_95:.2f}%")
            print(f"Saved weights: {best_weights}")
            print("=" * 65 + "\n")
            
    except Exception as e:
        print(f"[-] ERROR: Exception occurred during training process: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Train custom Weather-Adaptive CWAD-YOLO detector")
    parser.add_argument('--epochs', type=int, default=5, help="Number of training epochs")
    parser.add_argument('--batch', type=int, default=4, help="Batch size (lowered to prevent CPU memory lock)")
    parser.add_argument('--imgsz', type=int, default=640, help="Image resolution size")
    parser.add_argument('--lr', type=float, default=0.01, help="Initial learning rate")
    parser.add_argument('--dataset', type=str, default='datasets/coco128/coco128.yaml',
                        help="Path to dataset configuration YAML file")
                        
    args = parser.parse_args()
    run_detector_training(
        epochs=args.epochs,
        batch_size=args.batch,
        imgsz=args.imgsz,
        lr0=args.lr,
        dataset_yaml=args.dataset
    )
