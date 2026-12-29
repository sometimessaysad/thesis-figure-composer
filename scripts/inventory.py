"""Read-only PPTX inventory. Uses presentation order, grouped geometry and original media.
python inventory.py input.pptx work [--extract] [--pages 12-29,33,37-41]
Only new output paths are written. Coordinates in 1/96 inch before rotation.
"""

import argparse
import csv
import hashlib
import json
import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET

R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def local(x):
    return x.tag.split("}")[-1]


def get(x, tag):
    return x.find("{*}" + tag) if x is not None else None


def read(z, p):
    return ET.fromstring(z.read(p))


def rels(z, p):
    root, name = posixpath.split(p)
    f = posixpath.join(root, "_rels", name + ".rels")
    if f not in z.namelist():
        return {}
    return {
        r.get("Id"): posixpath.normpath(
            posixpath.join(root, unquote(r.get("Target")))
        ).lstrip("/")
        for r in read(z, f)
        if r.get("TargetMode") != "External"
    }


def walk(z, sp, rel, mat=(0, 0, 1, 1), group=""):
    tx, ty, sx, sy = mat
    for obj in sp:
        t = local(obj)
        if t in ("AlternateContent", "Choice", "Fallback"):
            choices = list(obj)
            if choices:
                yield from walk(
                    z, choices[0] if t == "AlternateContent" else obj, rel, mat, group
                )
            continue
        if t not in ("pic", "sp", "grpSp", "cxnSp", "graphicFrame"):
            continue
        nv = obj.find(".//{*}cNvPr")
        if nv is None:
            continue
        id = nv.get("id")
        xfrm = (
            obj.find("./{*}" + ("grpSpPr" if t == "grpSp" else "spPr") + "/{*}xfrm")
            if t != "graphicFrame"
            else get(obj, "xfrm")
        )

        def num(tag, k, xfrm=xfrm):
            o = get(xfrm, tag)
            return int(o.get(k, 0)) if o is not None else 0

        x = tx + sx * num("off", "x")
        y = ty + sy * num("off", "y")
        w = sx * num("ext", "cx")
        h = sy * num("ext", "cy")
        if t == "grpSp":
            a = w / num("chExt", "cx") if num("chExt", "cx") else sx
            b = h / num("chExt", "cy") if num("chExt", "cy") else sy
            yield from walk(
                z,
                obj,
                rel,
                (x - a * num("chOff", "x"), y - b * num("chOff", "y"), a, b),
                group + id + "/",
            )
            continue
        targets = []
        for el in obj.iter():
            for key in ["embed", "id", "link"]:
                p = rel.get(el.get(R + key))
                if (
                    p
                    and p not in targets
                    and p.startswith(("ppt/media/", "ppt/embeddings/", "ppt/charts/"))
                ):
                    targets.append(p)
        rect = obj.find(".//{*}srcRect")
        crop = dict(rect.attrib) if rect is not None else {}
        txt = " ".join("".join(t.itertext()) for t in obj.findall(".//{*}t"))
        yield {
            "id": id,
            "group": group,
            "type": t,
            "name": nv.get("name"),
            "xywh": [round(v / 9525, 2) for v in (x, y, w, h)],
            "crop": crop,
            "rotation": int(xfrm.get("rot", 0)) / 60000 if xfrm is not None else 0,
            "files": targets,
            "hashes": [hashlib.sha256(z.read(k)).hexdigest() for k in targets],
            "text": txt,
        }


def page_selection(spec, total):
    """Validate against the actual deck before creating any output."""
    if spec is None:
        return set(range(1, total + 1))
    selected = set()
    for term in spec.split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", term.strip())
        if not m:
            raise ValueError("use page numbers or ranges such as 1,3-5")
        start = int(m[1])
        end = int(m[2] or m[1])
        if not 1 <= start <= end <= total:
            raise ValueError(f"expected ascending pages within 1-{total}")
        selected.update(range(start, end + 1))
    return selected


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("pptx", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--extract", action="store_true")
    a.add_argument("--pages")
    q = a.parse_args()
    dest = q.output
    seen = set()
    rows = []
    with zipfile.ZipFile(q.pptx) as z:
        p = "ppt/presentation.xml"
        d = read(z, p)
        r = rels(z, p)
        slides = get(d, "sldIdLst")
        try:
            wanted = page_selection(q.pages, len(slides))
            dest.mkdir(parents=True, exist_ok=False)
        except (ValueError, FileExistsError) as exc:
            a.error(str(exc))
        for number, s in enumerate(slides, 1):
            if wanted and number not in wanted:
                continue
            f = r[s.get(R + "id")]
            root = read(z, f)
            for item in walk(z, root.find(".//{*}spTree"), rels(z, f)):
                rows.append(dict(page=number, part=f, **item))
                for target in item["files"]:
                    if (
                        q.extract
                        and target not in seen
                        and target.startswith("ppt/media/")
                    ):
                        filename = posixpath.basename(target)
                        if (
                            not filename
                            or filename in (".", "..")
                            or any(c in filename for c in '\\:<>|?*"')
                            or filename.split(".")[0].rstrip().upper()
                            in {
                                "CON",
                                "PRN",
                                "AUX",
                                "NUL",
                                *(
                                    f"{base}{n}"
                                    for base in ("COM", "LPT")
                                    for n in range(1, 10)
                                ),
                            }
                        ):
                            a.error("unsafe media filename")
                        path = dest / "media" / filename
                        path.parent.mkdir(exist_ok=True)
                        with path.open("xb") as fp:
                            fp.write(z.read(target))
                        seen.add(target)
    (dest / "objects.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf8"
    )
    with (dest / "objects.csv").open("w", encoding="utf-8-sig", newline="") as h:
        if rows:
            cw = csv.DictWriter(h, fieldnames=rows[0].keys())
            cw.writeheader()
            for row in rows:
                cw.writerow(
                    {
                        k: (
                            "'" + v
                            if isinstance(v, str) and re.match(r"^\s*[=+@-]", v)
                            else v
                        )
                        for k, v in row.items()
                    }
                )
    print(len(rows), "objects,", len(seen), "media files")


if __name__ == "__main__":
    main()
