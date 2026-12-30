"""Prepare public shopping lookups, without sending input or resolving short links."""
import argparse
import json
import re
import sys
from urllib.parse import parse_qsl, quote, urlsplit


def numeric(pairs, field, optional=False):
    keys = {"skuid", "sku_id"} if field == "skuId" else {field.lower()}
    values = [value for key, value in pairs if key.lower() in keys]
    if optional and not values:
        return None
    if len(values) != 1 or not re.fullmatch("[0-9]+", values[0]):
        raise ValueError(f"{field} 缺失、重复或格式异常")
    return values[0]


def prepare(value):
    value = value.strip()
    if not value or any(ord(c) < 32 for c in value):
        raise ValueError("请输入单行名称或商品直链")
    parsed = urlsplit(value)
    if not parsed.scheme and not parsed.netloc:
        if re.search(r"://|[/?&=#]|[a-z0-9.-]+\.(?:com|cn)(?![a-z0-9])|拼多多口令|多多口令", value, re.I):
            raise ValueError("请先分开分享文案和商品直链，勿搜索私有参数")
        query = quote(value, safe="")
        return dict(status="search_only", query=value, public_search=[
            "https://search.jd.com/Search?keyword=" + query,
            "https://s.taobao.com/search?q=" + query,
            "https://mobile.yangkeduo.com/search_result.html?search_key=" + query])
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() != parsed.hostname:
        raise ValueError("只处理商城标准商品链接")
    host = parsed.hostname
    jd = re.fullmatch(r"/([0-9]+)\.html|/product/([a-zA-Z0-9_-]+)\.html", parsed.path)
    if host == "item.jd.com" and jd:
        pairs = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=100)
        if any(k.lower() in {"id","skuid","sku_id"} for k, _ in pairs):
            raise ValueError("京东链接含额外商品编号，请确认目标 SKU")
        return dict(status="link_only", platform="京东", url="https://item.jd.com" + parsed.path,
                    sku_id=jd[1], public_id=jd[2])
    if host in ("item.taobao.com", "detail.tmall.com") and parsed.path == "/item.htm":
        pairs = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=100)
        item = numeric(pairs, "id")
        sku = numeric(pairs, "skuId", optional=True)
        url = f"https://{host}/item.htm?id={item}"
        if sku:
            url += "&skuId=" + sku
        return dict(status="link_only", platform="淘宝" if host == "item.taobao.com" else "天猫",
                    url=url, item_id=item, sku_id=sku)
    if host in ("mobile.yangkeduo.com", "mobile.pinduoduo.com") and parsed.path in (
            "/goods.html", "/goods2.html"):
        pairs = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=100)
        if any(key.lower() in ("id", "goodsid") for key, _ in pairs):
            raise ValueError("请提供只含一个 goods_id 的拼多多详情链接")
        item = numeric(pairs, "goods_id")
        sku = numeric(pairs, "skuId", optional=True)
        if any(v and not re.fullmatch("[1-9][0-9]{0,19}", v) for v in (item, sku)):
            raise ValueError("拼多多商品或规格编号异常")
        url = f"https://{host}{parsed.path}?goods_id={item}"
        if sku:
            url += "&sku_id=" + sku
        return dict(status="link_only", platform="拼多多", url=url,
                    item_id=item, goods_id=item, sku_id=sku)
    raise ValueError("不展开短链，请改用公开商品名或京东、淘宝、天猫、拼多多商品详情直链")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("item", help="商品名、商品直链，或 - 从标准输入读取")
    item = parser.parse_args().item
    try:
        print(json.dumps(prepare(sys.stdin.read() if item == "-" else item), ensure_ascii=False, indent=2))
    except ValueError as e:
        parser.error(str(e))
