"""Only synthetic local library files are used in these tests."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tibbo_http_example as example


class HttpRecipe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.out, self.libs = base / "out", base / "libs"
        template = base / "recipe"
        template.mkdir()
        checks = []
        for name in ("dns", "http", "sock"):
            (self.libs / name).mkdir(parents=True)
            for ext in ("tbh", "tbs"):
                rel = f"{name}/{name}.{ext}"
                data = rel.encode()
                (self.libs / rel).write_bytes(data)
                checks.append(f"| libraries/{rel} | `{hashlib.sha256(data).hexdigest()}` |")
        (template / "README.md").write_text("\n".join(checks), encoding="utf-8")
        mock = patch.object(example, "TEMPLATE", template)
        mock.start()
        self.addCleanup(mock.stop)

    def test_select_only_required_files_and_never_overwrite(self):
        (self.libs / "sock/local.txt").write_bytes(b"ignore")
        example.prepare(self.libs, self.out)
        self.assertEqual(len([p for p in (self.out / "libraries").rglob("*") if p.is_file()]), 6)
        self.assertFalse((self.out / "libraries/sock/local.txt").exists())
        with self.assertRaises(FileExistsError):
            example.prepare(self.libs, self.out)

    def test_reject_modified_files_before_copy(self):
        (self.libs / "http/http.tbs").write_bytes(b"modified")
        with self.assertRaises(ValueError):
            example.prepare(self.libs, self.out)
        self.assertFalse(self.out.exists())
