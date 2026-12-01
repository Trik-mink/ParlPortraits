import csv
import json
import shutil
import unittest
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from parlportraits import download, list_countries, load_roster
from tools.prepare_release import IMAGE_FIELDS, prepare


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def stage_vietnam(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        with files("parlportraits").joinpath("demo", "VN-roster.csv").open("rb") as source:
            with (inputs / "VN-roster.csv").open("wb") as target:
                shutil.copyfileobj(source, target)
        portraits = inputs / "portraits" / "VN"
        portraits.mkdir(parents=True)
        (portraits / "DEMO.png").write_bytes(b"portrait archive test fixture")
        with (inputs / "VN-image-index.csv").open("w", newline="", encoding="utf-8") as index:
            writer = csv.DictWriter(index, fieldnames=IMAGE_FIELDS)
            writer.writeheader()
            writer.writerow({
                "image_id": "DEMO-1",
                "politician_id": "DEMO-VN-001",
                "source_page_url": "https://example.org/profile",
                "rights_url": "https://example.org/rights",
                "license": "Fixture license",
                "attribution": "Fixture author",
                "redistribution_status": "cleared",
                "archive_path": "DEMO.png",
            })
        return inputs

    def test_bundled_demo_and_repeat_download(self):
        self.assertEqual(list_countries(version="demo"), ["JP", "VN"])
        first = download("vn", self.root, version="demo")
        self.assertEqual(set(first), {"roster", "image_index"})
        self.assertEqual(load_roster(first["roster"])[0]["name_original"], "Nhân vật mẫu A")
        self.assertEqual(download("VN", self.root, version="demo"), first)
        with self.assertRaisesRegex(ValueError, "no redistributable portrait archive"):
            download("VN", self.root, version="demo", images=True)

    def test_staged_release_download_and_corruption(self):
        release = self.root / "release"
        prepare(self.stage_vietnam(), release, "data-v1.0.0")
        calls = []

        def open_release_asset(url):
            base = "https://github.com/lab/parlportraits/releases/download/data-v1.0.0/"
            self.assertTrue(url.startswith(base))
            name = url.removeprefix(base)
            calls.append(name)
            return (release / name).open("rb")

        with patch("parlportraits._open_url", side_effect=open_release_asset):
            paths = download("VN", self.root / "good", version="data-v1.0.0", repo="lab/parlportraits", images=True)
            self.assertEqual(calls, ["manifest.json", "VN-roster.csv", "VN-image-index.csv", "VN-portraits.zip"])
            with ZipFile(paths["portraits"]) as archive:
                self.assertEqual(archive.namelist(), ["DEMO.png"])
                self.assertEqual(archive.read("DEMO.png"), b"portrait archive test fixture")

            paths["image_index"].write_text("local modification", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Existing file does not match"):
                download("VN", self.root / "good", version="data-v1.0.0", repo="lab/parlportraits")
            self.assertEqual(paths["image_index"].read_text(encoding="utf-8"), "local modification")

            file = release / "VN-roster.csv"
            original = file.read_bytes()
            file.write_bytes(b"!" + original[1:])
            bad = self.root / "bad"
            with self.assertRaisesRegex(ValueError, "checksum"):
                download("VN", bad, version="data-v1.0.0", repo="lab/parlportraits")
            self.assertEqual(list((bad / "data-v1.0.0" / "VN").iterdir()), [])

    def test_uncleared_image_is_rejected(self):
        inputs = self.stage_vietnam()
        index = inputs / "VN-image-index.csv"
        index.write_text(index.read_text(encoding="utf-8").replace(",cleared,", ",pending,"), encoding="utf-8")
        output = self.root / "release"
        with self.assertRaisesRegex(ValueError, "Review redistribution status"):
            prepare(inputs, output, "data-v1.0.0")
        self.assertFalse(output.exists())

    def test_manifest_rejects_unexpected_asset_path(self):
        release = self.root / "release"
        prepare(self.stage_vietnam(), release, "data-v1.0.0")
        manifest = release / "manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["countries"]["VN"]["roster"]["file"] = "../VN-roster.csv"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with patch("parlportraits._open_url", side_effect=lambda url: manifest.open("rb")):
            with self.assertRaisesRegex(ValueError, "Invalid roster asset"):
                list_countries(version="data-v1.0.0", repo="lab/parlportraits")
