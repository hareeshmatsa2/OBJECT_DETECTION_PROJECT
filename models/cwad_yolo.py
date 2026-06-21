import torch
import torch.nn as nn
import torch.nn.functional as F

class ChannelAttention(nn.Module):
    """CBAM Channel Attention Module."""
    def __init__(self, channels, reduction=16):
        super(ChannelAttention, self).__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.max_pool = nn.AdaptiveMaxPool2d(1)
        
        # Shared MLP
        self.mlp = nn.Sequential(
            nn.Linear(channels, channels // reduction, bias=False),
            nn.ReLU(inplace=True),
            nn.Linear(channels // reduction, channels, bias=False)
        )
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        b, c, _, _ = x.size()
        avg_out = self.mlp(self.avg_pool(x).view(b, c)).view(b, c, 1, 1)
        max_out = self.mlp(self.max_pool(x).view(b, c)).view(b, c, 1, 1)
        return self.sigmoid(avg_out + max_out)

class SpatialAttention(nn.Module):
    """CBAM Spatial Attention Module."""
    def __init__(self, kernel_size=7):
        super(SpatialAttention, self).__init__()
        assert kernel_size in (3, 7), 'kernel size must be 3 or 7'
        padding = 3 if kernel_size == 7 else 1
        self.conv = nn.Conv2d(2, 1, kernel_size, padding=padding, bias=False)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        x_cat = torch.cat([avg_out, max_out], dim=1)
        return self.sigmoid(self.conv(x_cat))

class CBAM(nn.Module):
    """
    Convolutional Block Attention Module (CBAM)
    Integrates channel and spatial attention mechanisms.
    """
    def __init__(self, channels, reduction=16, kernel_size=7):
        super(CBAM, self).__init__()
        self.channel_attention = ChannelAttention(channels, reduction)
        self.spatial_attention = SpatialAttention(kernel_size)

    def forward(self, x):
        out = x * self.channel_attention(x)
        out = out * self.spatial_attention(out)
        return out

class LightSDI(nn.Module):
    """
    Lightweight Spatial-Depth Interaction (LightSDI) Module for Feature Fusion.
    Integrates spatial and depth-wise interaction to fuse features with minimal computation.
    """
    def __init__(self, c1, c2):
        """
        c1: list of input channels [channels_shallow, channels_deep]
        c2: output channels
        """
        super(LightSDI, self).__init__()
        self.conv_shallow = nn.Conv2d(c1[0], c2, 1, bias=False)
        self.conv_deep = nn.Conv2d(c1[1], c2, 1, bias=False)
        
        # Spatial Depth interaction: Depth-wise convolution on deep features
        self.dw_conv = nn.Conv2d(c2, c2, kernel_size=3, padding=1, groups=c2, bias=False)
        self.pw_conv = nn.Conv2d(c2, c2, kernel_size=1, bias=False)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x_shallow, x_deep):
        # Project channels
        x_shallow_proj = self.conv_shallow(x_shallow)
        
        # Upsample deep features if resolutions differ
        if x_deep.shape[2:] != x_shallow.shape[2:]:
            x_deep_up = F.interpolate(x_deep, size=x_shallow.shape[2:], mode='bilinear', align_corners=False)
        else:
            x_deep_up = x_deep
            
        x_deep_proj = self.conv_deep(x_deep_up)
        
        # Interaction: Shallow features modulated by the depth-wise processed deep features
        interaction = x_shallow_proj * self.sigmoid(self.dw_conv(x_deep_proj))
        
        # Residual merge
        fused = interaction + x_deep_proj
        return self.pw_conv(fused)

class DK_SCDown(nn.Module):
    """
    Dilated Kernel Spatial-Channel Downsampling (DK_SCDown) Module.
    Combines multi-scale dilation paths with channel splitting to preserve spatial context
    during feature downsampling without extra parameter growth.
    """
    def __init__(self, c1, c2, k=3, s=2):
        """
        c1: input channels
        c2: output channels
        k: kernel size
        s: stride
        """
        super(DK_SCDown, self).__init__()
        self.c_split = c1 // 2
        
        # Path 1: Standard downsampling
        self.path1 = nn.Conv2d(self.c_split, c2 // 2, kernel_size=k, stride=s, padding=k//2, bias=False)
        
        # Path 2: Dilated convolutions for wide receptive field
        # Stride 2 with dilation=2 requires padding=2 to keep exact output dimension matching path 1
        self.path2 = nn.Conv2d(self.c_split, c2 // 2, kernel_size=k, stride=s, padding=2, dilation=2, bias=False)
        
        # Cross-channel fusion
        self.fuse = nn.Conv2d(c2, c2, kernel_size=1, bias=False)
        self.bn = nn.BatchNorm2d(c2)
        self.act = nn.SiLU(inplace=True)

    def forward(self, x):
        # Channel split
        x1, x2 = torch.split(x, [self.c_split, x.size(1) - self.c_split], dim=1)
        
        # Parallel convolutions
        out1 = self.path1(x1)
        out2 = self.path2(x2)
        
        # Recombine, fuse channels and activate
        out = torch.cat([out1, out2], dim=1)
        return self.act(self.bn(self.fuse(out)))
