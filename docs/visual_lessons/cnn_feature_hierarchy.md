# CNN feature hierarchy

## Tensor shape
A typical image batch is \(N\times C\times H\times W\): batch, channels, height and width. Check normalization, channel order, dtype and device before inference or training.

## Convolution shape
\(H_{out}=\lfloor(H+2P-D(K-1)-1)/S+1\rfloor\). Width uses the same expression. K is kernel size, P padding, D dilation and S stride.

## Forward and training sequence
Input tensor → convolution → activation → pooling/stride → deeper blocks → task head → loss. During training: forward → loss → zero gradients → backward → optimizer step. Validation runs without parameter updates.

## Tiny PyTorch shape sample
```python
block = nn.Sequential(
    nn.Conv2d(3, 16, kernel_size=3, padding=1),
    nn.ReLU(),
    nn.MaxPool2d(2),
)
y = block(torch.randn(1, 3, 64, 64))
assert tuple(y.shape) == (1, 16, 32, 32)
```

## Sample
The [tensor shape trace](../assets/samples/cnn-tensor-shapes.csv) records the dimensions before and after a stride-2 pooling operation.

## Engineering practice
Start with a small baseline, freeze the data split, record seed and config, monitor train/validation curves and inspect class-wise errors. On a GTX 1650, measure free VRAM before selecting batch size, input resolution and model size.

## Visual lesson
[CNN feature hierarchy](../../site/visual-explainers/cnn-feature-hierarchy.html).