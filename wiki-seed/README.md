# CVExp1 Wiki seed

This directory contains the version-controlled Markdown source for the CVExp1 knowledge base. The GitHub Pages portal is the public orientation layer; these pages hold the detailed learning notes, engineering playbooks and session references.

## Current publication state

The source pages are maintained in this repository and are directly browsable below. The separate `luckyhegde6/CVE1.wiki` repository was not found when checked, so the GitHub Wiki has not yet been initialized or published. Do not treat these source files as proof that the live Wiki is available.

To publish them as the actual GitHub Wiki after enabling/initializing it in GitHub:

```powershell
git clone https://github.com/luckyhegde6/CVE1.wiki.git CVE1.wiki
Copy-Item .\wiki-seed\*.md .\CVE1.wiki\ -Force
Set-Location .\CVE1.wiki
git add .
git commit -m "docs: initialize CVExp1 learning wiki"
git push origin HEAD
```

If the clone URL is unavailable, create the first page from the repository's **Wiki** tab, then retry. Check the Wiki repository's default branch before pushing.

## Page map

- [Home](Home.md)
- [Learning Roadmap](Learning-Roadmap.md)
- [Getting Started Resources](Getting-Started-Resources.md)
- [Visual Explainers](Visual-Explainers.md)
- [GUI Playground](GUI-Playground.md)
- [Environment Setup](Environment-Setup.md)
- [CV Fundamentals](CV-Fundamentals.md)
- [Classical Computer Vision](Classical-Computer-Vision.md)
- [Deep Learning](Deep-Learning.md)
- [Detection and Segmentation](Detection-and-Segmentation.md)
- [Video and Advanced Vision](Video-and-Advanced-Vision.md)
- [Production and MLOps](Production-and-MLOps.md)
- [Practical Projects](Practical-Projects.md)
- [Experiment Notebook](Experiment-Notebook.md)
- [Engineering Standards](Engineering-Standards.md)
- [Troubleshooting](Troubleshooting.md)
- [Session Handoff](Session-Handoff.md)

## Related destinations

- [Main repository README](../README.md)
- [Technical documentation](../docs/)
- [Public learning portal](https://luckyhegde6.github.io/CVE1/)
- [Visual explainers](https://luckyhegde6.github.io/CVE1/visual-explainers/)

Keep technical source docs under `docs/`; use this knowledge base for navigable learning notes and living explanations. Update both deliberately when a decision or lesson becomes stable.
