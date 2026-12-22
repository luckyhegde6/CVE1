# CNN architecture comparison

## Learning objective
CNN families make different trade-offs among receptive field, parameter count, memory and compute. Choose an architecture using data and deployment constraints, not leaderboard rank alone.

## LeNet and early CNNs
LeNet established convolution, nonlinear activation, pooling and dense prediction for digit recognition. It is compact and useful for learning spatial feature extraction.

## AlexNet and VGG
AlexNet demonstrated deeper CNNs and GPU training at scale. VGG uses repeated 3×3 convolutions but has substantial parameter and compute costs.

## ResNet
Residual blocks add a learned residual F(x) to an identity shortcut x, improving gradient flow and enabling deeper networks.

## EfficientNet and MobileNet
EfficientNet scales depth, width and resolution together. MobileNet uses depthwise separable convolutions to reduce compute for constrained inference.

## Fair comparison
Use identical splits, resolution, augmentation and evaluation protocol. Report parameters, MACs, peak memory, latency, throughput and task metrics.

## Mathematical foundation
`Residual: y = F(x,W) + x`

## Implementation sketch
```python
model = torchvision.models.resnet18(weights='DEFAULT')
model.fc = torch.nn.Linear(model.fc.in_features, num_classes)
```

## Worked sample data
See [`../assets/samples/cnn-architecture-tradeoffs.csv`](../assets/samples/cnn-architecture-tradeoffs.csv) — Approximate published-model complexity reference values for discussing trade-offs; not a target-device benchmark. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Preprocessing, pretrained weights and classifier heads differ. FLOPs do not equal latency; memory traffic and kernel efficiency matter. Verify GTX 1650 VRAM and driver support before choosing batch size.

## Exercise
Fine-tune MobileNetV3-Small and ResNet18 on the same dataset; compare macro-F1, peak memory and batch-1 latency.

## Validation checklist
- [ ] Freeze the dataset split and evaluation protocol.
- [ ] Record architecture, weights, preprocessing and versions.
- [ ] Measure task metrics, latency and peak memory on target hardware.
- [ ] Inspect class-wise and difficult-case errors.
