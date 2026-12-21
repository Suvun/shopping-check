# Shopping Check · 按需查价与比价

给 Codex 一个商品名、型号或商品链接，查同款报价，算清优惠、凑单和运费后的整单支出。查完即停，无需常驻服务、数据库或浏览器扩展。

## 安装

在终端运行以下命令，将 Skill 安装到当前用户的 [Codex 技能目录](https://developers.openai.com/codex/skills/)。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/starCarlos/shopping-check.git "$HOME/.agents/skills/shopping-check"
```

在 Codex 中输入 `$shopping-check`。如果列表中没有出现，重启 Codex 后再试。若当前项目已经提供同名 Skill，无需重复安装。

## 试一试

> $shopping-check 查一下罗技 M90 黑色 USB 有线鼠标，买一个。对比京东和天猫，排除套装，附商品链接。

> $shopping-check 这口锅单买 499 元，满 400 减 40。加 6 元可以买到一件合资格商品，满 500 减 50。两种券互斥，都免运费，凑单能省多少？

第二个例子中，单买应付 459 元，凑单应付 455 元。多减了 10 元，扣掉加购的 6 元，实际少付 4 元。金额为模拟数据。

## 查价范围

- 现价查询依赖助手可用的联网搜索或只读浏览工具。优先核对商品型号、规格、件数、库存和优惠条件，并附查询日期及来源。
- 京东、淘宝、天猫部分页面需要登录。遇到登录或验证时停止该渠道。公开展示价、会员价、历史爆料和个人结算价分开说明，无法保证全网最低价。
- 需要核账时，可提供已遮住姓名、联系方式、地址、订单号和账号的结算截图。不需要提供密码或 Cookie。不会代领券、改购物车、下单或付款。
- Skill 不维护价格历史或自动推送。请留意你所用助手的会话和数据设置。

## 离线工具

以下命令在仓库根目录执行，需要 Python 3.9 或更高版本。脚本使用标准库，输出金额的单位为分。`lookup.py` 只整理链接和检索入口，实际报价由助手联网查询。

```sh
python3 -B scripts/lookup.py -- '罗技 M90 黑色'
python3 -B scripts/basket.py references/example.json
python3 -B -m unittest discover -s tests -v
```

[核账与凑单输入说明](references/inputs.md)包含文本账单示例。可选的本地图片识别使用 macOS Swift 和 Vision。仓库保留已配置配套扩展时使用的单次接收工具，不包含扩展，普通查价无需配置。
