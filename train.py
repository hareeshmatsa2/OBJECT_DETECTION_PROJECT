import argparse
import sys
import os

def main():
    parser = argparse.ArgumentParser(description="OmniDetect - Custom Model Training Wrapper")
    parser.add_argument('--task', type=str, default='detect', choices=['detect', 'classify'],
                        help="Select training target: 'detect' for custom CWAD-YOLO detector or 'classify' for Weather Classifier CNN.")
    parser.add_argument('--epochs', type=int, default=5, help="Number of training epochs")
    parser.add_argument('--batch', type=int, default=4, help="Batch size")
    parser.add_argument('--imgsz', type=int, default=640, help="Image size (for detect task)")
    parser.add_argument('--lr', type=float, default=0.01, help="Initial learning rate")
    parser.add_argument('--dataset', type=str, default='datasets/coco128/coco128.yaml',
                        help="Path to dataset configuration YAML file (for detect task)")
    parser.add_argument('--data_dir', type=str, default='datasets/weather_classifier',
                        help="Path to classifier dataset directory (for classify task)")
                        
    # Parse known args to pass remainder
    args, unknown = parser.parse_known_args()
    
    # Enforce absolute python search path to prevent import error variations
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
        
    if args.task == 'detect':
        from training.train_detector import run_detector_training
        run_detector_training(
            epochs=args.epochs,
            batch_size=args.batch,
            imgsz=args.imgsz,
            lr0=args.lr,
            dataset_yaml=args.dataset
        )
    elif args.task == 'classify':
        # Weather classifier defaults learning rate slightly lower
        from training.train_classifier import run_classifier_training
        lr = args.lr if args.lr != 0.01 else 0.001
        run_classifier_training(
            data_dir=args.data_dir,
            epochs=args.epochs,
            batch_size=args.batch,
            lr=lr
        )

if __name__ == '__main__':
    main()
