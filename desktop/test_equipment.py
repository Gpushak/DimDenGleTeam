import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from api_client import ApiError
from scale import ScaleMonitor
from shared.weight import rounded_grams


class EquipmentTest(unittest.TestCase):
    def test_rounding(self):
        for value, expected in [(0, 0), (124.49, 124), (124.5, 125), ("125,5", 126)]:
            self.assertEqual(rounded_grams(value), expected)
        for invalid in (-0.1, "NaN", "inf", "x"):
            with self.assertRaises(ValueError):
                rounded_grams(invalid)

    def test_monitor(self):
        seen = []
        client = Mock()
        monitor = ScaleMonitor(client, on_weight=seen.append)
        fresh = {"weight_g": 4, "stale": False}
        client.get.side_effect = [fresh, {**fresh, "stale": True}, fresh,
                                  {"weight_g": None}, fresh, ApiError("offline"), fresh]
        for _ in range(7):
            monitor._poll_api()
        self.assertEqual(seen, [4, None, 4, None, 4, None, 4])

    def test_export_and_print(self):
        import zxingcpp
        from PIL import Image
        from label import render_label, save_label, print_label

        image = render_label(1234, "Крепёж и шайбы " * 15)
        type_image = render_label(17, "Гайка", "type")
        self.assertEqual(zxingcpp.read_barcode(type_image).text, "qwentory:type:17")
        with tempfile.TemporaryDirectory() as directory:
            png = Path(directory) / "sample.png"
            pdf = png.with_suffix(".pdf")
            save_label(image, png)
            save_label(image, pdf)
            with Image.open(png) as saved:
                self.assertEqual(zxingcpp.read_barcode(saved).text, "qwentory:item:1234")
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
        with patch("label.subprocess.run") as spool:
            spool.return_value.returncode = 0
            print_label(image)
            self.assertEqual(spool.call_args.args[0][0], "lp")
            spool.return_value.returncode = 1
            with self.assertRaises(RuntimeError):
                print_label(image)
