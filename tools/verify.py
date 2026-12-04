#!/usr/bin/env python3
"""PRD §9 验收脚本（文件层）。用法: python3 tools/verify.py dist"""
import json
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
index_doc = json.loads((root / "index.json").read_text(encoding="utf-8"))
skus = index_doc["skus"]
llms = (root / "llms.txt").read_text(encoding="utf-8")
sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
robots = (root / "robots.txt").read_text(encoding="utf-8")
human_index = (root / "index.html").read_text(encoding="utf-8")
ai_index = (root / "ai" / "index.html").read_text(encoding="utf-8")
errs = []

# PRD v0.2：schema 1.1 与素材署名层
if index_doc.get("schema_version") != "1.1":
    errs.append("index.json 不是 schema 1.1")
if sorted(s.get("order") for s in skus) != list(range(1, len(skus) + 1)):
    errs.append("order 不是 1..N 的连续序列")
for f in ("attribution.md", "attribution.json", "assets/manifest.json"):
    if not (root / f).exists():
        errs.append("缺署名产物 %s" % f)
if (root / "assets" / "manifest.json").exists():
    manifest = json.loads((root / "assets" / "manifest.json").read_text(encoding="utf-8"))["assets"]
    for k, rec in manifest.items():
        if not (root / rec["site_path"].lstrip("/")).exists():
            errs.append("署名声明的图片不存在: %s" % k)
        if not rec.get("creator") or not rec.get("license") or not rec.get("source_page"):
            errs.append("素材 %s 缺作者 / 许可证 / 原图页" % k)
else:
    manifest = {}
if "attribution.md" not in llms or "attribution.json" not in llms:
    errs.append("llms.txt 未指向全站署名")

# §9 #10 爬虫放行
if re.search(r"Disallow:\s*/ai", robots):
    errs.append("robots.txt 禁止了 /ai/")
for bot in ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended", "CCBot", "Applebot-Extended", "Bytespider"):
    if bot not in robots:
        errs.append("robots.txt 未声明 %s" % bot)
if "Sitemap:" not in robots:
    errs.append("robots.txt 未声明 Sitemap")
if "noindex" in (human_index + ai_index).lower():
    errs.append("页面含 noindex")

# §9 #5、#6 双视图对照与默认视图
def id_list(text):
    return re.findall(r'data-id="([^"]+)"', text)

if id_list(human_index) != id_list(ai_index):
    errs.append("两版 data-id 集合或顺序不一致")
if 'data-view="human"' not in human_index:
    errs.append("首页默认视图不是 human")
if 'data-view="ai"' not in ai_index:
    errs.append("AI 版首页初值不是 ai")

# §9 #7 人视图纯净：逐卡检查「渲染后可见文本」，不看 data-* 属性等机器用标记
BANNED = ("clip-path", "trigger", "states", "slot=", "source.html", "prompt.md",
          "原理", "参数", "适配", "实现要点", "术语解释", "assets[]", "license")
for card in human_index.split('<article class="sku"')[1:]:
    if 'data-layer="human"' not in card:
        continue
    seg = card.split('data-layer="human"', 1)[1].split('data-layer="ai"', 1)[0]
    visible = re.sub(r"<[^>]+>", " ", seg)
    for banned in BANNED:
        if banned in visible:
            errs.append("人视图卡片出现禁用内容: %s" % banned)
            break

# 人视图层级：专业名词在上、人话描述在下，且两句文案都必须保留
for s in skus:
    m = re.search(r'<article class="sku" data-id="%s".*?</article>' % re.escape(s["slug"]),
                  human_index, re.S)
    if not m:
        errs.append("%s: 首页卡片墙找不到该卡片" % s["slug"])
        continue
    hseg = m.group(0).split('data-layer="human"', 1)[-1].split('data-layer="ai"', 1)[0]
    if s["name_term"] not in hseg or s["name_human"] not in hseg:
        errs.append("%s: 卡片人视图缺专业名词或人话描述" % s["slug"])
    t, o = hseg.find('class="term-name"'), hseg.find('class="one-liner"')
    if not (0 <= t < o):
        errs.append("%s: 卡片人视图专业名词未在人话描述上方" % s["slug"])

    detail = (root / "sku" / s["slug"] / "index.html").read_text(encoding="utf-8")
    if s["name_term"] not in detail or s["name_human"] not in detail:
        errs.append("%s: 详情页人视图缺专业名词或人话描述" % s["slug"])
    t, o = detail.find('class="term-name"'), detail.find('class="one-liner"')
    if not (0 <= t < o):
        errs.append("%s: 详情页人视图专业名词未在人话描述上方" % s["slug"])

