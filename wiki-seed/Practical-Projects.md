# Practical Projects

## Active implementation
1. **[Project 01 — Low-light image enhancement](../docs/projects/01_low_light_image_enhancement.md)** — global histogram equalization and CLAHE on luminance; verified with a deterministic synthetic fixture (EXP-001).

## Verified walkthroughs
Projects 01, 02, 03, 04, 05, 09 and 10 now have committed sample files, runnable commands, recorded metrics, and Playwright browser screenshots with step-by-step explanations in [Project Walkthroughs](Project-Walkthroughs) and on [GitHub Pages](https://luckyhegde6.github.io/CVE1/project-walkthroughs.html). Projects 06–08 remain pending on PyTorch/Ultralytics, licensed datasets, and GPU validation.

## Beginner
2. Image playground — image IO, metadata, channels and histograms.
3. Color detector — HSV, masks, morphology and connected components.
4. Document scanner — contours, corner ordering and perspective warp.
5. Edge workbench — gradients, Canny and parameter studies.
6. Image similarity search — descriptors or embeddings and retrieval metrics.

## Intermediate
7. Real-time object detection — video IO, inference, latency and FPS.
8. OCR/document understanding — text detection, recognition and layout.
9. People counter — detection, tracking, line crossing and event logic.
10. Multi-object tracking — association, ID switches and tracking metrics.
11. Pose/hand estimation — keypoints, temporal smoothing and visualization.

## Advanced
12. Video analytics — temporal events and robust pipeline design.
13. Visual odometry / SLAM — camera geometry, tracking and trajectory evaluation.
14. 3D reconstruction — depth, point clouds and multi-view geometry.
15. Defect detection — anomaly detection and industrial evaluation.
16. Edge AI — export, optimize and deploy under hardware constraints.

## Ordered milestone sequence
The current engineering queue is tracked in [TODO.md](../TODO.md): low-light enhancement, industrial part inspection, document scanning/calibration, optical flow, stereo depth, CNN comparison, YOLO detection, segmentation, multi-object tracking, and SLAM/3D reconstruction. Complete each milestone's implementation, tests, documentation, experiment evidence and review before starting the next.

## Required deliverables
Each project needs requirements, architecture, design decisions, failure modes, implementation plan, tests, evaluation, setup instructions, limitations and a short demo. Choose datasets with documented licenses and avoid leaking evaluation data into training.
