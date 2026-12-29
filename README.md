# Thesis Figure Composer

Turn a research slide deck into a set of thesis figures. This Codex skill helps you decide which panels belong together, preserve editable annotations and trace a figure back to its source.

把答辩 PPT、显微照片和已有谱图整理成毕业论文组图。按实验问题分组，保留比例尺、图例和可编辑标注，记录每个分图来自哪一页、哪个对象。内含材料与电池研究的排版示例。

## Example · 从三页素材到两幅论文图

> $thesis-figure-composer 把第 4、9 页的 A、B 两种材料处理前后显微图拼成一幅，保留各自比例尺。第 12 页的循环曲线单独通栏。版心宽 14 cm，另存可编辑 PPTX，每页备注标出分图来源。

| Figure 1 · Morphology | Sample A | Sample B |
| --- | --- | --- |
| Before treatment | (a) Slide 4 | (b) Slide 4 |
| After treatment | (c) Slide 9 | (d) Slide 9 |

**Figure 2** keeps the cycling trace and its legend together across the full width. If a view is missing, the skill flags the gap. See the [worked panel map](references/patterns.md) for the illustrative source IDs.

## Install · 安装

Download the repository ZIP and extract it. Rename the folder containing `SKILL.md` to `thesis-figure-composer` and place it in a [Codex skill location](https://developers.openai.com/codex/skills/).

下载并解压仓库，移除文件夹名末尾的 `-main`。任选一个位置，确认直接打开该文件夹就能看到 `SKILL.md`。

| Scope | Path |
| --- | --- |
| Project · 当前项目 | `.agents/skills/thesis-figure-composer/SKILL.md` |
| User · 当前用户 | `~/.agents/skills/thesis-figure-composer/SKILL.md` |

Attach your own plots or PPTX and invoke the skill in Codex. 在 Codex 中附上图件或指定文件路径，输入下方任一指令。

- `$thesis-figure-composer Map the panels in this deck to three experimental questions. Give me a source table before editing.`
- `$thesis-figure-composer 把这批 XRD 全谱和放大图按样品配对，核对图例，缺图列出来。`
- `$thesis-figure-composer Check this figure deck for duplicate images, missing notes and clipped panels at 14 cm width.`

## Local tools · 本地检查

The [skill](SKILL.md) guides an assistant. Creating and rendering editable slides requires presentation tools in the host environment. The two optional command-line scripts inspect trusted PPTX files locally using Python 3.9+ and its standard library. They require no API key and make no network requests. The host assistant has its own file handling and privacy settings.

两个脚本分别负责提取素材清单和检查组图结构。生成与渲染 PPTX 需要宿主提供相应工具。脚本不会向外发送文件。处理未公开的研究资料前，请确认宿主的隐私设置。

Run from the skill directory. On Windows, `py -3` can replace `python`.

```bash
python -B scripts/inventory.py input.pptx work --pages 4,9,12 --extract
python -B scripts/audit.py figures.pptx --source input.pptx --expect 2 --width 14
python -B -m unittest discover -s tests
```

- [inventory.py](scripts/inventory.py) writes `objects.json`, `objects.csv` and optional original media into a **new** directory. Pages are one-based in presentation order. Omit `--pages` for the whole deck. The index and media can contain unpublished material.
- [audit.py](scripts/audit.py) checks package links, slide count, top-level objects, approximate bounds and note presence. `--width` refers to the outer object in cm. The optional source comparison uses file hashes. Reuse warnings cover identical media or embeddings of at least 10,000 bytes across slides.
- `ERROR` indicates a failed structural check and a nonzero exit. `REVIEW` calls for inspection. Check the rendered pages for complex transforms, sample labels, scale bars and scientific meaning. Data quality requires a separate review.

## Contributing · 贡献

Use synthetic examples, run the tests and review staged changes. The [allowlist](.gitignore) excludes new paths until explicitly included. Keep original papers, decks, figure exports and local inventories out of contributions.

[MIT License](LICENSE)
