import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app_info import GITHUB_REPOSITORY
from core.update_signing import sign_file
from core.updates import UpdateCancelled, UpdateClient, UpdateError, manifest_name, package_name


class Response:
    def __init__(self, data):
        self.data = data

    status_code = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def raise_for_status(self):
        pass

    def json(self):
        return self.data

    def iter_content(self, chunk_size):
        yield self.data[:2]
        yield self.data[2:]


class UpdatesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        key_path = self.root / "key.pem"
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
        public_key = key.public_key().public_bytes(serialization.Encoding.PEM,
                                                   serialization.PublicFormat.SubjectPublicKeyInfo)
        self.client = UpdateClient(public_key=public_key)
        self.version = "1.2.10"
        arch = "x64"
        name = manifest_name(arch)
        self.payload = b"a release artifact"
        self.zip_name = package_name(self.version, arch, "zip")
        self.manifest = {
            "schema": 1, "platform": "windows", "arch": arch, "version": self.version,
            "repository": GITHUB_REPOSITORY, "packages": {"zip": {
                "name": self.zip_name, "size": len(self.payload),
                "sha256": hashlib.sha256(self.payload).hexdigest()
            }},
        }
        manifest_file = self.root / name
        manifest_file.write_text(json.dumps(self.manifest), encoding="utf-8")
        signature_file = self.root / f"{name}.sig"
        sign_file(manifest_file, key_path, signature_file, public_key)
        self.urls = {
            "latest": {"tag_name": f"v{self.version}", "assets": [
                {"name": asset, "id": index} for index, asset in
                enumerate((name, f"{name}.sig", self.zip_name), start=1)
            ]},
            name: manifest_file.read_bytes(),
            f"{name}.sig": signature_file.read_bytes(),
            self.zip_name: self.payload,
        }

    def response(self, url, **kwargs):
        return Response(self.urls[url.rsplit("/", 1)[-1]])

    def test_verified_download_and_version_comparison(self):
        with patch("core.updates.requests.get", side_effect=self.response):
            self.assertIsNone(self.client.check(current="1.2.11", arch="x64", target="windows"))
            release = self.client.check(current="1.2.9", arch="x64", target="windows")
            artifact = self.client.download(release, "zip", self.root / "downloads")
        self.assertEqual(artifact.read_bytes(), self.payload)

    def test_tampered_manifest_is_rejected(self):
        self.urls[manifest_name("x64")] += b" "
        with patch("core.updates.requests.get", side_effect=self.response):
            with self.assertRaisesRegex(UpdateError, "invalid signature"):
                self.client.check(current="1.2.9", arch="x64", target="windows")

    def test_tampered_and_cancelled_packages_leave_no_partial_file(self):
        directory = self.root / "downloads"
        with patch("core.updates.requests.get", side_effect=self.response):
            release = self.client.check(current="1.2.9", arch="x64", target="windows")
            self.urls[self.zip_name] = b"X" + self.payload[1:]
            with self.assertRaisesRegex(UpdateError, "SHA-256"):
                self.client.download(release, "zip", directory)
            cancel = Event()
            with self.assertRaises(UpdateCancelled):
                self.client.download(release, "zip", directory, cancel=cancel,
                                     progress=lambda *_: cancel.set())
        self.assertEqual(list(directory.iterdir()), [])
