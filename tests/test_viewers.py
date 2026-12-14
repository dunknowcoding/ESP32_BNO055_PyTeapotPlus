"""Exercise both viewer input paths without a display, socket or serial device."""
import math
from pathlib import Path
import runpy
import sys
from types import ModuleType
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "PyTeapotPlus"
VIEWERS = ("pyteapotplus.py", "pyteapot_3dm.py")


def load_viewer(name):
    modules = {n: ModuleType(n) for n in ("serial", "pygame", "pygame.locals",
                                         "OpenGL", "OpenGL.GL", "OpenGL.GLU", "pywavefront")}
    modules["pywavefront"].Wavefront = Mock()
    modules["pywavefront"].visualization = Mock()
    modules["serial"].Serial = Mock()
    with patch.dict(sys.modules, modules), patch.object(sys, "path", [str(ROOT)] + sys.path):
        return runpy.run_path(str(ROOT / name))["read_data"].__globals__


class ViewerTest(unittest.TestCase):
    def test_rounded_pitch(self):
        # A normalized 90-degree orientation rounded to the sketch's 4 decimals.
        for name in VIEWERS:
            with self.subTest(name=name):
                viewer = load_viewer(name)
                angles = viewer["quat_to_ypr"]([0.6964, 0.1228, -0.6964, 0.1228])
                self.assertTrue(all(math.isfinite(value) for value in angles))

    def test_serial_recovery(self):
        for name in VIEWERS:
            with self.subTest(name=name):
                viewer = load_viewer(name)
                device = viewer["ser"]
                device.readline.side_effect = [b"", b"\xff", b"w1w a0a", b"w0w a0a b0b c0c",
                                                b"wnanw a0a b0b c0c", b"w1.0000w a0a b0b c0c \r\n"]
                for _ in range(5):
                    self.assertIsNone(viewer["read_data"]())
                self.assertEqual(viewer["read_data"](), [1, 0, 0, 0])
                device.reset_input_buffer.assert_not_called()

    def test_udp_angles(self):
        for name in VIEWERS:
            with self.subTest(name=name):
                viewer = load_viewer(name)
                viewer.update(useSerial=False, useQuat=False, sock=Mock())
                viewer["sock"].recvfrom.side_effect = [
                    TimeoutError(), (b"y1y p2p r3", None), (b"y-2.1200y p3.0000p r4.0500r ", None)]
                self.assertIsNone(viewer["read_data"]())
                self.assertIsNone(viewer["read_data"]())
                self.assertEqual(viewer["read_data"](), [-2.12, 3, 4.05])
