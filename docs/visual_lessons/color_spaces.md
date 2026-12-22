# Color spaces and color segmentation

## Learning outcomes
Explain channel order, compare RGB/BGR/HSV, build a mask, and identify lighting-related failure modes.

## Representation
An 8-bit RGB pixel is a tuple \((R,G,B)\), with each component in \([0,255]\). OpenCV's conventional decoded color image uses BGR ordering. A channel-order mistake changes color interpretation without changing the underlying bytes.

HSV separates hue, saturation and value. In OpenCV's 8-bit representation, hue is scaled to 0–179; saturation and value are 0–255. Hue is poorly conditioned for nearly gray pixels because saturation is small.

## Segmentation flow
1. Acquire an image and record camera/lighting conditions.
2. Convert BGR to HSV.
3. Select lower and upper bounds from representative samples.
4. Apply `inRange` to produce a binary mask.
5. Inspect mask overlays and connected components.
6. Tune against varied scenes and quantify false positives/negatives.

## Worked example
A pure red RGB sample is `(255, 0, 0)`; OpenCV BGR stores it as `(0, 0, 255)`. See [sample pixels](../assets/samples/rgb-bgr-pixels.csv).

```python
hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
lower = np.array([35, 70, 50], dtype=np.uint8)
upper = np.array([85, 255, 255], dtype=np.uint8)
mask = cv2.inRange(hsv, lower, upper)
```

## Validation
Test bright/dim scenes, shadows, highlights, white balance shifts, low saturation and red hue wrap-around. Do not report only a visually pleasing example; sample several frames and record mask precision/recall when labels are available.

## Visual lesson
[Color spaces and segmentation](../../site/visual-explainers/color-spaces.html).