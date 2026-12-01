# -*- coding: utf-8 -*-
"""Append the SEO/GEO/AI-readability record to the ops file and the delivery log."""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8")

OPS = r"D:\雷达\memory\worldmammals.md"
REC = r"D:\雷达\图谱项目_交付记录.md"

OPS_ADD = """

## 发布闸门（2026-12-02 起强制）

- `_tools/seo_lint.py` 是唯一闸门，三组硬规则：SEO（Google 政策）、GEO（生成式引擎可提取）、AI（可解析）。
- `build_dist.py` 末尾直接调用它，返回非 0 就不许推。**没有页面可以绕过。**
- 改任何 `proto/*.html` 之后跑 `python _tools\\build_dist.py`，看到 `RESULT: PASS` 才算完。
- 几条红线，别为了过闸门削弱阈值：
  - **S25/S26 死链**：`href="#"` 或指向不存在的文件。目的地不存在就不是链接——用 `<div>`/`<span>`，等页面真有了再连。
  - **S09b canonical 带 `.html`**：Pages 会 308，等于自己打自己。
  - **T13 近似重复**：6,904 页规模下这是「scaled content abuse」的唯一防线。
  - **A04 `<details>`**：隐藏文本不可引用，且这个项目里它三次造成文字重叠。
- 新页面必须同时满足：答案前置段 25–90 词且含数字；≥5 个问句标题、每个紧跟答案段；每个测量值带单位 + 可见来源行（含年份）；≥3 条站外引用；`<time datetime>`；JSON-LD 与可见文本一致。

## URL 规范

- Pages 把 `/x.html` **308** 到 `/x`。canonical、og:url、sitemap、JSON-LD、站内链接**一律无扩展名**。
- 站内链接用根绝对路径（`/method`、`/species/panthera-tigris`），因为页面可能在一层子目录里。
- `build_dist.py` 的 `url_for()` 是唯一换算处，`seo_lint.py` 的 `canon_path()` 必须与之一致。

## 结构化数据

- 一个 `@graph`，用 `@id` 互连：`#site`、`#publisher`、`#page`、`#taxon`、`#crumb`。主页定义 `#site`/`#publisher`，其它页只引用。
- 面包屑只能指向真实存在的 URL；没有类目页时用 `/#orders` 或干脆不给叶子 URL。
- `llms.txt`、`sitemap.xml`、`robots.txt`、`404.html` 全部由 `build_dist.py` 生成，**不要手改 dist**。

## 验证命令

```
python _tools\\build_dist.py          # 构建 + 闸门
python _tools\\deploy_watch.py        # 触发 Pages 构建、等完、验上线
python _tools\\verify_seo_live.py     # 按爬虫视角抓线上页面逐项核对
python _tools\\probe_pages.py         # 看 .html 的 308 行为
python _tools\\probe_headers.py       # 确认没有 x-robots-tag: noindex
```
"""

