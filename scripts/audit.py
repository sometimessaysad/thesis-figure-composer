"""Check a thesis-figure PPTX and optional local source. Never updates the files.
py -3 audit.py plates.pptx --source input.pptx --expect 30 --width 14
"""

import argparse
import hashlib
import math
import posixpath
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZipFile

from inventory import R, get, local, read, rels, walk


def digest(b):
    return hashlib.sha256(b).digest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("deck", type=Path)
    p.add_argument("--source", type=Path)
    p.add_argument("--expect", type=int)
    p.add_argument("--width", type=float)
    a = p.parse_args()
    err = []
    review = []
    seen = defaultdict(set)
    ref = {}
    kept = set()
    other = set()
    if a.source:
        with ZipFile(a.source) as src:
            ref = {
                digest(src.read(n)): n
                for n in src.namelist()
                if n.startswith(("ppt/media/", "ppt/embeddings/"))
            }
    with ZipFile(a.deck) as z:
        bad = z.testzip()
        if bad:
            err.append("ZIP integrity " + bad)
        names = set(z.namelist())
        for k in names:
            if not k.endswith(".rels"):
                continue
            for rel in read(z, k):
                if rel.get("TargetMode") == "External":
                    if rel.get("Type", "").endswith(
                        ("/image", "/oleObject", "/package")
                    ):
                        review.append("External data in " + k)
                    continue
                path = posixpath.normpath(
                    posixpath.join(
                        posixpath.dirname(posixpath.dirname(k)),
                        unquote(rel.get("Target")),
                    )
                ).lstrip("/")
                if path not in names:
                    err.append("Missing package part " + path)
        if err:
            for issue in sorted(set(err)):
                print("ERROR", issue)
            raise SystemExit(1)
        deck = read(z, "ppt/presentation.xml")
        rl = rels(z, "ppt/presentation.xml")
        dim = get(deck, "sldSz")
        sw, sh = [int(dim.get(k)) / 9525 for k in ("cx", "cy")]
        seq = get(deck, "sldIdLst")
        if a.expect is not None and len(seq) != a.expect:
            err.append("Slide count differs from expected count")
        print("slides", len(seq))
        for i, s in enumerate(seq, 1):
            path = rl[s.get(R + "id")]
            tree = read(z, path).find(".//{*}spTree")
            rs = rels(z, path)
            roots = [
                o
                for o in tree
                if local(o)
                in ("pic", "sp", "grpSp", "graphicFrame", "cxnSp", "AlternateContent")
            ]
            if len(roots) != 1:
                review.append(f"Page {i}: {len(roots)} top-level objects")
            rows = list(walk(z, tree, rs))
            if not rows:
                err.append(f"Page {i}: no visible objects located")
                continue
            if a.width is not None and len(roots) == 1:
                xfrm = roots[0].find(".//{*}xfrm")
                ext = get(xfrm, "ext")
                if ext is None or abs(int(ext.get("cx")) / 360000 - a.width) > 0.03:
                    review.append(f"Page {i}: check outer width")
            nt = [f for f in rs.values() if f.startswith("ppt/notesSlides/")]
            if not nt or not any(
                "".join(t.itertext()).strip()
                for f in nt
                for shape in read(z, f).findall(".//{*}sp")
                if (
                    shape.find(".//{*}ph") is None
                    or shape.find(".//{*}ph").get("type") == "body"
                )
                for t in shape.findall(".//{*}t")
            ):
                review.append(f"Page {i}: check source note")
            for row in rows:
                x, y, w, h = row["xywh"]
                if row["rotation"]:
                    th = math.radians(row["rotation"])
                    c, s = abs(math.cos(th)), abs(math.sin(th))
                    ow, oh = w * c + h * s, w * s + h * c
                    x, y, w, h = x + (w - ow) / 2, y + (h - oh) / 2, ow, oh
                if min(x, y, sw - x - w, sh - y - h) < -1:
                    review.append(
                        f"Page {i}, object {row['id']}: check transformed edges"
                    )
                for f, hs in zip(row["files"], row["hashes"]):
                    if not f.startswith(("ppt/media/", "ppt/embeddings/")):
                        continue
                    h = bytes.fromhex(hs)
                    if ref and h in ref:
                        kept.add(ref[h])
                    elif ref:
                        other.add(f)
                    if z.getinfo(f).file_size >= 10000:
                        seen[h].add(i)
        for k, ids in seen.items():
            if len(ids) > 1:
                review.append(
                    "Reused asset "
                    + ref.get(k, k.hex()[:12])
                    + " pages "
                    + str(sorted(ids))
                )
    if ref:
        print(
            "Unchanged source media or embeddings",
            len(kept),
            "other incl. generated preview files",
            len(other),
        )
    for s in dict.fromkeys(err):
        print("ERROR", s)
    for s in dict.fromkeys(review):
        print("REVIEW", s)
    print("Errors", len(err), "review items", len(set(review)))
    if err:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
