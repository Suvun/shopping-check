"""Offline checks through the same scripts invoked by the Skill."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def invoke(script, *args, text=None):
    return subprocess.run(
        [sys.executable, "-B", f"scripts/{script}.py", *args],
        cwd=ROOT, input=text, text=True, capture_output=True,
    )


class ShoppingTests(unittest.TestCase):
    def output(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_search_is_not_a_quote(self):
        result = self.output(invoke("lookup", "--", "罗技 M90 黑色"))
        self.assertEqual(result["status"], "search_only")
        self.assertEqual(len(result["public_search"]), 2)
        self.assertNotIn("price", result)

    def test_item_and_sku(self):
        url = "https://detail.tmall.com/item.htm?id=123&skuId=456"
        result = self.output(invoke("lookup", "--", url + "&share=sample#test"))
        self.assertEqual(result["url"], url)
        self.assertEqual((result["item_id"], result["sku_id"]), ("123", "456"))

    def test_ambiguous_or_unrelated_url(self):
        for link in ["https://item.taobao.com/item.htm?id=1&skuId=2&skuId=3",
                     "https://item.jd.com.example.org/123.html"]:
            with self.subTest(link=link):
                self.assertNotEqual(invoke("lookup", "--", link).returncode, 0)

    def test_jd_identifiers(self):
        for path, sku in [("123", "123"), ("product/Example_123", None)]:
            result = self.output(invoke("lookup", "--", f"https://item.jd.com/{path}.html"))
            self.assertEqual(result["sku_id"], sku)

    def test_net_savings(self):
        result = self.output(invoke("basket", "references/example.json"))
        self.assertEqual(result["status"], "scenario_only")
        self.assertEqual(result["baseline"]["total"], 45900)
        self.assertEqual(result["best"]["total"], 45500)
        self.assertEqual(result["saved"], 400)

    def test_product_identity_preserves_meaningful_symbols(self):
        for target, product, match in (
                ("贴纸 ⑫", "贴纸 12", False), ("10²Ω 电阻", "102Ω 电阻", False),
                ("贴纸 ⑫", "贴纸 ⑫", True), ("灯泡 A9", "灯泡　Ａ９", True),
                ("灯泡 A9 12W", "灯泡 A91 2W", False)):
            with self.subTest(product=product):
                bill = f"模拟订单\n{product}\n商品合计 10\n商品优惠 0\n运费 0\n应付合计 10"
                run = invoke("bill", "--text", "--target", target, "-", text=bill)
                if match:
                    self.assertEqual(self.output(run)["bills"][0]["total"], 1000)
                else:
                    self.assertNotEqual(run.returncode, 0)
                    self.assertIn("商品行与目标不一致", run.stderr)
                    self.assertFalse(run.stdout)

    def test_visual_target_still_screens_compatibility_characters(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import visual
            self.assertEqual(visual.target("贴纸 ⑫")["name"], "贴纸 ⑫")
            with self.assertRaises(ValueError):
                visual.target("贴纸 " + "①" * 11)
            with self.assertRaises(ValueError):
                visual.parse(["模拟商品", "贴纸 12", "售价 1"], "贴纸 ⑫")
        finally:
            sys.path.pop(0)

    def test_ocr_without_swift_suggests_text(self):
        from unittest.mock import patch
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import bill
            with patch.object(sys, "platform", "darwin"), patch("shutil.which", return_value=None), \
                    patch.object(Path, "is_file", return_value=True), \
                    patch.object(Path, "resolve", return_value=Path("sample.png")):
                with self.assertRaisesRegex(ValueError, "--text"):
                    bill.ocr(["sample.png"])
        finally:
            sys.path.pop(0)

    def test_bill_includes_shipping(self):
        bill = "模拟订单\n牛奶 250ml 12盒\n商品合计 49.99\n优惠合计 10.20\n运费 6\n应付合计 45.79"
        args = ("bill", "--text", "--target", "牛奶 250ml 12盒", "-")
        self.assertEqual(self.output(invoke(*args, text=bill))["bills"][0]["total"], 4579)
        for invalid in (bill.replace("运费 6\n", ""), bill.replace("45.79", "45.78"),
                        bill.replace("12盒", "6盒")):
            self.assertNotEqual(invoke(*args, text=invalid).returncode, 0)


if __name__ == "__main__":
    unittest.main()