REC_ADD = """

---

## 八、SEO / GEO / AI 可读性：从"记得做"改成"过不了就不许发"

用户 2026-12-02 下的硬性要求：每一页都要符合 Google SEO 政策，GEO 要做好，网站要 AI 可读。
这三件事靠自觉做不成——6,904 页的规模下，任何"注意一下"都会在第 200 页失效。所以做成闸门。

### 8.1 先量基线

写完 `_tools/seo_lint.py` 第一次跑，现有页面是这样的：

| 页面 | 硬伤 | 主要问题 |
|---|---|---|
| `index.html` | 20 | 无 canonical、无 og、无 JSON-LD、228 个 `href="#"`、0 条站外引用、无 `<time>` |
| `species/panthera-tigris.html` | 10 | 3 个 `<details>`、28 个死链、首段无数字不可引用、无来源年份、无日期 |
| 全站 | 2 | 没有 `llms.txt`；`robots.txt` 不点名任何 AI 爬虫 |

### 8.2 闸门：三组规则

`_tools/seo_lint.py`，由 `build_dist.py` 在复制完 dist 之后直接调用，返回非 0 则整个构建失败、不推送。

**SEO（Google Search Essentials + 垃圾内容政策）**
单 h1、自指 canonical、title 15–62 字符、description 60–160、robots meta 与 sitemap 不矛盾、
JSON-LD 可解析且**每个值都能在可见文本里找到**（结构化数据造假）、无隐藏文本、无死链、
sitemap 与磁盘文件严格相等、真实 404、正文 ≥350 词、
以及**跨页 8 词 shingle 近似重复检测**（Jaccard ≥ 0.5 判死）。

最后这条是这套东西的核心。程序化生成 6,904 页，唯一的生死线是 Google 的
"scaled content abuse"——惩罚的不是用了 AI，而是"大量页面没有独特价值"。
所以闸门必须能证明每一页有别人拿不到的东西，而不是只有模板。

**GEO（生成式引擎能不能引用你）**
答案前置段 25–90 词且必须含数字；≥5 个问句标题，每个后面紧跟答案段；
段落开头不许用裸代词（"Its range…" 离开上下文就没法引用）；
每个测量值必须带单位；任何报数字的小节必须有**可见来源行且含年份或 DOI**；
≥3 条站外引用；`<time datetime=ISO>`；`sameAs` 至少 2 个权威实体链接；
JSON-LD 带 `dateModified`。

**AI（机器能不能解析）**
恰好一个 `<main>`、`<footer>`、带 aria-label 的 `<nav>`、标题层级不跳级、
**`<details>` 一律不许**（隐藏文本不可引用）、正文/标记比、去掉共享样板后的独立词数。

### 8.3 一次真事故：`.html` 本身就是重定向

上线验证时 `/method.html` 返回 404，而 `/method` 返回 200。探了一下：

```
/method.html                    308 -> /method
/species/panthera-tigris.html   308 -> /species/panthera-tigris
/index.html                     308 -> /
```

Cloudflare Pages 把 `.html` 全部 308 掉。也就是说**我所有的 canonical、og:url、sitemap、
JSON-LD url、面包屑、站内链接、分享链接，全部指向一个会跳转的地址**——
标签里说的话和服务器实际给的东西互相矛盾。这是教科书级的 canonicalisation 错误。

改法：canonical 形式定为无扩展名；`build_dist.py` 里加 `url_for()` 做唯一换算，
站内链接一律用根绝对路径（`/method`、`/species/panthera-tigris`），
闸门加规则 S09b：canonical 以 `.html` 结尾直接判死。

### 8.4 结构化数据的两处虚报

- 物种页的 `BreadcrumbList` 指向 `/orders/carnivora.html` 和 `/families/felidae.html`——
  这两个页面根本不存在。面包屑指向 404 属于结构化数据造假。
  改成 主页 → Felidae（指向 `/#orders`）→ 物种（叶子不给 URL）。
- 主页的 `Dataset.name` 写的是 "World Mammals species index"，
  但页面上从没出现过这句话。JSON-LD 里每个值必须能在可见文本里找到，否则就是虚报。

### 8.5 死链 228 → 0

首页 228 个 `href="#"`（8 张界卡、27 个目、10 个国家行、171 个地图热点），物种页 28 个。
"目的地不存在"的东西不是链接：界卡/目/国家行改成 `<div>`，同界物种和上一页/下一页改成 `<span>`，
地图热点从 `<a>` 包 `<path>` 改成 `<g role="img">`。CSS 用 `:is(a, span)` 保持外观不变。
等类目页真做出来再连回去——这是闸门里 S25/S26 强制的事。

### 8.6 新增 `method.html`（E-E-A-T + 可引用）

数据和数字堆出来的站点，最缺的是"这些数字哪来的、覆盖多少、什么时候能信"。
新页写了四件事：四个来源各自负责什么（表格）、**数据覆盖实测**
（学名匹配 64.5%、体重 43%、体重+食性 25%）、什么条件下才允许发布一个物种页、
以及更正规则。这一页同时服务三件事：Google 的质量评估、生成式引擎的引用偏好、
以及读者真正会问的问题。

### 8.7 上线验证（2026-12-02）

`_tools/verify_seo_live.py` 按爬虫视角抓线上页面：

| 检查项 | `/` | `/method` | `/species/panthera-tigris` |
|---|---|---|---|
| 状态 | 200 | 200 | 200 |
| canonical | `/` | `/method` | `/species/panthera-tigris` |
| title 字符 | 45 | 51 | 53 |
| description 字符 | 135 | 117 | 128 |
| 一个 h1 | ✓ | ✓ | ✓ |
| JSON-LD 解析 | ✓ | ✓ | ✓ |
| schema 类型 | WebSite/WebPage/Organization/Dataset | WebPage/BreadcrumbList | WebPage/Taxon/BreadcrumbList/ImageObject |
| `<time datetime>` | ✓ | ✓ | ✓ |
| og:image | 1200×628 | 1200×628 | 1200×628 |
| `x-robots-tag` | 无 | 无 | 无 |

分享卡 `https://img.worldmammals.com/cards/world-mammals-1200x628.jpg` 实测 200 / image/jpeg / 127 KB；
`llms.txt` 2,335 字节并含 6,904 这个数字。

### 8.8 结论

闸门之后，这个站点的每一条 SEO/GEO/AI 规则都是**可执行的、有编号的、会拦构建的**。
新增 94 页物种页时，过不了闸门就一个都发不出去——这正是"每一个页面都要符合"该有的意思。
剩下三个 warning（主页无面包屑、组织无 sameAs、无 `<dl>`）是已知且可接受的，
不做是因为现在没有真实的外链身份和类目页可指。
"""

with io.open(OPS, "a", encoding="utf-8") as f:
    f.write(OPS_ADD)
with io.open(REC, "a", encoding="utf-8") as f:
    f.write(REC_ADD)

print("ops  :", os.path.getsize(OPS), "B")
print("record:", os.path.getsize(REC), "B")
