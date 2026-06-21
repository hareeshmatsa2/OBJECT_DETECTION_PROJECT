import os
import argparse
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
from models.classifier import WeatherClassifierNet, WEATHER_CLASSES

class MockWeatherDataset(Dataset):
    """
    Mock dataset that generates dynamic color-adjusted structures on the fly.
    Allows testing/running the classifier training pipeline out of the box.
    """
    def __init__(self, size=150, transform=None):
        self.size = size
        self.transform = transform
        self.classes = WEATHER_CLASSES

    def __len__(self):
        return self.size

    def __getitem__(self, idx):
        # Determine class based on index to distribute evenly
        label_idx = idx % len(self.classes)
        label_name = self.classes[label_idx]
        
        # Generate an image with colors simulating the weather
        img_array = np.zeros((224, 224, 3), dtype=np.uint8)
        
        if label_name == 'Clear':
            # Bright sunny day (yellow sun, blue sky)
            img_array[:, :, 0] = 230  # Blue
            img_array[:, :, 1] = 160  # Green
            img_array[:, :, 2] = 20   # Red
        elif label_name == 'Fog':
            # Grey haze
            img_array.fill(190)
        elif label_name == 'Rain':
            # Dark grey with vertical streak noise
            img_array.fill(100)
            img_array[::2, ::3, :] = 160
        elif label_name == 'Snow':
            # White glare
            img_array.fill(245)
        elif label_name == 'Night':
            # Dark navy/black
            img_array.fill(25)
            
        img = Image.fromarray(img_array)
        
        if self.transform:
            img = self.transform(img)
            
        return img, label_idx

def run_classifier_training(data_dir, epochs, batch_size, lr):
    """Runs weather classifier training."""
    print("=" * 65)
    print("        OMNIDETECT - WEATHER CLASSIFIER TRAINING PIPELINE")
    print("=" * 65)
    print(f"Epochs: {epochs}")
    print(f"Batch Size: {batch_size}")
    print(f"Learning Rate: {lr}")
    print("Device: CPU (AMD Ryzen CPU Optimization Enabled)")
    print("=" * 65)

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"[+] Active runtime device: {device}")

    # Set up transformations
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                             std=[0.229, 0.224, 0.225])
    ])

    # Resolve Dataset
    is_mock = True
    if data_dir and os.path.exists(data_dir):
        from torchvision.datasets import ImageFolder
        try:
            print(f"[+] Loading real datasets from {data_dir}...")
            train_dataset = ImageFolder(root=os.path.join(data_dir, 'train'), transform=transform)
            val_dataset = ImageFolder(root=os.path.join(data_dir, 'val'), transform=transform)
            is_mock = False
            print(f"[+] Real dataset loaded. Classes found: {train_dataset.classes}")
        except Exception as e:
            print(f"[-] Failed loading subfolders. Falling back to mock dataset execution: {e}")
            
    if is_mock:
        print("[!] Dataset folder missing/invalid. Generating synthetic dataset...")
        train_dataset = MockWeatherDataset(size=200, transform=transform)
        val_dataset = MockWeatherDataset(size=50, transform=transform)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)

    # Initialize network
    model = WeatherClassifierNet(num_classes=len(WEATHER_CLASSES)).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=lr)

    # Training Loop
    best_acc = 0.0
    save_dir = os.path.join('runs', 'classify')
    os.makedirs(save_dir, exist_ok=True)
    weights_path = os.path.join(save_dir, 'weather_classifier.pt')

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        correct_train = 0
        total_train = 0
        
        for inputs, labels in train_loader:
            inputs, labels = inputs.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            running_loss += loss.item() * inputs.size(0)
            _, predicted = torch.max(outputs, 1)
            total_train += labels.size(0)
            correct_train += (predicted == labels).sum().item()
            
        epoch_loss = running_loss / len(train_loader.dataset)
        epoch_acc = (correct_train / total_train) * 100
        
        # Validation split
        model.eval()
        correct_val = 0
        total_val = 0
        with torch.no_grad():
            for inputs, labels in val_loader:
                inputs, labels = inputs.to(device), labels.to(device)
                outputs = model(inputs)
                _, predicted = torch.max(outputs, 1)
                total_val += labels.size(0)
                correct_val += (predicted == labels).sum().item()
                
        val_acc = (correct_val / total_val) * 100
        
        print(f"Epoch {epoch+1}/{epochs} | Train Loss: {epoch_loss:.4f} | Train Acc: {epoch_acc:.2f}% | Val Acc: {val_acc:.2f}%")
        
        # Save model
        if val_acc >= best_acc:
            best_acc = val_acc
            torch.save(model.state_dict(), weights_path)
            
    print("\n" + "=" * 65)
    print("            TRAINING COMPLETE. CLASSIFIER MODEL SAVED.")
    print("=" * 65)
    print(f"Target weights path: {weights_path}")
    print(f"Best Validation Accuracy achieved: {best_acc:.2f}%")
    print("=" * 65 + "\n")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Train Weather Classifier Model")
    parser.add_argument('--data_dir', type=str, default='datasets/weather_classifier',
                        help="Path to weather dataset (containing train/val subdirectories)")
    parser.add_argument('--epochs', type=int, default=10, help="Number of training epochs")
    parser.add_argument('--batch', type=int, default=16, help="Training batch size")
    parser.add_argument('--lr', type=float, default=0.001, help="Adam optimizer learning rate")
    
    args = parser.parse_args()
    run_classifier_training(
        data_dir=args.data_dir,
        epochs=args.epochs,
        batch_size=args.batch,
        lr=args.lr
    )
