"""Synthetic OOXML parts exercise both CLI tools without real research material."""

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MEDIA = b"synthetic" * 1300


def make_deck(path, missing=False):
    with ZipFile(path, "w") as z:
        z.writestr(
            "ppt/presentation.xml",
            f"""
        <presentation xmlns:r="{REL}"><sldIdLst>
        <sldId r:id="b"/><sldId r:id="a"/></sldIdLst>
        <sldSz cx="7200000" cy="7200000"/></presentation>""",
        )
        z.writestr(
            "ppt/_rels/presentation.xml.rels",
            """
        <Relationships><Relationship Id="a" Target="slides/slide1.xml"/>
        <Relationship Id="b" Target="slides/slide2.xml"/></Relationships>""",
        )
        if not missing:
            z.writestr("ppt/media/panel A.png", MEDIA)
        for n in (1, 2):
            z.writestr(
                f"ppt/slides/slide{n}.xml",
                f"""
            <sld xmlns:r="{REL}"><spTree><grpSp><cNvPr id="7"/>
            <grpSpPr><xfrm><off x="9525" y="19050"/><ext cx="5040000" cy="5040000"/>
            <chOff x="20" y="40"/><chExt cx="2520000" cy="2520000"/></xfrm></grpSpPr>
            <pic><cNvPr id="{n}" name="=1+1"/><blip r:embed="im"/><srcRect l="320"/>
            <spPr><xfrm><off x="9545" y="9565"/><ext cx="95250" cy="190500"/></xfrm></spPr>
            </pic></grpSp></spTree></sld>""",
            )
            z.writestr(
                f"ppt/slides/_rels/slide{n}.xml.rels",
                """
            <Relationships><Relationship Id="im" Target="../media/panel%20A.png"/>
            <Relationship Id="ext" TargetMode="External" Type="rel/image" Target="about:blank"/>
            </Relationships>""",
            )


class Tools(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.deck = self.root / "demo.pptx"
        self.work = self.root / "out"
        make_deck(self.deck)

    def cli(self, script, *args, code=0):
        before = self.deck.read_bytes()
        run = subprocess.run(
            [sys.executable, "-B", SCRIPTS / script, self.deck, *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        self.assertEqual(self.deck.read_bytes(), before)
        return run.stdout

    def test_order_transform_crop_and_csv(self):
        self.cli("inventory.py", self.work, "--pages", "1", "--extract")
        rows = json.loads((self.work / "objects.json").read_text("utf8"))
        self.assertEqual(len(rows), 1)
        obj = rows[0]
        self.assertEqual(
            (obj["id"], obj["group"], obj["xywh"]), ("2", "7/", [3, 4, 20, 40])
        )
        self.assertEqual(obj["crop"], {"l": "320"})
        self.assertEqual((self.work / "media" / "panel A.png").read_bytes(), MEDIA)
        self.assertEqual(obj["name"], "=1+1")
        with (self.work / "objects.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(next(csv.DictReader(f))["name"], "'=1+1")

    def test_no_overwrite(self):
        self.cli("inventory.py", self.work, "--pages", "1-2", "--extract")
        self.assertEqual(len(list((self.work / "media").iterdir())), 1)
        self.cli("inventory.py", self.work, code=2)

    def test_bad_ranges(self):
        for pages in ("2-1", "0", "3", "1-2-3"):
            with self.subTest(pages=pages):
                self.cli("inventory.py", self.work, "--pages", pages, code=2)
                self.assertFalse(self.work.exists())

    def test_review_items(self):
        out = self.cli(
            "audit.py", "--expect", "2", "--source", self.deck, "--width", "14"
        )
        for message in (
            "Reused asset",
            "External data",
            "check source note",
            "Errors 0",
            "Unchanged source media or embeddings 1",
        ):
            self.assertIn(message, out)
        self.assertNotIn("check outer width", out)

    def test_wrong_count_and_width(self):
        out = self.cli("audit.py", "--expect", "3", "--width", "12", code=1)
        self.assertIn("ERROR Slide count", out)
        self.assertIn("check outer width", out)

    def test_missing_part(self):
        make_deck(self.deck, missing=True)
        self.assertIn("ERROR Missing package part", self.cli("audit.py", code=1))


if __name__ == "__main__":
    unittest.main()
