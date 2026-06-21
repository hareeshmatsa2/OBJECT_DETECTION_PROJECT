import os
import sys
import psutil
import torch

def get_cpu_info():
    """
    Returns system diagnostic metrics for CPU execution checking.
    """
    info = {
        'physical_cores': psutil.cpu_count(logical=False),
        'logical_cores': psutil.cpu_count(logical=True),
        'cpu_percent': psutil.cpu_percent(interval=None),
        'ram_gb_total': round(psutil.virtual_memory().total / (1024**3), 2),
        'ram_gb_available': round(psutil.virtual_memory().available / (1024**3), 2),
        'cuda_available': torch.cuda.is_available()
    }
    return info

def format_latency(ms):
    """Formats ms latency into readable speed labels."""
    if ms < 5:
        return f"{ms} ms (Near-Instantaneous)"
    elif ms < 30:
        return f"{ms} ms (Real-time speed)"
    elif ms < 100:
        return f"{ms} ms (High-performance CPU speed)"
    else:
        return f"{ms} ms (Moderate CPU speed)"
