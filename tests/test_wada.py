"""T185: Sanzo Wada's data file, kept unedited with its licence and source note. The review page no longer offers it
(T187: «Wada no funciona para esto»); the folder stays until it is removed."""

import hashlib
from pathlib import Path

from lienzo.review import palettes

WADA = Path(palettes.__file__).with_name("wada")
SHA256 = "555f11c32eb8133078fd470dd7d5320533aaa8b636f12fa06a8dd3d0ee2703b4"   # wada/SOURCE.md


def test_data_file_is_unedited_with_its_licence_and_source():
    assert hashlib.sha256((WADA / "colors.json").read_bytes()).hexdigest() == SHA256
    assert "MIT" in (WADA / "LICENSE.md").read_text(encoding="utf-8")
    note = (WADA / "SOURCE.md").read_text(encoding="utf-8")
    assert "c142bd0bc8049ea48db4da5eb397981f047e8ef4" in note and SHA256 in note and "2026-12-14" in note
