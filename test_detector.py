import os
import cv2
from detector import ObjectDetector

def main():
    print("=" * 60)
    print("        OMNIDETECT - WEATHER-ADAPTIVE PIPELINE TEST")
    print("=" * 60)
    
    project_root = os.path.dirname(os.path.abspath(__file__))
    sample_path = os.path.join(project_root, 'sample_images', 'traffic_rain.png')
    
    if not os.path.exists(sample_path):
        print(f"[-] ERROR: Sample image not found at: {sample_path}")
        return
        
    print(f"[+] Located test sample image: {sample_path}")
    print("[+] Loading ObjectDetector orchestrator...")
    
    try:
        # Load detector (uses best.pt or falls back to yolov8n.pt if not trained yet)
        detector = ObjectDetector()
        print("[+] ObjectDetector orchestrator loaded successfully.")
    except Exception as e:
        print(f"[-] ERROR: Failed to load detector orchestrator: {e}")
        import traceback
        traceback.print_exc()
        return
        
    img = cv2.imread(sample_path)
    if img is None:
        print("[-] ERROR: OpenCV failed to read sample image.")
        return
    print(f"[+] Loaded image shape: {img.shape[1]}x{img.shape[0]}")
    
    print("[+] Running Adaptive Processing Pipeline (Classifier -> Restoration -> BBox Detection)...")
    try:
        annotated_img, enhanced_img, weather_class, weather_confidences, class_counts, detections, metrics = detector.detect(
            img,
            conf_thres=0.25,
            iou_thres=0.45,
            adaptive_mode=True
        )
        
        print("[+] Processing pipeline complete.")
        print(f"[+] Classified Weather: {weather_class}")
        print("[+] Weather Class Confidences:")
        for w_name, conf in weather_confidences.items():
            print(f"    - {w_name}: {conf*100:.1f}%")
            
        print("-" * 50)
        print(f"[+] Bounding boxes tracked: {len(detections)}")
        print("[+] Class counts breakdown:")
        for cls_name, count in class_counts.items():
            print(f"    - {cls_name}: {count}")
            
        print("-" * 50)
        print("[+] Latency timings Breakdown:")
        print(f"    - Weather classification: {metrics['classification_ms']} ms")
        print(f"    - Image restoration:      {metrics['enhancement_ms']} ms")
        print(f"    - Object detection:       {metrics['yolo_ms']} ms")
        print(f"    - Total Frame Latency:    {metrics['total_ms']} ms")
        
        # Save output image
        out_dir = os.path.join(project_root, 'test_results')
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, 'sample_adaptive_detected_output.jpg')
        cv2.imwrite(out_path, annotated_img)
        print(f"[+] Annotated pipeline image saved to: {out_path}")
        
        print("=" * 60)
        print("         ADAPTIVE PIPELINE VERIFICATION SUCCESSFUL")
        print("=" * 60)
        
    except Exception as e:
        print(f"[-] ERROR: Verification exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
