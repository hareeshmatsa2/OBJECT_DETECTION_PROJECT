import torch
import torch.nn as nn

class WiseIoULoss(nn.Module):
    """
    Wise-IoU v2 Bounding Box Regression Loss Function.
    Applies dynamic non-monotonic focusing coefficient beta to allocate weights 
    based on bounding box anchor outliers.
    """
    def __init__(self, version=2, l_mean=0.6, delta=2.5, alpha=1.8):
        super(WiseIoULoss, self).__init__()
        self.version = version
        self.l_mean = l_mean  # Running average of batch IoU values
        self.delta = delta
        self.alpha = alpha

    def forward(self, pred_boxes, gt_boxes):
        """
        Args:
            pred_boxes: Tensor of shape (N, 4) in [x1, y1, x2, y2] format
            gt_boxes: Tensor of shape (N, 4) in [x1, y1, x2, y2] format
        """
        # Calculate overlap coordinates
        x1 = torch.max(pred_boxes[:, 0], gt_boxes[:, 0])
        y1 = torch.max(pred_boxes[:, 1], gt_boxes[:, 1])
        x2 = torch.min(pred_boxes[:, 2], gt_boxes[:, 2])
        y2 = torch.min(pred_boxes[:, 3], gt_boxes[:, 3])

        # Intersection area
        intersection = torch.clamp(x2 - x1, min=0) * torch.clamp(y2 - y1, min=0)
        
        # Predictions & target area
        pred_area = (pred_boxes[:, 2] - pred_boxes[:, 0]) * (pred_boxes[:, 3] - pred_boxes[:, 1])
        gt_area = (gt_boxes[:, 2] - gt_boxes[:, 0]) * (gt_boxes[:, 3] - gt_boxes[:, 1])
        union = pred_area + gt_area - intersection + 1e-7
        
        iou = intersection / union
        
        # WIoU v1 logic: distance factor based on enclosing box diagonal
        x1_en = torch.min(pred_boxes[:, 0], gt_boxes[:, 0])
        y1_en = torch.min(pred_boxes[:, 1], gt_boxes[:, 1])
        x2_en = torch.max(pred_boxes[:, 2], gt_boxes[:, 2])
        y2_en = torch.max(pred_boxes[:, 3], gt_boxes[:, 3])
        
        cw = x2_en - x1_en
        ch = y2_en - y1_en
        c2 = cw**2 + ch**2 + 1e-7  # smallest enclosing box diagonal squared
        
        # Distance between centers
        pred_cx = (pred_boxes[:, 0] + pred_boxes[:, 2]) / 2
        pred_cy = (pred_boxes[:, 1] + pred_boxes[:, 3]) / 2
        gt_cx = (gt_boxes[:, 0] + gt_boxes[:, 2]) / 2
        gt_cy = (gt_boxes[:, 1] + gt_boxes[:, 3]) / 2
        
        rho2 = (pred_cx - gt_cx)**2 + (pred_cy - gt_cy)**2
        
        # Distance modulation factor (R_WIoU)
        r_wiou = torch.exp(rho2 / c2)
        l_wiou_v1 = r_wiou * (1.0 - iou)
        
        if self.version == 2:
            # WIoU v2: Non-monotonic dynamic focusing coefficient
            # Beta represents outlier degree of bounding box IoU
            beta = (1.0 - iou.detach()) / (self.l_mean + 1e-7)
            # Scaling coefficient r
            r = beta / (self.delta * (self.alpha ** (beta - self.delta)))
            loss = r * l_wiou_v1
            
            # Dynamically update running average of IoU
            with torch.no_grad():
                self.l_mean = 0.99 * self.l_mean + 0.01 * float(iou.mean().item())
        else:
            loss = l_wiou_v1
            
        return loss.mean()
