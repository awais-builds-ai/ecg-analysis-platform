from pathlib import Path
import importlib
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from configuration.settings import ROOT, database_settings
from flaskapp.server import app
from middleware.database_interface.Engine import Engine
from playground import analyze, write_demo


class PlatformTests(unittest.TestCase):
    def test_synthetic_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demo.zip"
            write_demo(path)
            with ZipFile(path) as archive:
                ecg, acc = [json.loads(archive.read(n)) for n in archive.namelist()]
            for item, rate in [(ecg, 250), (acc, 16)]:
                self.assertEqual(item["patientId"], "DEMO001")
                for key in ("chOne", "chTwo", "chThree"):
                    self.assertEqual(len(item[key]), rate * 60)
            result = analyze(ecg)
            self.assertEqual(len(result["locS"]), 60)
            self.assertEqual(len(result["signal"]), 59)
            for interval in result["signal"]:
                self.assertAlmostEqual(interval, 1, places=2)

    def test_missing_credentials(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(RuntimeError):
            Engine(database_settings())

    def test_environment(self):
        with patch.dict(os.environ, OSPP_DB_PORT="3307"):
            self.assertEqual(database_settings()["port"], 3307)

    def test_components(self):
        config = json.loads((ROOT / "configuration/config.json").read_text())
        for component in config["workers"][1]["components"]:
            module, name = component["classname"].rsplit(".", 1)
            self.assertTrue(callable(getattr(importlib.import_module(module), name)))

    def test_pages(self):
        client = app.test_client()
        for url in ("/", "/home", "/patients", "/upload_requests",
                    "/patient_recording_segments", "/recording_segment_analysis",
                    "/upload_request_detail"):
            self.assertEqual(client.get(url).status_code, 200, url)

    def test_chunk_upload(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(
            app.config, UPLOAD_DIRECTORY=folder + "/uploads", CHUNKS_DIRECTORY=folder + "/chunks"
        ):
            client = app.test_client()
            self.assertEqual(client.post("/upload").status_code, 400)
            for i in range(2):
                response = client.post("/upload", data=dict(
                    qqfile=(io.BytesIO(bytes([i])), "part"), qquuid="demo",
                    qqfilename="demo.zip", qqtotalparts="2", qqtotalfilesize="2",
                    qqpartindex=str(i)))
                self.assertEqual(response.status_code, 200)
            self.assertEqual((Path(folder) / "uploads/demo/demo.zip").read_bytes(),
                             bytes([0, 1]))
