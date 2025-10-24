#!/usr/bin/env python3
"""
Script to train YOLOv8 model on coin detection dataset.
Automatically uses GPU if available, falls back to CPU if not.
"""
import argparse
import torch
from pathlib import Path
from ultralytics import YOLO
import math

def train_model(data_yaml: str, epochs: int = 100, imgsz: int = 640, batch: int = 16):
    """Train YOLOv8 model on custom dataset."""
    # Determine device
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    print(f"Training on device: {device}")
    
    if device == 'cpu':
        print("No GPU detected - training may be slow!")
        # Reduce batch size for CPU training
        batch = min(batch, 16)
    else:
        try:
            gpu_name = torch.cuda.get_device_name(0)
        except Exception:
            gpu_name = 'Unknown GPU'
        print(f"GPU detected: {gpu_name}")

        # Attempt a simple heuristic to set batch size based on total GPU memory
        try:
            props = torch.cuda.get_device_properties(0)
            total_mem_gb = props.total_memory / (1024 ** 3)
            print(f"GPU total memory: {total_mem_gb:.2f} GB")
            # Heuristic: larger GPUs can use larger batch sizes
            if total_mem_gb >= 24:
                batch = max(batch, 64)
            elif total_mem_gb >= 12:
                batch = max(batch, 32)
            elif total_mem_gb >= 6:
                batch = max(batch, 16)
            else:
                batch = max(batch, 8)
            # Ensure batch is power-of-two like
            batch = 2 ** int(math.floor(math.log2(batch))) if batch > 0 else batch
            print(f"Auto-tuned batch size: {batch}")
        except Exception as e:
            print("Could not auto-tune batch size, using provided value. ", str(e))
    
    # Load a model
    model = YOLO('yolov8n.pt')  # load pretrained on COCO

    # Train the model
    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        patience=20,  # Early stopping patience
        device=device
    )
    
    return results

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=str, required=True, help='Path to data.yaml')
    parser.add_argument('--epochs', type=int, default=100, help='Number of epochs')
    parser.add_argument('--imgsz', type=int, default=640, help='Image size')
    parser.add_argument('--batch', type=int, default=32, help='Batch size')
    args = parser.parse_args()

    train_model(args.data, args.epochs, args.imgsz, args.batch)

if __name__ == '__main__':
    main()