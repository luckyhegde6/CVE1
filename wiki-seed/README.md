# CVExp1 Wiki seed

This directory contains the source Markdown for the CVExp1 GitHub Wiki. GitHub Pages is the public orientation portal; the Wiki is the detailed, evolving engineering notebook.

## Publish as the actual GitHub Wiki

The repository's Wiki feature is enabled. Once the first Wiki page has been initialized, publish these pages to the separate Wiki Git repository:

```powershell
git clone https://github.com/luckyhegde6/CVE1.wiki.git CVE1.wiki
Copy-Item .\wiki-seed\*.md .\CVE1.wiki\ -Force
Set-Location .\CVE1.wiki
git add .
git commit -m "docs: initialize CVExp1 learning wiki"
git push origin master
```

If the wiki repository uses `main` rather than `master`, push to its reported default branch. The first page may need to be created in GitHub's Wiki UI before the `.wiki.git` clone URL becomes available.

## Page map

- [Home](Home.md)
- [Learning Roadmap](Learning-Roadmap.md)
- [Getting Started Resources](Getting-Started-Resources.md)
- [Visual Explainers](Visual-Explainers.md)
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

Keep source docs in the main repository under `docs/`; use the Wiki for navigable learning notes and living explanations. Update both deliberately when a decision or lesson becomes stable.