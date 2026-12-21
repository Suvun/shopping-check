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

    def test_bill_includes_shipping(self):
        bill = "模拟订单\n牛奶 250ml 12盒\n商品合计 49.99\n优惠合计 10.20\n运费 6\n应付合计 45.79"
        args = ("bill", "--text", "--target", "牛奶 250ml 12盒", "-")
        self.assertEqual(self.output(invoke(*args, text=bill))["bills"][0]["total"], 4579)
        for invalid in (bill.replace("运费 6\n", ""), bill.replace("45.79", "45.78"),
                        bill.replace("12盒", "6盒")):
            self.assertNotEqual(invoke(*args, text=invalid).returncode, 0)


if __name__ == "__main__":
    unittest.main()
