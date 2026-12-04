#!/usr/bin/env python3
"""素材采集：从 Wikimedia Commons 获取自由许可家居摄影，压缩为站内 WebP，生成署名清单。

用法: python3 tools/fetch_assets.py [--force]
- 仅作者侧运行一次（或换素材时重跑）；线上站点不依赖本脚本、不依赖外网。
- 所有图片的作者 / 许可证 / 原图页 / 许可证 URL 均取自 Commons API 的 extmetadata，
  写入 content/assets/manifest.json 与 ATTRIBUTION.md，供逐 SKU 署名。
"""
import argparse
import html
import io
import json
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent.parent
ASSETS = HERE / "content" / "assets"
IMGDIR = ASSETS / "img"
UA = "WebEffectsRepoAssetBot/0.1 (static demo site; asset research)"

# key -> Wikimedia Commons 文件名。全部为自由许可：CC0 / CC BY 2.0。
SOURCES = {
    "chair-ebony":   "File:Black Eames Style Chair (Unsplash).jpg",
    "chair-basket":  "File:Minimalist Basket Chair (Unsplash).jpg",
    "chair-wire":    "File:White room decoration (Unsplash).jpg",
    "chair-detail":  "File:A seat at the table (Unsplash).jpg",
    "room-loft":     "File:Minimal creative interior (Unsplash).jpg",
    "room-white":    "File:White minimal interior (Unsplash).jpg",
    "room-blue":     "File:Living room (Unsplash).jpg",
    "room-sun":      "File:Furnitures in the sunlight (Unsplash).jpg",
    "room-sofa":     "File:Cozy interior with a sofa (Unsplash).jpg",
    "table-round":   "File:Round table in a bright room (Unsplash).jpg",
    "table-oak":     "File:Wooden table and chairs (Unsplash).jpg",
    "wood-grain":    "File:Pressed pine wood grain and texture close up.jpg",
    "vase":          "File:Minimal flower vase (Unsplash).jpg",
    "lamp-white":    "File:Bulb in white lamp and room (Unsplash).jpg",
    "lamp-warm":     "File:Warm light in the dining room (Unsplash).jpg",
    "craft":         "File:Craftsman shaping wooden details in workshop closeup.jpg",
    "sofa-red":      "File:Coffee tables in front of a comfy sofa (Unsplash).jpg",
    "corner-green":  "File:Green living room corner (Unsplash).jpg",
}

MAX_W = 1280
QUALITY = 76


def api(params):
    q = {"format": "json", "formatversion": "2", **params}
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)
    out = subprocess.run(["curl", "-sS", "-m", "40", "-A", UA, url],
                         capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except Exception as exc:
        raise RuntimeError("Commons API 返回非 JSON: %r" % out[:120]) from exc


def curl_bytes(url):
    r = subprocess.run(["curl", "-sS", "-L", "-m", "90", "-A", UA, url], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError("下载失败 %s: %s" % (url, r.stderr.decode("utf-8", "ignore")[:120]))
    return r.stdout


def clean(value):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(value or ""))).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    IMGDIR.mkdir(parents=True, exist_ok=True)

    manifest = {}
    for key, title in SOURCES.items():
        target = IMGDIR / (key + ".webp")
        d = api({"action": "query", "titles": title, "prop": "imageinfo",
                 "iiprop": "url|size|extmetadata", "iiurlwidth": str(MAX_W)})
        pages = d.get("query", {}).get("pages", [])
        if not pages or "imageinfo" not in pages[0]:
            raise RuntimeError("Commons 找不到文件: %s" % title)
        ii = pages[0]["imageinfo"][0]
        em = ii.get("extmetadata", {})
        lic = clean(em.get("LicenseShortName", {}).get("value"))
        if not any(x in lic for x in ("CC0", "CC BY", "Public domain", "No restrictions")):
            raise RuntimeError("许可证不是自由许可，拒绝使用: %s (%s)" % (title, lic))
        rec = {
            "key": key,
            "file": "content/assets/img/%s.webp" % key,
            "site_path": "/assets/img/%s.webp" % key,
            "title": title.replace("File:", ""),
            "creator": clean(em.get("Artist", {}).get("value")),
            "license": lic,
            "license_url": clean(em.get("LicenseUrl", {}).get("value")),
            "source_page": ii.get("descriptionurl", ""),
            "original_url": ii.get("url", ""),
            "original_size": [ii.get("width"), ii.get("height")],
            "credit": "%s / %s / Wikimedia Commons" % (clean(em.get("Artist", {}).get("value")), lic),
        }
        if args.force or not target.exists():
            raw = curl_bytes(ii.get("thumburl") or ii.get("url"))
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            if im.width > MAX_W:
                im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
            im.save(target, "WEBP", quality=QUALITY, method=6)
        rec["width"], rec["height"] = Image.open(target).size
        rec["bytes"] = target.stat().st_size
        manifest[key] = rec
        print("OK  %-16s %4dx%-4d %6.1f KB  %-12s %s" % (
            key, rec["width"], rec["height"], rec["bytes"] / 1024, lic, rec["creator"][:30]))

    (ASSETS / "manifest.json").write_text(
        json.dumps({"schema_version": "1.1", "source": "Wikimedia Commons",
                    "policy": "自由许可素材（CC0 / CC BY 2.0）；逐 SKU 在 demo.json 的 assets[] 声明并署名",
                    "assets": manifest}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 图片素材署名 / Image Attribution",
        "",
        "本站全部照片来自 Wikimedia Commons，均为自由许可（CC0 或 CC BY 2.0）。",
        "CC0 法律上不要求署名，本站仍逐图列明作者与来源；CC BY 2.0 依许可要求署名并给出许可证链接。",
        "图片仅作本站效果演示，与图中品牌、产品无关；未使用宜家官网图片或其商标资产。",
        "",
        "| 站点文件 | 画面 | 作者 | 许可证 | 原图页 |",
        "|---|---|---|---|---|",
    ]
    for k, r in manifest.items():
        lines.append("| `%s` | %s | %s | [%s](%s) | [Commons 文件页](%s) |" % (
            r["site_path"], r["title"], r["creator"], r["license"],
            r["license_url"] or "https://creativecommons.org/publicdomain/zero/1.0/", r["source_page"]))
    lines += ["", "结构化署名见 `/assets/manifest.json` 与 `/attribution.json`；",
              "每个 SKU 用到的图片另在 `demo.json` 的 `assets[]` 与 AI 视图详情页逐项声明。", ""]
    (ASSETS / "ATTRIBUTION.md").write_text("\n".join(lines), encoding="utf-8")
    print("\nOK: %d 张素材 -> %s" % (len(manifest), IMGDIR))
    print("   manifest: content/assets/manifest.json")
    print("   credits : content/assets/ATTRIBUTION.md")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("FETCH FAILED: %s" % e, file=sys.stderr)
        sys.exit(1)
