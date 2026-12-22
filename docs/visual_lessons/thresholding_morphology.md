# Thresholding and morphology

## Thresholding
For a grayscale image \(I\), a binary threshold at \(T\) is \(M(x,y)=255\) if \(I(x,y)>T\), otherwise 0. Global thresholds are simple but assume a reasonably separable intensity distribution.

Adaptive thresholding estimates a local threshold around each pixel and is useful when illumination varies spatially. Otsu selects a threshold by maximizing between-class variance for a bimodal-ish histogram; it is not a guarantee for every image.

## Morphology
Given a binary set \(A\) and structuring element \(B\):
- Erosion \(A\ominus B\) removes boundary pixels and shrinks foreground.
- Dilation \(A\oplus B\) expands foreground.
- Opening \((A\ominus B)\oplus B\) removes small foreground objects.
- Closing \((A\oplus B)\ominus B\) fills small holes/gaps.

## Workflow
Grayscale → threshold → inspect histogram/mask → choose structuring element → morphology → connected components/contours → validate object geometry.

## Sample
[4×5 grayscale patch](../assets/samples/threshold-input.csv). Work through the threshold decision by hand, then compare with OpenCV.

```python
_, mask = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
clean = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
```

## Pitfalls
Kernel size and shape are part of the algorithm configuration. Large kernels can delete thin objects, merge neighbors or change measured area. Record the operation order, iterations and border handling.

## Visual lesson
[Thresholding and morphology](../../site/visual-explainers/thresholding-morphology.html).