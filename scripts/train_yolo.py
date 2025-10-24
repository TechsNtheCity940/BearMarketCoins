#!/usr/bin/env python3
"""
Script to train YOLOv8 model on coin detection dataset.
"""
import argparse
from pathlib import Path
from ultralytics import YOLO

def train_model(data_yaml: str, epochs: int = 100, imgsz: int = 640, batch: int = 16):
    """Train YOLOv8 model on custom dataset."""
    # Load a model
    model = YOLO('yolov8n.pt')  # load pretrained on COCO

    # Train the model
    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        patience=20,  # Early stopping patience
        device='auto'  # Use GPU if available
    )
    
    return results

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=str, required=True, help='Path to data.yaml')
    parser.add_argument('--epochs', type=int, default=100, help='Number of epochs')
    parser.add_argument('--imgsz', type=int, default=640, help='Image size')
    parser.add_argument('--batch', type=int, default=16, help='Batch size')
    args = parser.parse_args()

    train_model(args.data, args.epochs, args.imgsz, args.batch)

if __name__ == '__main__':
    main()