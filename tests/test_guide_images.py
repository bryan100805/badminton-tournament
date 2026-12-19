from pathlib import Path
import unittest
import guide
import tournament as rules


class RecordingUI:
    def __init__(self):
        self.images = []
        self.warnings = []

    def columns(self, n):
        return [self] * n

    def image(self, path, **kwargs):
        self.images.append(Path(path))

    def warning(self, x):
        self.warnings.append(x)

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


class ImageGuideTests(unittest.TestCase):
    def test_guide_uses_eight_native_pngs(self):
        state = rules.new_state()
        ui = RecordingUI()
        guide.show(ui, state)
        self.assertEqual(len(ui.images), 8)
        self.assertEqual(len(set(ui.images)), 8)
        self.assertFalse(ui.warnings)
        for path in ui.images:
            self.assertTrue(path.is_file())
            self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_read_only(self):
        from copy import deepcopy

        s = rules.new_state()
        before = deepcopy(s)
        guide.show(RecordingUI(), s)
        self.assertEqual(s, before)
