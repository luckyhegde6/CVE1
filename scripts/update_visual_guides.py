"""Add verified walkthrough links and sample evidence to visual explainer pages."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPLAINERS = ROOT / "site" / "visual-explainers"

GUIDES = (
    (
        "histogram-equalization-clahe.html",
        "project-01",
        "low-light-synthetic.png",
        "project-01-walkthrough.png",
        "Project 01 — Low-light image enhancement",
    ),
    (
        "contours-connected-components.html",
        "project-02",
        "part-inspection-input.png",
        "project-02-walkthrough.png",
        "Project 02 — Part counting and shape inspection",
    ),
    (
        "camera-calibration-distortion.html",
        "project-03",
        "document-perspective.png",
        "project-03-walkthrough.png",
        "Project 03 — Camera calibration and document rectification",
    ),
    (
        "optical-flow-motion-estimation.html",
        "project-04",
        "motion-frame.png",
        "project-04-walkthrough.png",
        "Project 04 — Optical flow for traffic/video",
    ),
    (
        "stereo-vision-depth-estimation.html",
        "project-05",
        "stereo-left.png",
        "project-05-walkthrough.png",
        "Project 05 — Stereo depth and obstacle distance",
    ),
    (
        "multi-object-tracking.html",
        "project-09",
        "tracking-overlay.png",
        "project-09-walkthrough.png",
        "Project 09 — Multi-object tracking",
    ),
    (
        "slam-3d-reconstruction.html",
        "project-10",
        "vo-map.png",
        "project-10-walkthrough.png",
        "Project 10 — Visual odometry and sparse mapping",
    ),
)

MARKER = "Verified walkthrough and sample evidence"


def update_guides() -> list[Path]:
    """Insert or refresh the verified-walkthrough panel in each guide."""
    changed: list[Path] = []
    for page, anchor, sample, screenshot, title in GUIDES:
        path = EXPLAINERS / page
        text = path.read_text(encoding="utf-8")
        panel = (
            f'<section class="panel"><h2>{MARKER}</h2>'
            f'<p>Run the deterministic sample for <b>{title}</b>, compare your '
            f'output with the recorded metrics, and follow the browser-verified '
            f'walkthrough: <a href="../project-walkthroughs.html#{anchor}">'
            f'Open the {title} walkthrough →</a>.</p>'
            f'<div class="samples">'
            f'<figure><img src="../assets/samples/{sample}" alt="Sample input for '
            f'{title}"><figcaption>Committed sample file</figcaption></figure>'
            f'<figure><img src="../assets/screenshots/{screenshot}" alt="Verified '
            f'browser screenshot for {title}"><figcaption>Verified Pages '
            f'walkthrough (Playwright)</figcaption></figure></div></section>'
        )
        if MARKER in text:
            start = text.index('<section class="panel"><h2>' + MARKER)
            end = text.index("</section>", start) + len("</section>")
            text = text[:start] + panel + text[end:]
        else:
            marker = '<div class="navlinks">'
            if marker not in text:
                raise ValueError(f"Missing navlinks in {path}")
            text = text.replace(marker, panel + marker, 1)
        path.write_text(text, encoding="utf-8")
        changed.append(path)
    return changed


def main() -> int:
    """Update visual explainer pages and report the count."""
    changed = update_guides()
    print(f"Updated {len(changed)} visual guides")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
