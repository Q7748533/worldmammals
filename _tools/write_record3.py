# -*- coding: utf-8 -*-
"""Record the verification loop: what was fixed, how it was proven, how it stays fixed."""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8")

OPS = r"D:\雷达\memory\worldmammals.md"
REC = r"D:\雷达\图谱项目_交付记录.md"

VERIFY_BLOCK = """## 验证命令

```
python _tools\\build_dist.py            # 构建 + 闸门（必须 RESULT: PASS）
python _tools\\deploy_watch.py          # 触发 Pages 构建、等完、按爬虫视角验上线
python _tools\\verify_seo_live.py       # 线上逐页核对 canonical/title/JSON-LD/og/time
python _tools\\verify_html_urls.py      # .html 事故的四项核对（页面/sitemap/308/规范地址）
python _tools\\verify_no_html_urls.py   # 专扫绝对 URL 里的 .html（上次漏检过的那类）
python _tools\\test_gate_catches.py     # 反向验证：注入回归，确认闸门会拦
python _tools\\probe_pages.py           # 看 .html 的 308 行为
python _tools\\probe_headers.py         # 确认没有 x-robots-tag: noindex
```

**修 bug 的规矩**：修完必须跑 `verify_*.py` 在线上确认，再跑 `test_gate_catches.py`
确认闸门能拦住同一个 bug 回来。只改代码不算修好。
"""

REC_ADD = """

### 8.9 修复的闭环（2026-12-02 复验）

用户追问"那个事故修复了吗"，所以补了这一节：把"改了"变成"验过了，而且改回去会被拦"。

**a. 四项线上核对**（`_tools/verify_html_urls.py`，抓的是线上 HTML，不是本地文件）

| 检查 | 结果 |
|---|---|
| 每页 HTML 里残留的 `.html` 引用 | `/` 0、`/method` 0、`/species/panthera-tigris` 0 |
| canonical 与 og:url 是否一致 | 三页全部一致，都无扩展名 |
| sitemap 列出的 URL | `/`、`/method`、`/species/panthera-tigris`，三条都不带 `.html` |
| 旧地址是否跳到规范地址 | `/method.html` 308→`/method`；`/species/panthera-tigris.html` 308→`/species/panthera-tigris`；`/index.html` 308→`/` |
| 规范地址本身 | 三页全 200，canonical 自指 |

**b. 一次漏检，补了一次**

第一次核对把 `http` 开头的命中过滤掉了，等于漏掉了最该查的三处：`og:url`、
JSON-LD 的 `@id`（`...panthera-tigris.html#page`）、Pinterest 分享链接里的 `url=` 参数。
单独写 `verify_no_html_urls.py` 用 `worldmammals\\.com[^"\\s<]*\\.html` 重扫，三页各 0 处。

这条经验比结论重要：**"我在源码里全改了"和"线上真的没有了"是两件事**，
而过滤条件本身就会制造假阴性。

**c. 反向验证：闸门真的会拦**

把 `dist` 复制成临时副本，只把 `/method` 的 canonical 改回 `.html`，跑闸门：

```
X SEO/S09   canonical path '/method.html' does not match the canonical URL ('/method')
X SEO/S09b  canonical ends in .html, but the host 308-redirects that to '/method'
RESULT: BLOCKED   exit code: 1
```

两条规则都命中，构建被拦。临时副本用完即删，不进仓库。
这一步把"修好"升级成"修好且不会悄悄回来"——没有它，下次有人手写一个 canonical
就又回到原点，而这个错误在页面上完全看不出来。

**d. 旧链接没有损失**

之前已经发出去的 `.html` 地址仍然 308 跳到规范地址。308 是永久重定向，权重会传递，
所以历史外链不亏；只是从今往后我们自己不再往跳转地址上指。

**e. 落地成规矩**

`memory/worldmammals.md` 的「URL 规范」「验证命令」两节写了两条硬要求：
canonical/og/sitemap/JSON-LD/站内链接一律无扩展名；修完 bug 必须跑 `verify_*.py`
在线上确认，再跑 `test_gate_catches.py` 确认闸门能拦住同一个 bug 回来。
"""

# --- rewrite the verification-command section of the ops file ---
ops = io.open(OPS, encoding="utf-8").read()
marker = "## 验证命令"
if marker in ops:
    ops = ops[:ops.index(marker)]
io.open(OPS, "w", encoding="utf-8").write(ops.rstrip() + "\n\n" + VERIFY_BLOCK)

io.open(REC, "a", encoding="utf-8").write(REC_ADD)

print("ops   :", os.path.getsize(OPS), "B")
print("record:", os.path.getsize(REC), "B")
