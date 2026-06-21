import os
import json
import random
import zipfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# Target classes to filter
TARGET_CLASSES = {
    'car', 'truck', 'bus', 'motorcycle', 'bicycle', 'airplane', 'boat', 'train',
    'person',
    'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe',
    'laptop', 'keyboard', 'mouse', 'tv', 'cell phone'
}

def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    sample_images_dir = os.path.join(project_root, 'sample_images')
    os.makedirs(sample_images_dir, exist_ok=True)
    
    zip_path = os.path.join(project_root, 'annotations_trainval2017.zip')
    json_name = 'annotations/instances_val2017.json'
    json_path = os.path.join(project_root, 'instances_val2017.json')
    
    # Step 1: Download annotations zip if instances_val2017.json doesn't exist
    if not os.path.exists(json_path):
        if not os.path.exists(zip_path):
            url = 'http://images.cocodataset.org/annotations/annotations_trainval2017.zip'
            print(f"[+] Downloading COCO 2017 annotations zip (~241MB) from {url}...")
            urllib.request.urlretrieve(url, zip_path)
            print("[+] Download complete.")
            
        print(f"[+] Extracting {json_name} from zip...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extract(json_name, project_root)
            
        # Move it to the project root and rename
        extracted_path = os.path.join(project_root, json_name)
        os.replace(extracted_path, json_path)
        
        # Clean up temporary folders and zip
        try:
            os.rmdir(os.path.join(project_root, 'annotations'))
            os.remove(zip_path)
            print("[+] Cleaned up temporary zip and annotations directories.")
        except Exception as e:
            print(f"[!] Cleanup warning: {e}")
            
    # Step 2: Parse JSON annotations
    print("[+] Loading and parsing instances_val2017.json...")
    with open(json_path, 'r') as f:
        data = json.load(f)
        
    # Map category names to IDs
    cat_ids = set()
    for cat in data['categories']:
        if cat['name'].lower() in TARGET_CLASSES:
            cat_ids.add(cat['id'])
            
    print(f"[+] Found {len(cat_ids)} target classes matching filter.")
    
    # Identify image IDs containing at least one target class
    img_ids_with_targets = set()
    for ann in data['annotations']:
        if ann['category_id'] in cat_ids:
            img_ids_with_targets.add(ann['image_id'])
            
    print(f"[+] Found {len(img_ids_with_targets)} images containing target classes.")
    
    # Filter image metadata details (unique coco_url lists)
    valid_images = []
    seen_file_names = set()
    for img in data['images']:
        if img['id'] in img_ids_with_targets:
            if img['file_name'] not in seen_file_names:
                valid_images.append({
                    'id': img['id'],
                    'file_name': img['file_name'],
                    'coco_url': img['coco_url']
                })
                seen_file_names.add(img['file_name'])
            
    print(f"[+] Found {len(valid_images)} unique matching images in dataset.")
    
    # Step 3: Randomly select 500 images
    if len(valid_images) < 500:
        print(f"[!] Warning: Only found {len(valid_images)} valid images. Downloading all of them.")
        selected_images = valid_images
    else:
        random.seed(42)  # For consistent selection
        selected_images = random.sample(valid_images, 500)
        print("[+] Randomly selected exactly 500 unique images.")
        
    # Step 4: Download in parallel
    print(f"[+] Downloading {len(selected_images)} images into {sample_images_dir} (running 12 threads)...")
    
    def download_img(img_info):
        file_path = os.path.join(sample_images_dir, img_info['file_name'])
        if os.path.exists(file_path):
            return True
        try:
            urllib.request.urlretrieve(img_info['coco_url'], file_path)
            return True
        except Exception as e:
            print(f"[-] Error downloading {img_info['file_name']}: {e}")
            return False

    with ThreadPoolExecutor(max_workers=12) as executor:
        results = list(executor.map(download_img, selected_images))
        
    success_count = sum(1 for r in results if r)
    print(f"[+] Process complete. Successfully downloaded {success_count} / {len(selected_images)} images.")

if __name__ == '__main__':
    main()
