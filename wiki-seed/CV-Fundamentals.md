# Computer Vision Fundamentals

## Image representation
An image is a sampled signal. A grayscale image is commonly represented as an array H×W; a color image as H×W×C. Always inspect shape, dtype, value range, channel order and memory layout before processing.

## Core topics
- Sampling, quantization, bit depth and dynamic range.
- RGB, BGR, HSV, Lab, grayscale and color constancy.
- Histograms, normalization, contrast and gamma.
- Convolution/correlation, kernels and separability.
- Gaussian, median and bilateral filtering; sharpening.
- Gradients, Sobel, Scharr, Laplacian and Canny.
- Global/adaptive thresholding and Otsu.
- Erosion, dilation, opening, closing and connected components.
- Coordinate systems, affine transforms, homography and interpolation.

## Mathematical anchors
A discrete convolution can be written as (g(x,y)=\sum_i\sum_j f(x-i,y-j)k(i,j)). In practice, libraries may implement correlation (kernel not flipped), so verify conventions. Derivatives estimate local intensity change; gradients point toward strongest increase.

## Practice
1. Create synthetic arrays to test shape, dtype and boundary behavior.
2. Implement a small convolution using NumPy loops.
3. Compare with OpenCV using identical border modes.
4. Visualize original, filtered image and absolute difference.
5. Measure runtime on several resolutions.

## Failure modes
Incorrect RGB/BGR interpretation, uint8 overflow, border artifacts, aliasing during resize, thresholds that fail under illumination changes, and morphology that removes thin structures.
## Visual walkthroughs and samples
- [Image representation](https://luckyhegde6.github.io/CVE1/visual-explainers/image-representation.html)
- [Convolution and filtering](https://luckyhegde6.github.io/CVE1/visual-explainers/convolution.html)
- [Gradients and Canny](https://luckyhegde6.github.io/CVE1/visual-explainers/edge-detection.html)
- [Color spaces and segmentation](https://luckyhegde6.github.io/CVE1/visual-explainers/color-spaces.html)
- [Thresholding and morphology](https://luckyhegde6.github.io/CVE1/visual-explainers/thresholding-morphology.html)

Use the small [grayscale matrix](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/grayscale-patch.csv) and [threshold matrix](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/threshold-input.csv) to hand-check pixel operations before running OpenCV.
