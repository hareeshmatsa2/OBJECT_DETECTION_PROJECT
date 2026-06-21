import cv2
import numpy as np
import random

def apply_artificial_fog(img, intensity=0.5):
    """
    Synthesizes localized fog by blending atmospheric light noise with a radial gradient mask.
    intensity: float between 0.0 (no fog) and 1.0 (dense fog)
    """
    if intensity <= 0:
        return img.copy()
        
    h, w = img.shape[:2]
    # Create radial gradient centered around bottom center or middle (representing horizon)
    mask = np.zeros((h, w), dtype=np.float32)
    center_x = random.randint(w // 4, 3 * w // 4)
    center_y = random.randint(h // 3, 2 * h // 3)
    radius = int(max(h, w) * (1.8 - intensity))
    
    cv2.circle(mask, (center_x, center_y), radius, 1.0, -1)
    
    # Smooth gradient edge using bilateral/gaussian filter
    blur_kernel = int(max(31, (min(h, w) // 5) | 1))
    mask = cv2.GaussianBlur(mask, (blur_kernel, blur_kernel), 0)
    
    # Invert to make fog dense in background/horizon and clear in foreground
    mask = 1.0 - mask
    mask = np.clip(mask * intensity * 0.85, 0.0, 1.0)
    
    # 3D replicate mask
    mask_3d = np.repeat(np.expand_dims(mask, 2), 3, axis=2)
    
    # Atmospheric fog color (light grey/white)
    fog_color = np.ones_like(img) * 235
    
    # Blend image
    foggy = (img * (1.0 - mask_3d) + fog_color * mask_3d).astype(np.uint8)
    return foggy

def apply_artificial_rain(img, intensity=0.5):
    """
    Overlays linear raindrop streaks matching physical motion vectors.
    intensity: float between 0.0 and 1.0
    """
    if intensity <= 0:
        return img.copy()
        
    h, w = img.shape[:2]
    rain_mask = np.zeros((h, w, 3), dtype=np.float32)
    
    # Determine rain count based on intensity
    num_drops = int(250 * intensity)
    angle = random.randint(-15, 15)  # rain slant angle
    
    for _ in range(num_drops):
        x = random.randint(0, w - 1)
        y = random.randint(0, h - 1)
        length = random.randint(15, 40)
        thickness = random.choice([1, 2])
        
        # Calculate endpoint based on angle and length
        dx = int(length * np.sin(np.radians(angle)))
        dy = int(length * np.cos(np.radians(angle)))
        
        cv2.line(rain_mask, (x, y), (np.clip(x + dx, 0, w - 1), np.clip(y + dy, 0, h - 1)), 
                 (220, 220, 220), thickness)
                 
    # Blur the rain mask to simulate motion blur of raindrops
    blur_k = random.choice([3, 5])
    rain_mask = cv2.GaussianBlur(rain_mask, (blur_k, blur_k), 0)
    
    # Blending factor
    rainy = cv2.addWeighted(img, 1.0, rain_mask.astype(np.uint8), 0.35 * intensity, 0)
    return rainy

def apply_motion_blur(img, max_kernel_size=11):
    """
    Simulates physical motion blur along horizontal or diagonal driving paths.
    """
    size = random.choice([k for k in range(3, max_kernel_size + 1, 2)])
    if size < 3:
        return img.copy()
        
    # Generate 1D horizontal or slanted line kernel
    kernel = np.zeros((size, size))
    angle = random.choice([0, 45, 90, 135])
    
    if angle == 0:  # Horizontal
        kernel[size // 2, :] = 1.0
    elif angle == 90:  # Vertical
        kernel[:, size // 2] = 1.0
    elif angle == 45:  # Diagonal
        for i in range(size):
            kernel[i, i] = 1.0
    else:  # Diagonal inverse
        for i in range(size):
            kernel[i, size - i - 1] = 1.0
            
    kernel = kernel / np.sum(kernel)
    blurred = cv2.filter2D(img, -1, kernel)
    return blurred

def add_noise_injection(img, noise_type="gaussian", level=0.02):
    """
    Injects high ISO camera sensor noise (Gaussian or Salt & Pepper).
    """
    img_float = img.astype(np.float64) / 255.0
    
    if noise_type == "gaussian":
        mean = 0
        sigma = level
        gauss = np.random.normal(mean, sigma, img.shape)
        noisy = img_float + gauss
        noisy = np.clip(noisy * 255.0, 0, 255).astype(np.uint8)
        return noisy
    elif noise_type == "s_p":
        noisy = img.copy()
        h, w = img.shape[:2]
        # Salt
        num_salt = int(h * w * level * 0.5)
        coords = [np.random.randint(0, i - 1, num_salt) for i in img.shape[:2]]
        noisy[coords[0], coords[1], :] = 255
        # Pepper
        num_pepper = int(h * w * level * 0.5)
        coords = [np.random.randint(0, i - 1, num_pepper) for i in img.shape[:2]]
        noisy[coords[0], coords[1], :] = 0
        return noisy
    return img.copy()

def apply_brightness_contrast(img, alpha=1.0, beta=0):
    """
    Adjusts brightness (beta) and contrast (alpha).
    Useful to simulate low-light / night conditions.
    """
    adjusted = cv2.convertScaleAbs(img, alpha=alpha, beta=beta)
    return adjusted

class WeatherSynthesisAugmenter:
    """
    A unified wrapper containing parameters and execution functions
    for simulating adverse environment conditions on the fly.
    """
    def __init__(self, probability=0.5):
        self.probability = probability

    def augment(self, img):
        """Randomly apply one or more environmental augmentations."""
        if random.random() > self.probability:
            return img.copy()
            
        augmented = img.copy()
        weather = random.choice(['fog', 'rain', 'blur', 'noise', 'night_sim'])
        
        if weather == 'fog':
            augmented = apply_artificial_fog(augmented, random.uniform(0.3, 0.75))
        elif weather == 'rain':
            augmented = apply_artificial_rain(augmented, random.uniform(0.4, 0.8))
        elif weather == 'blur':
            augmented = apply_motion_blur(augmented, random.choice([7, 9, 11]))
        elif weather == 'noise':
            augmented = add_noise_injection(augmented, "gaussian", random.uniform(0.01, 0.035))
        elif weather == 'night_sim':
            # Darken image and add slight noise
            augmented = apply_brightness_contrast(augmented, alpha=random.uniform(0.4, 0.75), beta=random.randint(-50, -20))
            augmented = add_noise_injection(augmented, "gaussian", random.uniform(0.01, 0.02))
            
        return augmented
