# Learning Roadmap

## Stage 0 — Environment and workflow
Python 3.13, Windows 11, venv, VS Code, Git, NumPy, OpenCV, pytest, Ruff, hardware inventory and GPU validation.

**Exit criteria:** environment script output captured; tests and lint run; CPU baseline established; GPU capability recorded without assuming CUDA toolkit presence.

## Stage 1 — Image fundamentals
Pixels, arrays/tensors, shape, dtype, memory layout, coordinate systems, RGB/BGR, grayscale, histograms, bit depth, sampling and quantization.

**Exit criteria:** explain and test image loading, channel ordering, grayscale conversion, resizing and histogram behavior.

## Stage 2 — Image processing
Convolution, correlation, kernels, Gaussian/median/bilateral filtering, sharpening, gradients, Sobel, Laplacian, Canny, thresholding, morphology and contours.

**Exit criteria:** implement selected operations with NumPy; compare with OpenCV; evaluate noise sensitivity and parameter effects.

## Stage 3 — Classical CV
Harris, SIFT/ORB, descriptors, matching, ratio tests, RANSAC, homography, Hough transform, template matching and background subtraction.

**Exit criteria:** feature matching pipeline with geometric verification and documented failure cases.

## Stage 4 — Geometry and motion
Camera model, intrinsics/extrinsics, calibration, distortion, homography, epipolar geometry, stereo, optical flow, registration and visual odometry.

**Exit criteria:** calibration report and a tested geometric transform or motion-estimation experiment.

## Stage 5 — Deep learning
Tensor math, autograd, loss functions, optimizers, CNNs, ResNet, EfficientNet, MobileNet, ViTs, augmentation, transfer learning and self-supervision.

**Exit criteria:** reproducible training run, validation metrics, confusion matrix and model artifact metadata.

## Stage 6 — Detection, segmentation and tracking
Faster R-CNN, SSD, YOLO, RetinaNet, DETR, IoU, precision/recall, AP/mAP, U-Net, Mask R-CNN, DeepLab, SAM and MOT.

**Exit criteria:** evaluate on a held-out split and report quality, latency and memory.

## Stage 7 — Video and advanced vision
Video IO, temporal sampling, OCR, documents, pose, action recognition, 3D, depth, point clouds, NeRF, Gaussian splatting and VLMs.

**Exit criteria:** complete an end-to-end prototype with documented data handling and failure analysis.

## Stage 8 — Production and MLOps
ONNX, quantization, pruning, TensorRT/OpenVINO, CPU/GPU profiling, FastAPI, Docker, edge inference, monitoring and versioning.

**Exit criteria:** deploy a reproducible inference service with measured latency, throughput and resource use.

## Per-topic learning cycle

Problem and motivation → math → algorithm/pseudocode → from-scratch implementation → library implementation → sample experiment → performance and failure modes → real-world extension.