---
name: thesis-figure-composer
description: Group existing research plots, microscopy images and PowerPoint panels into traceable, editable thesis figures. Use for 论文拼图、组图、拆分答辩 PPT、实验章节图序 and layout checks, especially in materials and battery research. For prose alone or analysis of raw signals, use a writing or analysis workflow.
---

# Thesis Figure Composer

Work in the user's language. Follow their chapter structure, target width, output format and requested degree of editing. For a plan, deliver a panel map. For a finished deck, use available presentation tools to build and render a new PPTX. If only a plan or structural check was possible, identify that limit.

## Establish the source

1. Inspect the current files, slide renders, legends and notes. Keep originals unchanged. Use [inventory.py](scripts/inventory.py) for a searchable index when useful. From the skill directory, run `python -B scripts/inventory.py input.pptx work --pages 2-5,8 --extract`. Use a new output directory. Omit the page filter for all slides and extraction for an index only.
2. Map each candidate to its file, presentation-order page, group path, object ID and attached labels. Record sample, treatment, measurement, state, units and evidence type. Separate measured, fitted, constrained, simulated, schematic and literature panels. Resolve conflicting labels from the sources or ask a focused question when a choice depends on it.
3. Compare visual content and underlying data. A crop may repeat the full view intentionally. Byte-identical media can also have different crops. Keep the clearest version with intact annotations. Retain a derivative panel only when it answers a distinct question.

## Compose by comparison

- Give each figure a short working title that states its comparison. Use [layout patterns](references/patterns.md) for paired conditions, time series, wide plots, microscopy and battery examples. Keep matched controls together. If a requested count exceeds the evidence, report the gap. Add labeled, editable placeholders only on request and count these separately.
- For a figure deck, default to one figure per slide. Keep titles, long captions and provenance in notes or a separate index. Include tables when requested, with independent numbering and editable cells. Preserve reported units, precision and rounding.
- Keep source aspect ratios, axes, color bars, legends, scale bars and vector objects. Group each image with its own arrows, scale line and text before resizing. Check endpoints after moving. Use one editable outer group per figure when supported. Keep chart data intact. Use slide screenshots for review.
- Restart panel letters for each figure. Avoid doubling embedded labels. Replace one only when it can be isolated without covering evidence. Keep consistent reading order where labels allow. Record each final letter and its source in the notes.

## Verify the result

Run `python -B scripts/audit.py figures.pptx --source input.pptx --expect 3 --width 14` with the actual total slide count and outer object width in cm, or omit unknown options. Inspect every ERROR and REVIEW. A hash match confirms byte identity only. The index uses 96 units per inch before rotation. Master layouts, flips, rotated groups, linked objects and cropping need visual checks.

Reopen and render all pages, check for missing or repeated panels against the map, then view at final print width. Verify tick readability, units, legends, panel letters, line widths, scale bars and sample order. Report figure and table counts separately, sources, remaining ambiguities and which checks actually ran. Keep unpublished material, notes and extracted media local unless the user authorizes sharing.
