#!/usr/bin/env python3
"""作者侧预处理：把共用品牌 kit 内联进每份模板，产出单文件 demo.html。

用法: python3 tools/prepare_demos.py
- 只在作者侧运行（改模板 / 换素材时）；线上站点不依赖本脚本。
- 产物 content/sku/<slug>/demo.html 不含任何外链、不含构建期依赖，可直接打开。
- 图片以站内相对路径 ../../assets/img/<key>.webp 引用，作者目录与 dist 目录同构。
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CONTENT = HERE / "content"
BRAND = CONTENT / "brand"
TEMPLATES = CONTENT / "templates"
SKU = CONTENT / "sku"
MANIFEST = CONTENT / "assets" / "manifest.json"


def main():
    kit_css = (BRAND / "kit.css").read_text(encoding="utf-8")
    kit_js = (BRAND / "kit.js").read_text(encoding="utf-8")
    known = set(json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"])
    files = sorted(TEMPLATES.glob("*.html"))
    if not files:
        print("PREPARE FAILED: content/templates/ 下没有模板", file=sys.stderr)
        sys.exit(1)

    errors = []
    for tpl in files:
        slug = tpl.stem
        text = tpl.read_text(encoding="utf-8")
        if "{{KIT_CSS}}" not in text or "{{KIT_JS}}" not in text:
            errors.append("%s: 缺 KIT 占位符" % slug)
            continue
        text = text.replace("{{KIT_CSS}}", "<style>\n" + kit_css + "\n</style>")
        text = text.replace("{{KIT_JS}}", "<script>\n" + kit_js + "\n</script>")
        refs = set(re.findall(r"\.\./\.\./assets/img/([a-z0-9-]+)\.webp", text))
        missing = refs - known
        if missing:
            errors.append("%s: 引用了不存在的素材 %s" % (slug, sorted(missing)))
        for r in refs:
            if not (CONTENT / "assets" / "img" / (r + ".webp")).exists():
                errors.append("%s: 本地缺图 assets/img/%s.webp" % (slug, r))
        out = SKU / slug
        out.mkdir(parents=True, exist_ok=True)
        (out / "demo.html").write_text(text, encoding="utf-8")
        print("OK  %-20s %5d bytes  images=%d (%s)" % (
            slug, len(text.encode("utf-8")), len(refs), ",".join(sorted(refs)) or "-"))

    if errors:
        for e in errors:
            print("FAIL " + e, file=sys.stderr)
        sys.exit(1)
    print("\nOK: %d 份 demo.html 已生成" % len(files))


if __name__ == "__main__":
    main()