for s in skus:
    slug, ai_url = s["slug"], s["urls"]["ai"]
    ai_page = root / ai_url.lstrip("/") / "index.html"
    human_page = root / s["urls"]["human"].lstrip("/") / "index.html"
    base = root / "sku" / slug

    if not ai_page.exists():
        errs.append("%s: 缺 AI 版静态页" % slug)
    if not human_page.exists():
        errs.append("%s: 缺人版静态页" % slug)
    if ai_url not in llms:
        errs.append("%s: llms.txt 未指向 ai_url" % slug)
    if ai_url not in sitemap:
        errs.append("%s: sitemap 未收录 ai_url" % slug)
    if s["urls"]["human"] not in sitemap:
        errs.append("%s: sitemap 未收录人版 URL" % slug)
    for link in (s["urls"]["json"], "/sku/%s/source.html" % slug, "/sku/%s/prompt.md" % slug):
        if link not in llms:
            errs.append("%s: llms.txt 缺借鉴资产链接 %s" % (slug, link))

    if ai_page.exists():
        text = ai_page.read_text(encoding="utf-8")
        if 'data-id="%s"' % slug not in text and "<table>" not in text:
            errs.append("%s: AI 版详情缺结构化字段表" % slug)
        for field in ("aliases", "ai.slot", "states.on", "use_when", "not_when", "license"):
            if field not in text:
                errs.append("%s: AI 版详情缺字段 %s" % (slug, field))
        if "prompt_text 全文" not in text:
            errs.append("%s: AI 版详情缺提示词全文" % slug)
        if '<link rel="canonical" href="%s">' % s["urls"]["human"] not in text:
            errs.append("%s: AI 版缺 canonical" % slug)

    if human_page.exists():
        text = human_page.read_text(encoding="utf-8")
        if ai_url not in text:
            errs.append("%s: 人版缺 rel=alternate / 机器可读链接" % slug)
        if 'type="application/json" href="%s"' % s["urls"]["json"] not in text:
            errs.append("%s: 人版缺 demo.json alternate" % slug)
        if '<link rel="canonical" href="%s">' % s["urls"]["human"] not in text:
            errs.append("%s: 人版缺 canonical" % slug)
        if "SoftwareSourceCode" not in text or "sameAs" not in text:
            errs.append("%s: 人版缺 JSON-LD" % slug)

    # §9 #8 借鉴资产
    for need in ("demo.html", "source.html", "prompt.md", "demo.json"):
        if not (base / need).exists():
            errs.append("%s: 缺 %s" % (slug, need))
    if (base / "demo.html").exists() and "<link" in (base / "demo.html").read_text(encoding="utf-8"):
        errs.append("%s: demo.html 非单文件" % slug)

    # 列表页每卡 data-ai-url
    if 'data-ai-url="%s"' % ai_url not in human_index:
        errs.append("%s: 列表页缺 data-ai-url" % slug)

    # PRD v0.2：素材引用、署名直出、顺序
    if not s.get("assets") or not s.get("journey"):
        errs.append("%s: index.json 缺 assets / journey" % slug)
    demo_text = (base / "demo.html").read_text(encoding="utf-8")
    used = set(re.findall(r"\.\./\.\./assets/img/([a-z0-9-]+)\.webp", demo_text))
    if used != set(s.get("assets", [])):
        errs.append("%s: demo.html 实际用图与 demo.json assets 不一致" % slug)
    for k in used:
        if not (root / "assets" / "img" / (k + ".webp")).exists():
            errs.append("%s: dist 缺图片 assets/img/%s.webp" % (slug, k))
    if ai_page.exists():
        t = ai_page.read_text(encoding="utf-8")
        if 'class="attrib"' not in t or "图片署名 assets[]" not in t:
            errs.append("%s: AI 版缺逐图署名表" % slug)
        for k in used:
            if ("/assets/img/%s.webp" % k) not in t:
                errs.append("%s: AI 版署名表缺 %s" % (slug, k))

    # PRD-v0.2 §9 #11/#12：实例链接落位与字段（首期均为空态）
    ex = s.get("examples", [])
    for e in ex:
        if not all(k in e for k in ("site", "url", "note", "captured_at", "status")):
            errs.append("%s: examples 条目字段不全" % slug)
    if human_page.exists():
        ht = human_page.read_text(encoding="utf-8")
        if ex and 'id="examples"' not in ht:
            errs.append("%s: 有案例但详情页缺 #examples 实例区" % slug)
        if not ex and 'id="examples"' in ht:
            errs.append("%s: 空态不应渲染 #examples 死入口" % slug)
        for e in ex:
            if 'rel="noopener noreferrer nofollow"' not in ht:
                errs.append("%s: 案例外链缺 rel 安全属性" % slug)
                break
if 'id="examples"' in human_index:
    errs.append("首页卡片墙出现 #examples，违反 PRD-v0.2 §2.3")

# §9 #4 索引一致
ai_pages = len(list((root / "sku").glob("*/ai/index.html")))
human_pages = len(list((root / "sku").glob("*/index.html")))
if not (len(skus) == ai_pages == human_pages):
    errs.append("索引数不一致: index=%d ai=%d human=%d" % (len(skus), ai_pages, human_pages))
if not (root / "ai" / "mapping.json").exists():
    errs.append("缺 ai/mapping.json")
else:
    mapping = json.loads((root / "ai" / "mapping.json").read_text(encoding="utf-8"))
    if len(mapping["mapping"]) != len(skus):
        errs.append("mapping.json 覆盖数不一致")

if errs:
    print("\n".join("FAIL " + e for e in errs))
    print("总计 %d 项未通过" % len(errs))
    sys.exit(1)
print("OK: %d 个 SKU 全部通过 PRD §9 文件层验收" % len(skus))
