#!/usr/bin/env python3
"""
Simple classifier training script using torchvision + resnet18.
Expects data directory in ImageFolder structure:
  data/classifier_dataset/train/class_0/...
  data/classifier_dataset/val/class_0/...

Usage:
  python scripts/train_classifier.py --data data/classifier_dataset --epochs 10 --out runs/classifier
"""
import argparse
from pathlib import Path
import torch
from torch import nn, optim
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader


def train(data_dir: str, epochs: int = 10, batch: int = 32, lr: float = 1e-3, out_dir: str = 'runs/classifier'):
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"Training classifier on device: {device}")

    data_dir = Path(data_dir)
    train_dir = data_dir / 'train'
    val_dir = data_dir / 'val'

    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    train_ds = datasets.ImageFolder(train_dir, transform=transform)
    val_ds = datasets.ImageFolder(val_dir, transform=transform)

    train_loader = DataLoader(train_ds, batch_size=batch, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_ds, batch_size=batch, shuffle=False, num_workers=4)

    num_classes = len(train_ds.classes)
    model = models.resnet18(pretrained=True)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=lr)

    best_acc = 0.0
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for epoch in range(epochs):
        model.train()
        running = 0.0
        total = 0
        for images, labels in train_loader:
            images = images.to(device)
            labels = labels.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            running += loss.item() * images.size(0)
            total += images.size(0)
        train_loss = running / total if total > 0 else 0.0

        # Validation
        model.eval()
        correct = 0
        total = 0
        with torch.no_grad():
            for images, labels in val_loader:
                images = images.to(device)
                labels = labels.to(device)
                outputs = model(images)
                _, preds = torch.max(outputs, 1)
                correct += (preds == labels).sum().item()
                total += labels.size(0)
        acc = correct / total if total > 0 else 0.0
        print(f"Epoch {epoch+1}/{epochs} - train_loss: {train_loss:.4f} - val_acc: {acc:.4f}")

        if acc > best_acc:
            best_acc = acc
            torch.save(model.state_dict(), out_dir / 'best_classifier.pt')

    print(f"Best val acc: {best_acc:.4f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True, help='Classifier dataset root (with train/val)')
    parser.add_argument('--epochs', type=int, default=10)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--lr', type=float, default=1e-3)
    parser.add_argument('--out', type=str, default='runs/classifier')
    args = parser.parse_args()
    train(args.data, args.epochs, args.batch, args.lr, args.out)

if __name__ == '__main__':
    main()