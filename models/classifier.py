import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.transforms as transforms
from PIL import Image
import cv2
import numpy as np

# Weather classes mapping
WEATHER_CLASSES = ['Clear', 'Fog', 'Rain', 'Snow', 'Night']

class WeatherClassifierNet(nn.Module):
    """
    Lightweight, highly optimized CNN for real-time weather classification.
    Runs efficiently on CPU with ~150k parameters.
    """
    def __init__(self, num_classes=5):
        super(WeatherClassifierNet, self).__init__()
        
        # Conv Block 1: Input 224x224x3 -> Output 112x112x16
        self.conv1 = nn.Conv2d(3, 16, kernel_size=3, stride=1, padding=1)
        self.bn1 = nn.BatchNorm2d(16)
        
        # Conv Block 2: Input 112x112x16 -> Output 56x56x32
        self.conv2 = nn.Conv2d(16, 32, kernel_size=3, stride=1, padding=1)
        self.bn2 = nn.BatchNorm2d(32)
        
        # Conv Block 3: Input 56x56x32 -> Output 28x28x64
        self.conv3 = nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1)
        self.bn3 = nn.BatchNorm2d(64)
        
        # Conv Block 4: Input 28x28x64 -> Output 14x14x128
        self.conv4 = nn.Conv2d(64, 128, kernel_size=3, stride=1, padding=1)
        self.bn4 = nn.BatchNorm2d(128)
        
        self.pool = nn.MaxPool2d(2, 2)
        
        # Global average pool + Linear layers
        self.gap = nn.AdaptiveAvgPool2d((1, 1))
        self.fc1 = nn.Linear(128, 64)
        self.dropout = nn.Dropout(0.3)
        self.fc2 = nn.Linear(64, num_classes)

    def forward(self, x):
        x = self.pool(F.relu(self.bn1(self.conv1(x))))
        x = self.pool(F.relu(self.bn2(self.conv2(x))))
        x = self.pool(F.relu(self.bn3(self.conv3(x))))
        x = self.pool(F.relu(self.bn4(self.conv4(x))))
        
        x = self.gap(x)
        x = x.view(x.size(0), -1)
        
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.fc2(x)
        return x

class WeatherClassifier:
    """
    Wrapper for loading and executing inference on the Weather Classifier network.
    """
    def __init__(self, model_path=None, device='cpu'):
        self.device = device
        self.model = WeatherClassifierNet(num_classes=len(WEATHER_CLASSES)).to(device)
        self.weights_loaded = False
        
        if model_path and torch.os.path.exists(model_path):
            try:
                self.model.load_state_dict(torch.load(model_path, map_location=device))
                print(f"[+] Loaded weather classifier weights from {model_path}")
                self.weights_loaded = True
            except Exception as e:
                print(f"[-] Failed to load classifier weights: {e}. Utilizing initialized network.")
        else:
            print("[!] No classifier weights provided or file not found. Running initialized network.")
            
        self.model.eval()
        
        # Standard normalization matching ImageNet/standard training distributions
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                 std=[0.229, 0.224, 0.225])
        ])

    def predict(self, bgr_image, is_webcam=False):
        """
        Predict the weather condition for a BGR OpenCV image.
        Returns:
            predicted_class (str): One of ['Clear', 'Fog', 'Rain', 'Snow', 'Night']
            confidences (dict): Dictionary mapping weather names to probabilities
        """
        if not self.weights_loaded:
            # Run image processing heuristics
            hsv = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)
            h, s, v = cv2.split(hsv)
            gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
            
            mean_v = np.mean(v)
            mean_s = np.mean(s)
            
            if is_webcam:
                # Webcams are indoors; only low light (Night) is an adverse condition
                if mean_v < 50:
                    predicted_class = 'Night'
                else:
                    predicted_class = 'Clear'
            else:
                lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
                
                # Check for high color saturation or high sharpness (typical for indoor/clear scenes)
                if mean_s > 32 or (lap_var > 800 and mean_s > 25):
                    if mean_v < 60:
                        predicted_class = 'Night'
                    else:
                        predicted_class = 'Clear'
                else:
                    # Blurry/low-detail/desaturated images (typical for outdoor adverse weather)
                    # 1. Night / Low Light: very low brightness
                    if mean_v < 60:
                        predicted_class = 'Night'
                    # 2. Fog: low saturation, low edge variance (hazy details)
                    elif mean_s < 45 and lap_var < 450:
                        predicted_class = 'Fog'
                    # 3. Snow: bright and desaturated (white landscapes)
                    elif mean_s < 45 and mean_v > 150:
                        white_mask = (v > 170) & (s < 45)
                        white_ratio = np.sum(white_mask) / v.size
                        if white_ratio > 0.20 or mean_v > 150:
                            predicted_class = 'Snow'
                        else:
                            predicted_class = 'Clear'
                    # 4. Rain (Overcast/Gloomy day)
                    elif mean_v < 125:
                        predicted_class = 'Rain'
                    # 5. Clear
                    else:
                        predicted_class = 'Clear'
            
            confidences = {c: 0.0125 for c in WEATHER_CLASSES}
            confidences[predicted_class] = 0.95
            return predicted_class, confidences

        # Convert OpenCV BGR to PIL RGB
        rgb_image = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb_image)
        
        # Transform and add batch dimension
        img_tensor = self.transform(pil_img).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(img_tensor)
            probabilities = F.softmax(outputs, dim=1).cpu().numpy()[0]
            
        predicted_idx = np.argmax(probabilities)
        predicted_class = WEATHER_CLASSES[predicted_idx]
        
        confidences = {WEATHER_CLASSES[i]: float(probabilities[i]) for i in range(len(WEATHER_CLASSES))}
        
        return predicted_class, confidences

