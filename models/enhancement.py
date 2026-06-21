import cv2
import numpy as np

def guided_filter(I, p, r, eps):
    """
    Fast Guided Filter implementation.
    I: guide image (1 channel, float64, 0.0 to 1.0)
    p: filtering input image (1 channel, float64, 0.0 to 1.0)
    r: filter radius
    eps: regularization parameter
    """
    mean_I = cv2.boxFilter(I, cv2.CV_64F, (r, r))
    mean_p = cv2.boxFilter(p, cv2.CV_64F, (r, r))
    mean_Ip = cv2.boxFilter(I * p, cv2.CV_64F, (r, r))
    cov_Ip = mean_Ip - mean_I * mean_p

    mean_II = cv2.boxFilter(I * I, cv2.CV_64F, (r, r))
    var_I = mean_II - mean_I * mean_I

    a = cov_Ip / (var_I + eps)
    b = mean_p - a * mean_I

    mean_a = cv2.boxFilter(a, cv2.CV_64F, (r, r))
    mean_b = cv2.boxFilter(b, cv2.CV_64F, (r, r))

    q = mean_a * I + mean_b
    return q

class DehazeEnhancer:
    """
    Fog/Haze restoration using Dark Channel Prior (DCP) and Guided Filter refinement.
    """
    def __init__(self, r=15, eps=0.001, omega=0.95, t0=0.1):
        self.r = r
        self.eps = eps
        self.omega = omega
        self.t0 = t0

    def get_dark_channel(self, img):
        """Estimate the dark channel map of the image."""
        min_channel = np.min(img, axis=2)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (self.r, self.r))
        dark = cv2.erode(min_channel, kernel)
        return dark

    def estimate_atmospheric_light(self, img, dark):
        """Estimate atmospheric light using the top 0.1% brightest pixels in the dark channel."""
        h, w = img.shape[:2]
        num_pixels = h * w
        num_search = max(int(num_pixels * 0.001), 1)
        
        # Flatten dark channel and sort indices
        dark_flat = dark.flatten()
        indices = np.argsort(dark_flat)[-num_search:]
        
        # Find corresponding brightest RGB pixel in the sorted set
        img_flat = img.reshape(-1, 3)
        A = np.max(img_flat[indices], axis=0)
        return A

    def process(self, img):
        """Apply DCP dehazing to image."""
        img_normalized = img.astype(np.float64) / 255.0
        
        dark = self.get_dark_channel(img_normalized)
        A = self.estimate_atmospheric_light(img_normalized, dark)
        
        # Normalize atmospheric light vector
        A = np.clip(A, 0.001, 1.0)
        
        # Calculate raw transmission map
        img_div_A = np.empty_like(img_normalized)
        for i in range(3):
            img_div_A[:, :, i] = img_normalized[:, :, i] / A[i]
            
        dark_div_A = self.get_dark_channel(img_div_A)
        t_raw = 1.0 - self.omega * dark_div_A
        
        # Refine transmission map using Guided Filter
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float64) / 255.0
        t_refined = guided_filter(gray, t_raw, self.r, self.eps)
        t_refined = np.clip(t_refined, self.t0, 1.0)
        
        # Recover clean scene
        dehazed = np.empty_like(img_normalized)
        for i in range(3):
            dehazed[:, :, i] = (img_normalized[:, :, i] - A[i]) / t_refined + A[i]
            
        dehazed = np.clip(dehazed * 255.0, 0, 255).astype(np.uint8)
        
        # Boost local contrast slightly
        lab = cv2.cvtColor(dehazed, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        cl = clahe.apply(l)
        dehazed = cv2.cvtColor(cv2.merge((cl, a, b)), cv2.COLOR_LAB2BGR)
        
        return dehazed

class DerainEnhancer:
    """
    Rain restoration splitting high and low-frequency components using guided filters.
    Suppresses linear high-frequency rain streaks while preserving textures.
    """
    def __init__(self, r=9, eps=0.04):
        self.r = r
        self.eps = eps

    def process(self, img):
        img_float = img.astype(np.float64) / 255.0
        
        # Get low-frequency base layer using guided filter (guided by the image itself)
        base = np.zeros_like(img_float)
        for i in range(3):
            base[:, :, i] = guided_filter(img_float[:, :, i], img_float[:, :, i], self.r, self.eps)
            
        # Detail layer containing rain streaks and high frequency details
        detail = img_float - base
        
        # Suppress rain streaks in detail layer:
        # Detect vertical/diagonal streaks using directional morph operations or bilateral-like smoothing
        detail_gray = cv2.cvtColor((detail * 255.0).clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        
        # Detect rain streak edges (usually vertical structures)
        sobel_y = cv2.Sobel(detail_gray, cv2.CV_64F, 0, 1, ksize=3)
        sobel_x = cv2.Sobel(detail_gray, cv2.CV_64F, 1, 0, ksize=3)
        
        # Compute gradient orientation and magnitude
        magnitude = np.sqrt(sobel_x**2 + sobel_y**2)
        
        # Damp high frequencies representing rain streaks (where vertical gradient is high)
        damp_mask = np.ones_like(magnitude)
        threshold = np.mean(magnitude) + np.std(magnitude)
        damp_mask[magnitude > threshold] = 0.35 # Dampen details in streak areas
        
        # Apply damping mask channel-wise
        damp_mask = cv2.GaussianBlur(damp_mask, (5, 5), 0)
        damp_mask = np.expand_dims(damp_mask, axis=2)
        
        detail_restored = detail * damp_mask
        
        # Reconstruct image
        derained = (base + detail_restored) * 255.0
        derained = np.clip(derained, 0, 255).astype(np.uint8)
        
        # Apply detail sharpening to recover edges smoothed during deraining
        gaussian = cv2.GaussianBlur(derained, (0, 0), 1.5)
        derained = cv2.addWeighted(derained, 1.4, gaussian, -0.4, 0)
        
        return derained

class LowLightEnhancer:
    """
    Retinex-inspired illumination estimation combined with LAB CLAHE.
    """
    def __init__(self, gamma=0.45, clahe_clip=3.0):
        self.gamma = gamma
        self.clahe_clip = clahe_clip

    def process(self, img):
        # 1. LAB CLAHE (boost local contrast)
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=self.clahe_clip, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        enhanced_lab = cv2.merge((cl, a, b))
        img_clahe = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
        
        # 2. Retinex illumination map estimation
        img_float = img_clahe.astype(np.float64) / 255.0
        
        # Estimation of illumination map (max value across RGB channels)
        illumination = np.max(img_float, axis=2)
        
        # Refine illumination map using Guided Filter to preserve edges
        refined_illumination = guided_filter(illumination, illumination, 15, 0.01)
        
        # Gamma correct illumination map
        refined_illumination = np.clip(refined_illumination, 0.001, 1.0)
        enhanced_illumination = np.power(refined_illumination, self.gamma)
        
        # Restore scene: J = I / T
        enhanced = np.zeros_like(img_float)
        for i in range(3):
            enhanced[:, :, i] = img_float[:, :, i] / enhanced_illumination
            
        enhanced = np.clip(enhanced * 255.0, 0, 255).astype(np.uint8)
        
        # Apply a subtle bilateral filter to suppress noise in dark regions
        enhanced = cv2.bilateralFilter(enhanced, 7, 45, 45)
        
        return enhanced

class SnowEnhancer:
    """
    Snow restoration combining glare reduction, saturation recovery, and visibility enhancement.
    """
    def __init__(self, glare_clip=1.8, saturation_boost=1.35):
        self.glare_clip = glare_clip
        self.saturation_boost = saturation_boost

    def process(self, img):
        # Snow environments suffer from excessive high light glare and low saturation.
        # We will split image channels, darken the overexposed snow glare, and boost colors.
        
        # 1. LAB CLAHE with low clip limit to avoid overexposing bright snow
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=self.glare_clip, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        
        # Suppress overexposed glare (clip pixels close to 255 slightly to recover detail)
        cl_float = cl.astype(np.float64)
        glare_mask = (cl_float > 220)
        # Pull back bright areas
        cl_float[glare_mask] = cl_float[glare_mask] - (cl_float[glare_mask] - 220) * 0.25
        cl = np.clip(cl_float, 0, 255).astype(np.uint8)
        
        enhanced_lab = cv2.merge((cl, a, b))
        img_bgr = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
        
        # 2. Boost saturation in HSV space
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        
        # Dynamic saturation boost: boost pixels that are not fully desaturated (i.e. not snow)
        s_float = s.astype(np.float64)
        s_mask = (s_float > 10) # Ignore gray snow regions, boost colorful details (cars, signs)
        s_float[s_mask] = s_float[s_mask] * self.saturation_boost
        s = np.clip(s_float, 0, 255).astype(np.uint8)
        
        restored = cv2.cvtColor(cv2.merge((h, s, v)), cv2.COLOR_HSV2BGR)
        
        # 3. Apply high-pass sharpening to cut through snow fuzziness
        gaussian = cv2.GaussianBlur(restored, (0, 0), 1.2)
        restored = cv2.addWeighted(restored, 1.35, gaussian, -0.35, 0)
        
        return restored

# Orchestrator class
class WeatherAdaptiveEnhancer:
    """
    Routes images to the correct restoration pipeline based on weather class.
    """
    def __init__(self):
        self.dehaze = DehazeEnhancer()
        self.derain = DerainEnhancer()
        self.low_light = LowLightEnhancer()
        self.snow = SnowEnhancer()

    def enhance(self, img, weather_class):
        """
        Enhance image based on weather classification.
        """
        if weather_class == 'Fog':
            return self.dehaze.process(img)
        elif weather_class == 'Rain':
            return self.derain.process(img)
        elif weather_class == 'Night':
            return self.low_light.process(img)
        elif weather_class == 'Snow':
            return self.snow.process(img)
        else: # 'Clear'
            return img.copy()
