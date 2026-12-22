# Deep Learning for Computer Vision

## Foundations
Represent batches as tensors; understand shape, dtype, device, autograd graph and memory. A training step is forward pass → loss → backward pass → optimizer update. Separate train, validation and test data.

## Architectures
- CNNs: local receptive fields, weight sharing and hierarchical feature maps.
- LeNet/AlexNet/VGG: historical progression in depth and scale.
- ResNet: residual connections ease optimization of deeper networks.
- EfficientNet/MobileNet: efficiency-oriented scaling and depthwise separable convolutions.
- Vision Transformers: patch embeddings and self-attention over image tokens.

## Training workflow
1. Define labels and leakage-safe splits.
2. Establish a simple baseline.
3. Choose preprocessing and augmentation.
4. Train with a reproducible config and seed.
5. Monitor training/validation curves.
6. Tune only on validation data.
7. Evaluate once on the held-out test set.
8. Save weights, class mapping, config and environment metadata.

## Metrics and diagnostics
Accuracy can hide class imbalance. Use per-class precision/recall/F1, confusion matrix and calibration when relevant. Inspect misclassified examples and data quality. Track throughput, latency and peak memory in addition to quality.

## Failure modes
Data leakage, label noise, class imbalance, overfitting, distribution shift, inappropriate augmentations, unstable learning rates and non-reproducible preprocessing.
## Visual walkthrough
- [CNN feature hierarchy](https://luckyhegde6.github.io/CVE1/visual-explainers/cnn-feature-hierarchy.html)

Use the tensor-shape example to verify channel and spatial dimensions. Keep train/validation/test splits separate and record input resolution, batch size, seed and peak memory.
