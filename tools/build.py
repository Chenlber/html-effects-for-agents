#!/usr/bin/env python3
"""网页特效仓库构建脚本。

唯一数据源 = content/sku/<slug>/demo.json。
所有展示页、详情页与索引一律构建生成，禁止手工维护。
数据契约: schema_version 1.1（PRD v0.2）——新增 assets[] / order / journey。
用法: python3 tools/build.py [--site-url http://host:port] [--out dist] [--content content]
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
TOP_FIELDS = [
    "schema_version", "id", "slug", "name_term", "name_human", "aliases",
    "human", "ai", "source_url", "prompt_url", "prompt_text", "license",
    "assets", "order", "journey", "viewport", "published_at", "updated_at", "urls",
]
AI_BOTS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot",
    "Google-Extended", "Applebot-Extended", "CCBot", "Bytespider",
]

STYLE_CSS = r"""
:root{--paper:#f2ede4;--card:#fbf8f1;--ink:#222a26;--ink2:#6c736c;--line:rgba(34,42,38,.16);--vermilion:#b4503a;--green:#2f453c;--wood:#b08b62;--font:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--font);-webkit-font-smoothing:antialiased}
.paper-grid{position:fixed;inset:0;z-index:-1;pointer-events:none;background-image:linear-gradient(to right,rgba(34,42,38,.04) 1px,transparent 1px),linear-gradient(to bottom,rgba(34,42,38,.04) 1px,transparent 1px);background-size:38px 38px}
.wrap{max-width:1280px;margin:0 auto;padding:0 32px}
.mast{padding:42px 0 24px;border-bottom:1px solid var(--line)}
.brand{font-size:32px;letter-spacing:.16em}
.brand small{display:block;margin-top:6px;font-size:10px;letter-spacing:.4em;color:var(--ink2)}
.tagline{margin:16px 0 0;font-size:13px;line-height:1.8;color:var(--ink2)}
.controls{display:flex;gap:9px;flex-wrap:wrap;align-items:center;margin-top:22px}
.btn{padding:8px 14px;border:1px solid var(--line);border-radius:999px;background:transparent;color:var(--ink2);font-family:var(--font);font-size:12px;cursor:pointer;text-decoration:none;display:inline-block}
.btn:hover{border-color:var(--ink2)}
.btn.on{background:var(--green);border-color:var(--green);color:#f7f3ea}
.sep{width:1px;height:20px;background:var(--line);margin:0 6px}
.style-filter{display:inline-flex;gap:8px;align-items:center;font-size:11px;color:var(--ink2)}
.slot-filter{display:none;gap:8px;align-items:center;font-size:11px;color:var(--ink2)}
html[data-view="ai"] .style-filter{display:none}
html[data-view="ai"] .slot-filter{display:inline-flex}
.wall{display:grid;grid-template-columns:repeat(auto-fill,380px);gap:24px;padding:32px 0 76px;justify-content:start;align-items:start}
.sku{height:520px;position:relative;border:1px solid var(--line);border-radius:10px;background:var(--card);overflow:hidden;display:flex;flex-direction:column;transition:opacity .25s ease,box-shadow .25s ease}
.sku.dim{opacity:.28}
.sku.flash{box-shadow:0 0 0 3px var(--vermilion)}
.live{position:relative;flex:0 0 238px;height:238px;overflow:hidden;background:#e9e2d5}
.live iframe{display:block;width:1440px;height:900px;border:0;transform:scale(.26389);transform-origin:top left}
.live-hit{position:absolute;inset:0;z-index:3;display:block}
.live-tag{position:absolute;right:10px;top:10px;z-index:2;padding:4px 9px;border-radius:999px;background:rgba(34,42,38,.72);color:#f2ede4;font-size:10px;letter-spacing:.1em;pointer-events:none}
[data-layer="human"]{flex:1;padding:18px;display:flex;flex-direction:column;gap:14px}
html[data-view="human"] [data-layer="ai"]{display:none}
html[data-view="ai"] [data-layer="human"]{display:none}
.term-line{display:flex;flex-direction:column;gap:5px}
.term-name{font-size:11px;letter-spacing:.16em;font-weight:700;color:var(--ink2)}
.one-liner{font-size:17px;line-height:1.6;letter-spacing:.02em}
.human-foot{margin-top:auto;display:flex;align-items:center;justify-content:space-between;gap:10px}
.style-tag{padding:4px 10px;border:1px solid var(--line);border-radius:999px;font-size:11px;color:var(--ink2)}
.copy-btn{padding:8px 14px;border:1px solid var(--vermilion);border-radius:999px;background:transparent;color:var(--vermilion);font-family:var(--font);font-size:12px;cursor:pointer}
.copy-btn:hover{background:var(--vermilion);color:#fff}
.copy-btn[data-state="fail"]{border-color:var(--ink2);color:var(--ink2)}
.copy-fallback{position:fixed;inset:0;z-index:99;display:grid;place-items:center;background:rgba(24,30,27,.58);padding:24px}
.copy-fallback-inner{width:min(720px,100%);max-height:88vh;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:24px;box-shadow:0 24px 70px rgba(24,30,27,.28)}
.copy-fallback h3{margin:0 0 8px;font-size:16px;font-weight:500}
.copy-fallback p{margin:0 0 14px;font-size:12px;line-height:1.7;color:var(--ink2)}
.copy-fallback textarea{width:100%;height:280px;resize:vertical;padding:12px;border:1px solid var(--line);border-radius:8px;background:#fffdf8;color:var(--ink);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;line-height:1.75}
.copy-fallback-actions{display:flex;justify-content:flex-end;margin-top:14px}
.copy-fallback-actions button{padding:8px 18px;border:1px solid var(--line);border-radius:999px;background:transparent;color:var(--ink);font-family:var(--font);font-size:12px;cursor:pointer}
[data-layer="ai"]{flex:1;overflow:auto;padding:16px 18px;font-size:11.5px;line-height:1.65}
[data-layer="ai"] h3{margin:0 0 10px;font-size:13px;font-weight:500;letter-spacing:.08em}
.ai-grid{display:grid;grid-template-columns:96px 1fr;gap:6px 10px;margin:0}
.ai-grid dt{color:var(--green);font-size:11px}
.ai-grid dd{margin:0;word-break:break-word}
.ai-grid dd a{color:var(--vermilion);text-decoration:none;border-bottom:1px solid rgba(180,80,58,.4)}
.ai-block{margin-top:12px;padding-top:10px;border-top:1px dashed var(--line)}
.ai-block pre{margin:6px 0 0;white-space:pre-wrap;word-break:break-word;font-family:var(--font);font-size:11px;color:var(--ink2)}
.credits{margin:0;padding-left:16px}.credits li{margin-bottom:5px;line-height:1.6}
.ai-detail .credits{font-size:12px;line-height:1.9}
.attrib th{width:190px}
footer a{color:var(--vermilion)}
.examples-entry{position:fixed;right:18px;bottom:14px;z-index:20;font-size:11px;letter-spacing:.12em;color:var(--ink2);text-decoration:none;background:rgba(251,248,241,.94);padding:7px 14px;border:1px solid var(--line);border-radius:999px}
#examples{max-width:900px;margin:0 auto;padding:28px 32px 70px;font-size:13px;line-height:1.9}
#examples h2{font-size:17px;font-weight:500;margin:0 0 12px}
#examples ul{padding-left:20px}#examples a{color:var(--vermilion)}
#examples p{color:var(--ink2);font-size:11px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
footer{padding:26px 0 60px;border-top:1px solid var(--line);font-size:11px;line-height:1.8;color:var(--ink2)}
.detail-head{display:flex;align-items:center;gap:18px;height:82px;padding:12px 32px;border-bottom:1px solid var(--line)}
.detail-head .back{font-size:12px;color:var(--ink2);text-decoration:none}
.detail-title{display:flex;flex-direction:column;gap:3px}
.detail-title .one-liner{font-size:15px}
.detail-head .copy-btn{margin-left:auto}
.full-demo{display:block;width:100%;height:calc(100vh - 82px);border:0}
.ai-detail{max-width:900px;margin:0 auto;padding:40px 32px 90px;font-size:13px;line-height:1.8}
.ai-detail h1{font-size:24px;font-weight:500;margin:0 0 6px}
.ai-detail .meta{color:var(--ink2);font-size:12px;margin-bottom:28px}
.ai-detail table{width:100%;border-collapse:collapse;margin-bottom:26px}
.ai-detail th,.ai-detail td{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--line);font-size:12.5px}
.ai-detail th{width:150px;color:var(--green);font-weight:400}
.ai-detail pre{white-space:pre-wrap;word-break:break-word;padding:16px;border:1px solid var(--line);border-radius:8px;background:var(--card);font-family:var(--font);font-size:12px;line-height:1.8}
.ai-detail a{color:var(--vermilion)}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition-duration:.001ms!important;animation-duration:.001ms!important}}
"""

APP_JS = r"""
(function(){
  'use strict';
  var root=document.documentElement;
  var params=new URLSearchParams(location.search);
  var initial=params.get('view');

  function setView(next,write){
    root.setAttribute('data-view',next);
    [].slice.call(document.querySelectorAll('[data-set-view]')).forEach(function(b){
      b.classList.toggle('on',b.getAttribute('data-set-view')===next);
    });
    if(write){
      var u=new URL(location.href);
      if(next==='ai') u.searchParams.set('view','ai'); else u.searchParams.delete('view');
      history.replaceState(null,'',u.toString());
    }
  }
  if(initial==='ai'||initial==='human') setView(initial,false);

  var prompts={};
  var pd=document.getElementById('prompt-data');
  if(pd){ try{ prompts=JSON.parse(pd.textContent); }catch(e){ console.warn('prompt-data 解析失败，将回退到 prompt.md'); } }

  /* 剪贴板兼容：本站在 http 下不是安全上下文，navigator.clipboard 常常不存在。
     v0.1 只在 clipboard API 存在的分支里做事，导致 HTTP 站点点击后静默无反应。
     现在按「Async Clipboard -> execCommand -> 手动复制弹层」三级回退，任何情况都有反馈。 */
  function legacyCopy(text){
    var ta=document.createElement('textarea');
    ta.value=text; ta.setAttribute('readonly','');
    ta.style.cssText='position:fixed;top:-1000px;left:-1000px;opacity:0';
    document.body.appendChild(ta);
    var sel=window.getSelection(), prior=(sel&&sel.rangeCount)?sel.getRangeAt(0):null;
    ta.focus(); ta.select();
    try{ ta.setSelectionRange(0,text.length); }catch(e){}
    var ok=false;
    try{ ok=document.execCommand('copy'); }catch(e){ ok=false; }
    document.body.removeChild(ta);
    if(prior&&sel){ try{ sel.removeAllRanges(); sel.addRange(prior); }catch(e){} }
    return ok;
  }
  function writeClipboard(text){
    if(window.isSecureContext&&navigator.clipboard&&navigator.clipboard.writeText){
      return navigator.clipboard.writeText(text).catch(function(){
        return legacyCopy(text)?Promise.resolve():Promise.reject(new Error('copy failed'));
      });
    }
    return legacyCopy(text)?Promise.resolve():Promise.reject(new Error('copy failed'));
  }
  function feedback(btn,label,state){
    if(!btn) return;
    if(!btn.getAttribute('data-label')) btn.setAttribute('data-label',btn.textContent);
    btn.textContent=label;
    if(state) btn.setAttribute('data-state',state); else btn.removeAttribute('data-state');
    clearTimeout(btn._copyTimer);
    btn._copyTimer=setTimeout(function(){
      btn.textContent=btn.getAttribute('data-label'); btn.removeAttribute('data-state');
    },5000);
  }
  function showManual(text){
    var old=document.getElementById('prompt-fallback');
    if(old) old.parentNode.removeChild(old);
    var box=document.createElement('div');
    box.id='prompt-fallback'; box.className='copy-fallback';
    box.innerHTML='<div class="copy-fallback-inner"><h3>手动复制提示词</h3>'+
      '<p>当前浏览器不允许自动写入剪贴板。下面已全选，按 ⌘C / Ctrl+C 即可复制全文。</p>'+
      '<textarea readonly></textarea><div class="copy-fallback-actions">'+
      '<button type="button" data-fallback-close>关闭</button></div></div>';
    document.body.appendChild(box);
    var ta=box.querySelector('textarea'); ta.value=text; ta.focus(); ta.select();
    box.addEventListener('click',function(e){
      if(e.target===box||(e.target.closest&&e.target.closest('[data-fallback-close]'))) box.parentNode.removeChild(box);
    });
  }
  function copyPrompt(slug,btn){
    var url=btn?btn.getAttribute('data-prompt-url'):null;
    var run=function(text){
      if(!text){ feedback(btn,'提示词不可用','fail'); return; }
      writeClipboard(text).then(
        function(){ feedback(btn,'已复制'); },
        function(){ feedback(btn,'请手动复制','fail'); showManual(text); }
      );
    };
    if(prompts[slug]){ run(prompts[slug]); return; }
    if(url){
      fetch(url,{credentials:'omit'}).then(function(r){ return r.ok?r.text():Promise.reject(new Error(r.status)); })
        .then(run,function(){ run(''); });
    } else run('');
  }

  var io=null;
  if('IntersectionObserver' in window){
    io=new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        var f=e.target;
        if(e.isIntersecting){
          if(!f.getAttribute('src')&&f.getAttribute('data-src')) f.src=f.getAttribute('data-src');
          try{ f.contentWindow.postMessage('demo:play','*'); }catch(err){}
        }else{
          try{ f.contentWindow.postMessage('demo:pause','*'); }catch(err){}
        }
      });
    },{rootMargin:'160px 0px',threshold:0});
  }
  [].slice.call(document.querySelectorAll('iframe[data-src]')).forEach(function(f){ if(io) io.observe(f); else f.src=f.getAttribute('data-src'); });

  function flash(el){
    el.classList.add('flash');
    setTimeout(function(){el.classList.remove('flash');},1200);
  }
  function pickRandom(){
    var cards=[].slice.call(document.querySelectorAll('.sku'));
    if(!cards.length) return;
    var c=cards[Math.floor(Math.random()*cards.length)];
    c.scrollIntoView({block:'center'}); flash(c);
  }
  function pickNew(){
    var cards=[].slice.call(document.querySelectorAll('.sku')).sort(function(a,b){
      return (b.getAttribute('data-published')||'').localeCompare(a.getAttribute('data-published')||'');
    });
    if(!cards.length) return;
    cards[0].scrollIntoView({block:'center'}); flash(cards[0]);
  }
  function filterSlot(slot,btn){
    [].slice.call(document.querySelectorAll('[data-slot-filter]')).forEach(function(b){ b.classList.toggle('on',b===btn); });
    [].slice.call(document.querySelectorAll('.sku')).forEach(function(c){
      c.classList.toggle('dim', !!slot && c.getAttribute('data-slot')!==slot);
    });
  }

  document.addEventListener('click',function(e){
    var b=e.target.closest('[data-set-view]');
    if(b){ setView(b.getAttribute('data-set-view'),true); return; }
    var c=e.target.closest('[data-copy-prompt]');
    if(c){ copyPrompt(c.getAttribute('data-copy-prompt'),c); return; }
    var r=e.target.closest('[data-action]');
    if(r){
      var a=r.getAttribute('data-action');
      if(a==='random') pickRandom(); else if(a==='new') pickNew();
      return;
    }
    var s=e.target.closest('[data-slot-filter]');
    if(s){ filterSlot(s.getAttribute('data-slot-filter'),s); return; }
  });
})();
"""

# 静态资源版本指纹：内容变化即换 URL，避免浏览器缓存住旧脚本（复制提示词修复曾被旧缓存掩盖）
ASSET_V = hashlib.sha1((STYLE_CSS + APP_JS).encode("utf-8")).hexdigest()[:8]


def esc(s):
    return html.escape(str(s), quote=True)


def fail(msg):
    print("BUILD FAILED: " + msg, file=sys.stderr)
    sys.exit(1)


def validate(d, prompt_md, demo_html, slug, known_assets):
    for f in TOP_FIELDS:
        if f not in d:
            fail("%s: demo.json 缺字段 %s" % (slug, f))
    if d["schema_version"] != "1.1":
        fail("%s: schema_version 必须为 1.1（PRD v0.2）" % slug)
    if not SLUG_RE.match(d["slug"]):
        fail("%s: slug 不符合小写英文+连字符规则" % slug)
    if d["id"] != d["slug"] or d["slug"] != slug:
        fail("%s: id / slug / 目录名必须一致" % slug)
    for k in ("name_term", "name_human", "aliases", "human", "ai", "source_url",
              "prompt_url", "prompt_text", "license", "assets", "order", "journey",
              "viewport", "published_at", "updated_at", "urls"):
        if not d[k]:
            fail("%s: 字段 %s 不可为空" % (slug, k))
    expected = {
        "human": "/sku/%s/" % slug,
        "ai": "/sku/%s/ai/" % slug,
        "demo": "/sku/%s/demo.html" % slug,
        "json": "/sku/%s/demo.json" % slug,
    }
    if d["urls"] != expected:
        fail("%s: urls 四条与 slug 不一致，应为 %s" % (slug, expected))
    if d["human"].get("preview_url") != expected["demo"]:
        fail("%s: human.preview_url 必须等于 urls.demo" % slug)
    if d["source_url"] != "/sku/%s/source.html" % slug:
        fail("%s: source_url 不符" % slug)
    if d["prompt_url"] != "/sku/%s/prompt.md" % slug:
        fail("%s: prompt_url 不符" % slug)
    if d["viewport"] != "desktop-only":
        fail("%s: viewport 首期恒为 desktop-only" % slug)
    if d["prompt_text"].strip() != prompt_md.strip():
        fail("%s: prompt_text 与 prompt.md 不一致（禁止漂移）" % slug)
    for key in ("category_style", "one_liner"):
        if key not in d["human"]:
            fail("%s: human 缺 %s" % (slug, key))
    for key in ("slot", "trigger", "states", "visual_features", "use_when", "not_when"):
        if key not in d["ai"]:
            fail("%s: ai 缺 %s" % (slug, key))
    for key in ("initial", "on", "final"):
        if key not in d["ai"]["states"]:
            fail("%s: ai.states 缺 %s" % (slug, key))
    if re.search(r'(?:src|href)\s*=\s*["\']https?://', demo_html):
        fail("%s: demo.html 含外部依赖，违反零外部依赖约束" % slug)
    if "<link" in demo_html:
        fail("%s: demo.html 含 link 标签，违反单文件约束" % slug)
    if not isinstance(d["assets"], list) or not d["assets"]:
        fail("%s: assets 必须是非空数组（schema 1.1）" % slug)
    unknown = [k for k in d["assets"] if k not in known_assets]
    if unknown:
        fail("%s: assets 含未在 manifest.json 声明的素材 %s" % (slug, unknown))
    if not re.search(r"\.\./\.\./assets/img/[a-z0-9-]+\.webp", demo_html):
        fail("%s: demo.html 未引用任何站内图片素材" % slug)
    used = set(re.findall(r"\.\./\.\./assets/img/([a-z0-9-]+)\.webp", demo_html))
    if used != set(d["assets"]):
        fail("%s: demo.json assets%s 与 demo.html 实际引用%s 不一致" % (slug, set(d["assets"]), used))
    if not isinstance(d["order"], int) or not d["journey"]:
        fail("%s: order 必须为整数、journey 不可为空" % slug)
    # PRD-v0.2 §4.2 / §9 #12：examples[] 可选，但每条字段必须齐全
    examples = d.get("examples", [])
    if not isinstance(examples, list):
        fail("%s: examples 必须是数组" % slug)
    for e in examples:
        if not all(k in e for k in ("site", "url", "note", "captured_at", "status")):
            fail("%s: examples 条目缺 site/url/note/captured_at/status" % slug)
        if not re.match(r"^https?://", e["url"]):
            fail("%s: examples.url 必须是 http(s) 绝对地址" % slug)
        if e["status"] not in ("live", "archived"):
            fail("%s: examples.status 只能是 live / archived" % slug)


def check_examples(skus):
    """PRD-v0.2 §6：构建期对案例 URL 做健康检查，失效降为 archived（空数组时零网络请求）。"""
    import urllib.request
    for d in skus:
        for e in d.get("examples", []):
            if e["status"] != "live":
                continue
            try:
                req = urllib.request.Request(e["url"], method="HEAD",
                                            headers={"User-Agent": "WebEffectsRepoLinkCheck/1.0"})
                with urllib.request.urlopen(req, timeout=6) as r:
                    if r.status >= 400:
                        raise OSError("HTTP %s" % r.status)
            except Exception:
                e["status"] = "archived"
                print("  link archived: %s -> %s" % (d["slug"], e["url"]))


def render_examples_human(d):
    ex = [e for e in d.get("examples", [])]
    if not ex:
        return ""  # 空态：不渲染入口，避免点了没内容的死入口
    items = "".join(
        '<li><a href="%s" target="_blank" rel="noopener noreferrer nofollow">%s</a>%s</li>'
        % (esc(e["url"]), esc(e["site"]), "（历史案例）" if e["status"] == "archived" else "")
        for e in ex
    )
    return ('<a class="examples-entry" href="#examples">谁在用 →</a>'
            '<section id="examples"><h2>谁在用这个效果</h2><ul>%s</ul>'
            '<p>以上为人工采集核实的真实站点同类效果案例，非本站源码用户。</p></section>' % items)


def render_examples_ai(d):
    ex = d.get("examples", [])
    if not ex:
        return '<h2>实例链接 examples[]</h2><p>本 SKU 暂无采集案例（空态，详情页不渲染入口）。</p>'
    rows = "".join(
        '<tr><td>%s</td><td><a href="%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td></tr>'
        % (esc(e["site"]), esc(e["url"]), esc(e["url"]), esc(e["note"]),
           esc(e["captured_at"]), esc(e["status"]))
        for e in ex
    )
    return ('<h2>实例链接 examples[]</h2><table class="attrib">'
            '<tr><th>site</th><th>url</th><th>note</th><th>captured_at</th><th>status</th></tr>'
            + rows + '</table>')


def render_card(d, manifest):
    slug = d["slug"]
    ai = d["ai"]
    rows = [
        ("id / slug", esc(slug)),
        ("术语检索键", esc(d["name_term"])),
        ("别名", esc(" / ".join(d["aliases"]))),
        ("人话名", esc(d["name_human"])),
        ("风格区", esc(d["human"]["category_style"])),
        ("slot", esc(ai["slot"])),
        ("trigger", esc(ai["trigger"])),
        ("state · initial", esc(ai["states"]["initial"])),
        ("state · on", esc(ai["states"]["on"])),
        ("state · final", esc(ai["states"]["final"])),
        ("visual_features", esc(" / ".join(ai["visual_features"]))),
        ("use_when", esc(" / ".join(ai["use_when"]))),
        ("not_when", esc(" / ".join(ai["not_when"]))),
        ("order / journey", esc("%02d · %s" % (d["order"], d["journey"]))),
        ("assets", esc(" / ".join(d["assets"]))),
        ("viewport", esc(d["viewport"])),
        ("license", esc(d["license"])),
        ("published / updated", esc(d["published_at"] + " / " + d["updated_at"])),
    ]
    dl = "".join("<dt>%s</dt><dd>%s</dd>" % (k, v) for k, v in rows)
    links = (
        '<div class="ai-block">'
        '<h3>借鉴资产</h3>'
        '<dl class="ai-grid">'
        '<dt>demo.json</dt><dd><a href="%s">%s</a></dd>' % (d["urls"]["json"], d["urls"]["json"]) +
        '<dt>source.html</dt><dd><a href="%s">%s</a></dd>' % (d["source_url"], d["source_url"]) +
        '<dt>prompt.md</dt><dd><a href="%s">%s</a></dd>' % (d["prompt_url"], d["prompt_url"]) +
        '<dt>demo.html</dt><dd><a href="%s">%s</a></dd>' % (d["urls"]["demo"], d["urls"]["demo"]) +
        '<dt>AI 版</dt><dd><a href="%s">%s</a></dd>' % (d["urls"]["ai"], d["urls"]["ai"]) +
        '</dl></div>'
    )
    credits = "".join(
        '<li>%s — %s · <a href="%s">%s</a> · <a href="%s">原图页</a></li>'
        % (esc(manifest[k]["site_path"]), esc(manifest[k]["creator"]),
           esc(manifest[k]["license_url"]), esc(manifest[k]["license"]),
           esc(manifest[k]["source_page"]))
        for k in d["assets"]
    )
    links += ('<div class="ai-block"><h3>图片署名 assets[]</h3>'
              '<ul class="credits">%s</ul>'
              '<p><a href="/attribution.md">全站署名表</a> · <a href="/attribution.json">结构化署名</a></p></div>' % credits)
    return (
        '<article class="sku" data-id="%s" data-ai-url="%s" data-slot="%s" data-style="%s" data-published="%s">'
        % (esc(slug), esc(d["urls"]["ai"]), esc(ai["slot"]),
           esc(d["human"]["category_style"]), esc(d["published_at"])) +
        '<div class="live">'
        '<iframe data-src="%s" loading="lazy" scrolling="no" title="%s 实时演示"></iframe>'
        % (esc(d["urls"]["demo"]), esc(d["name_human"])) +
        '<span class="live-tag">常时实演</span>'
        '<a class="live-hit" href="%s" aria-label="打开整页演示"></a>' % esc(d["urls"]["human"]) +
        '</div>'
        '<div data-layer="human">'
        '<div class="term-line">'
        '<div class="term-name">%s</div>' % esc(d["name_term"]) +
        '<div class="one-liner">%s</div>' % esc(d["name_human"]) +
        '</div>'
        '<div class="human-foot">'
        '<span class="style-tag">%s</span>' % esc(d["human"]["category_style"]) +
        '<button class="copy-btn" type="button" data-copy-prompt="%s" data-prompt-url="%s">复制提示词</button>' % (esc(slug), esc(d["prompt_url"])) +
        '</div></div>'
        '<div data-layer="ai"><h3>%s · %s</h3><dl class="ai-grid">%s</dl>%s</div>'
        % (esc(slug), esc(d["name_term"]), dl, links) +
        '<a class="sr-only" rel="alternate" href="%s">AI view</a>' % esc(d["urls"]["ai"]) +
        '</article>'
    )


def render_index(skus, view, site, manifest):
    cards = "".join(render_card(d, manifest) for d in skus)
    # 转义 < 防止提示词里出现 </script> 提前闭合内联 JSON
    prompts = json.dumps({d["slug"]: d["prompt_text"] for d in skus}, ensure_ascii=False).replace("<", "\\u003c")
    styles = sorted({d["human"]["category_style"] for d in skus})
    slots = sorted({d["ai"]["slot"] for d in skus})
    alt = (
        '<link rel="canonical" href="%s/">' % site if view == "ai"
        else '<link rel="alternate" type="text/html" href="%s/ai/" title="AI view">' % site
    )
    style_tags = "".join('<span class="btn">%s</span>' % esc(s) for s in styles)
    slot_btns = '<button class="btn on" type="button" data-slot-filter="">全部</button>' + "".join(
        '<button class="btn" type="button" data-slot-filter="%s">%s</button>' % (esc(s), esc(s))
        for s in slots
    )
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "网页特效仓库",
        "numberOfItems": len(skus),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1,
             "name": d["name_human"],
             "url": site + d["urls"]["ai"]}
            for i, d in enumerate(skus)
        ],
    }, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN" data-view="{view}">
<head>
<meta charset="utf-8">
<title>网页特效仓库 · Web Effects Repository</title>
<meta name="description" content="AI native 网页特效款式库。看效果、挑一款、复制提示词拿走。">
{alt}
<link rel="alternate" type="application/json" href="{site}/index.json">
<link rel="stylesheet" href="/assets/style.css?v={ASSET_V}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<div class="paper-grid" aria-hidden="true"></div>
<div class="wrap">
  <header class="mast">
    <div class="brand">网页特效仓库<small>WEB EFFECTS REPOSITORY · SKU LIBRARY</small></div>
    <p class="tagline">看效果，挑一款，复制提示词拿走。</p>
    <div class="controls">
      <button class="btn {'on' if view == 'human' else ''}" type="button" data-set-view="human">人视图</button>
      <button class="btn {'on' if view == 'ai' else ''}" type="button" data-set-view="ai">AI 视图</button>
      <span class="sep"></span>
      <button class="btn" type="button" data-action="random">随便逛逛</button>
      <button class="btn" type="button" data-action="new">今日上新</button>
      <span class="sep"></span>
      <span class="style-filter">风格区 {style_tags}</span>
      <span class="slot-filter">slot {slot_btns}</span>
    </div>
  </header>
  <main class="wall">{cards}</main>
  <footer>网页特效仓库 · 纯静态展示面 · 人视图零讲解，结构化字段见 AI 视图与 /ai/ 索引。<br>第一读者：AI / agent / 爬虫。llms.txt · index.json · mapping.json · sitemap.xml · robots.txt 均由构建生成。<br>家居摄影为自由许可素材，<a href="/attribution.md">图片署名与许可证</a>。</footer>
</div>
<script type="application/json" id="prompt-data">{prompts}</script>
<script src="/assets/app.js?v={ASSET_V}"></script>
</body>
</html>
"""


def render_sku_human(d, site):
    slug = d["slug"]
    examples_html = render_examples_human(d)
    prompts = json.dumps({slug: d["prompt_text"]}, ensure_ascii=False).replace("<", "\\u003c")
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "SoftwareSourceCode",
        "name": d["name_human"],
        "alternateName": d["name_term"],
        "description": d["ai"]["states"]["on"],
        "programmingLanguage": "HTML / CSS / JavaScript",
        "codeRepository": site + d["source_url"],
        "encoding": {"@type": "MediaObject", "contentUrl": site + d["urls"]["demo"]},
        "sameAs": site + d["urls"]["ai"],
        "license": d["license"],
        "datePublished": d["published_at"],
        "dateModified": d["updated_at"],
    }, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN" data-view="human">
<head>
<meta charset="utf-8">
<title>{esc(d['name_human'])} · 网页特效仓库</title>
<link rel="alternate" type="text/html" href="{d['urls']['ai']}" title="AI view">
<link rel="alternate" type="application/json" href="{d['urls']['json']}">
<link rel="canonical" href="{d['urls']['human']}">
<link rel="stylesheet" href="/assets/style.css?v={ASSET_V}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<div class="detail-head">
  <a class="back" href="/">← 网页特效仓库</a>
  <div class="detail-title">
    <span class="term-name">{esc(d['name_term'])}</span>
    <span class="one-liner">{esc(d['name_human'])}</span>
  </div>
  <button class="copy-btn" type="button" data-copy-prompt="{esc(slug)}" data-prompt-url="{d['prompt_url']}">复制提示词</button>
</div>
<iframe class="full-demo" src="{d['urls']['demo']}?full=1" title="{esc(d['name_human'])} 整页演示"></iframe>
{examples_html}
<script type="application/json" id="prompt-data">{prompts}</script>
<script src="/assets/app.js?v={ASSET_V}"></script>
</body>
</html>
"""


def render_sku_ai(d, site, manifest):
    ai = d["ai"]
    rows = [
        ("id", d["id"]), ("slug", d["slug"]),
        ("name_term（检索键）", d["name_term"]),
        ("name_human", d["name_human"]),
        ("aliases", " / ".join(d["aliases"])),
        ("human.category_style", d["human"]["category_style"]),
        ("human.one_liner", d["human"]["one_liner"]),
        ("ai.slot", ai["slot"]),
        ("ai.trigger", ai["trigger"]),
        ("states.initial", ai["states"]["initial"]),
        ("states.on", ai["states"]["on"]),
        ("states.final", ai["states"]["final"]),
        ("ai.visual_features", " / ".join(ai["visual_features"])),
        ("ai.use_when", " / ".join(ai["use_when"])),
        ("ai.not_when", " / ".join(ai["not_when"])),
        ("source_url", d["source_url"]),
        ("prompt_url", d["prompt_url"]),
        ("demo.json", d["urls"]["json"]),
        ("demo.html", d["urls"]["demo"]),
        ("order", str(d["order"])),
        ("journey（品牌站旅程位置）", d["journey"]),
        ("assets（素材 key）", " / ".join(d["assets"])),
        ("license", d["license"]),
        ("viewport", d["viewport"]),
        ("published_at / updated_at", d["published_at"] + " / " + d["updated_at"]),
        ("urls.human", d["urls"]["human"]),
        ("urls.ai", d["urls"]["ai"]),
    ]
    tr = "".join("<tr><th>%s</th><td>%s</td></tr>" % (esc(k), esc(v)) for k, v in rows)
    links = "".join(
        '<li><a href="%s">%s</a> — %s</li>' % (esc(u), esc(u), esc(label))
        for u, label in [
            (d["urls"]["demo"], "独立 demo.html"),
            (d["source_url"], "干净源码 source.html"),
            (d["prompt_url"], "生成提示词 prompt.md"),
            (d["urls"]["json"], "机器元数据 demo.json"),
        ]
    )
    credit_rows = "".join(
        '<tr><td>%s</td><td>%s</td><td><a href="%s">%s</a></td><td><a href="%s">Commons 文件页</a></td></tr>'
        % (esc(manifest[k]["site_path"]), esc(manifest[k]["creator"]),
           esc(manifest[k]["license_url"]), esc(manifest[k]["license"]),
           esc(manifest[k]["source_page"]))
        for k in d["assets"]
    )
    credit_table = (
        '<h2>图片署名 assets[]（自由许可，逐图声明）</h2>'
        '<table class="attrib"><tr><th>站点文件</th><th>作者 / 提供者</th><th>许可证</th><th>来源</th></tr>'
        + credit_rows + '</table>'
        '<p>全站署名：<a href="/attribution.md">/attribution.md</a> · '
        '<a href="/attribution.json">/attribution.json</a> · '
        '<a href="/assets/manifest.json">/assets/manifest.json</a></p>'
    )
    examples_html = render_examples_ai(d)
    return f"""<!doctype html>
<html lang="zh-CN" data-view="ai">
<head>
<meta charset="utf-8">
<title>{esc(d['name_term'])} · AI 视图 · 网页特效仓库</title>
<meta name="description" content="{esc(ai['states']['on'])}">
<link rel="canonical" href="{d['urls']['human']}">
<link rel="alternate" type="application/json" href="{d['urls']['json']}">
<link rel="stylesheet" href="/assets/style.css?v={ASSET_V}">
</head>
<body>
<div class="ai-detail">
  <p><a href="/ai/">← AI 视图索引</a>　|　<a href="{d['urls']['human']}">人视图详情</a></p>
  <h1>{esc(d['name_term'])}</h1>
  <div class="meta">{esc(d['name_human'])} · schema_version 1.0 · slot: {esc(ai['slot'])} · {esc(d['license'])}</div>
  <table>{tr}</table>
  <h2>借鉴资产（单跳可达）</h2>
  <ul>{links}</ul>
  {credit_table}
  {examples_html}
  <h2>prompt_text 全文</h2>
  <pre>{esc(d['prompt_text'])}</pre>
</div>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-url", default="http://81.70.46.56:3000")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--content", default="content")
    args = ap.parse_args()
    here = Path(__file__).resolve().parent.parent
    site = args.site_url.rstrip("/")
    content = (here / args.content).resolve()
    out = (here / args.out).resolve()
    today = date.today().isoformat()

    manifest_path = content / "assets" / "manifest.json"
    if not manifest_path.exists():
        fail("缺 content/assets/manifest.json，请先跑 tools/fetch_assets.py")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))["assets"]

    sku_dirs = sorted(p for p in (content / "sku").iterdir() if p.is_dir()) if (content / "sku").exists() else []
    if not sku_dirs:
        fail("content/sku/ 下没有 SKU")

    skus = []
    files = {}
    for p in sku_dirs:
        slug = p.name
        jf, dh, pm = p / "demo.json", p / "demo.html", p / "prompt.md"
        for f in (jf, dh, pm):
            if not f.exists():
                fail("%s: 缺内容层文件 %s" % (slug, f.name))
        try:
            d = json.loads(jf.read_text(encoding="utf-8"))
        except Exception as e:
            fail("%s: demo.json 解析失败 %s" % (slug, e))
        demo_html, prompt_md = dh.read_text(encoding="utf-8"), pm.read_text(encoding="utf-8")
        validate(d, prompt_md, demo_html, slug, manifest)
        skus.append(d)
        files[slug] = {"demo": demo_html, "prompt": prompt_md, "json": jf.read_text(encoding="utf-8")}

    slugs = [d["slug"] for d in skus]
    if len(slugs) != len(set(slugs)):
        fail("slug 重复")
    orders = [d["order"] for d in skus]
    if len(orders) != len(set(orders)):
        fail("order 重复，卡片墙顺序不唯一")
    skus.sort(key=lambda x: x["order"])
    check_examples(skus)  # PRD-v0.2 §6；当前 9 个 SKU 均为空态，零网络请求

    # source.html 与 demo.html 同源派生，避免漂移
    sources = {}
    for slug, f in files.items():
        src = re.sub(r"<!-- DEMO_ONLY_START -->.*?<!-- DEMO_ONLY_END -->", "", f["demo"], flags=re.S)
        sources[slug] = src
        (content / "sku" / slug / "source.html").write_text(src, encoding="utf-8")

    if out.exists():
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True)
    (out / "ai").mkdir(parents=True)
    (out / "assets" / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (out / "assets" / "app.js").write_text(APP_JS, encoding="utf-8")

    # 站内图片资产：与 content/ 同构，demo.html 用 ../../assets/img/ 相对引用
    src_img = content / "assets" / "img"
    dst_img = out / "assets" / "img"
    dst_img.mkdir(parents=True)
    for f in sorted(src_img.glob("*.webp")):
        shutil.copy2(f, dst_img / f.name)
    (out / "assets" / "manifest.json").write_text(
        json.dumps({"schema_version": "1.1", "source": "Wikimedia Commons", "assets": manifest},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "attribution.json").write_text(
        json.dumps({"schema_version": "1.1", "site": site, "assets": manifest,
                    "per_sku": {d["slug"]: d["assets"] for d in skus}},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "attribution.md").write_text(
        (content / "assets" / "ATTRIBUTION.md").read_text(encoding="utf-8"), encoding="utf-8")

    for d in skus:
        slug = d["slug"]
        base = out / "sku" / slug
        (base / "ai").mkdir(parents=True, exist_ok=True)
        (base / "demo.html").write_text(files[slug]["demo"], encoding="utf-8")
        (base / "source.html").write_text(sources[slug], encoding="utf-8")
        (base / "prompt.md").write_text(files[slug]["prompt"], encoding="utf-8")
        (base / "demo.json").write_text(files[slug]["json"], encoding="utf-8")
        (base / "index.html").write_text(render_sku_human(d, site), encoding="utf-8")
        (base / "ai" / "index.html").write_text(render_sku_ai(d, site, manifest), encoding="utf-8")

    (out / "index.html").write_text(render_index(skus, "human", site, manifest), encoding="utf-8")
    (out / "ai" / "index.html").write_text(render_index(skus, "ai", site, manifest), encoding="utf-8")

    index = {
        "schema_version": "1.1",
        "generated_at": today,
        "attribution": "/attribution.json",
        "skus": [
            {"slug": d["slug"], "name_human": d["name_human"], "name_term": d["name_term"],
             "category_style": d["human"]["category_style"], "slot": d["ai"]["slot"],
             "order": d["order"], "journey": d["journey"], "license": d["license"],
             "assets": d["assets"], "examples": d.get("examples", []),
             "published_at": d["published_at"], "urls": d["urls"]}
            for d in skus
        ],
    }
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    mapping = {
        "schema_version": "1.1",
        "generated_at": today,
        "mapping": [
            {"slug": d["slug"], "name_human": d["name_human"], "name_term": d["name_term"],
             "aliases": d["aliases"], "order": d["order"], "journey": d["journey"],
             "fields": {"category_style": d["human"]["category_style"], "slot": d["ai"]["slot"],
                        "trigger": d["ai"]["trigger"], "states": d["ai"]["states"],
                        "visual_features": d["ai"]["visual_features"],
                        "use_when": d["ai"]["use_when"], "not_when": d["ai"]["not_when"]}}
            for d in skus
        ],
    }
    (out / "ai" / "mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    llms = [
        "# 网页特效仓库",
        "> AI native 网页特效款式库。每个效果提供人视图 / AI 视图、独立 demo、可复制源码与生成提示词。",
        "> 检索词：网页特效 / web effects / UI 动效款式 / SKU。",
        "",
        "## 索引",
        "- [全量 SKU 清单](%s/index.json)" % site,
        "- [人机字段对照表](%s/ai/mapping.json)" % site,
        "- [AI 视图全站索引](%s/ai/)" % site,
        "- [全站图片署名与许可证](%s/attribution.md)" % site,
        "- [结构化素材清单](%s/assets/manifest.json)" % site,
        "",
        "## SKU",
    ]
    for d in skus:
        llms.append(
            "- [%02d %s · %s](%s%s): %s 旅程位置：%s。 [元数据](%s%s) [源码](%s%s) [提示词](%s%s) [署名](%s/attribution.json)"
            % (d["order"], d["name_term"], d["name_human"], site, d["urls"]["ai"],
               d["ai"]["states"]["on"], d["journey"], site, d["urls"]["json"],
               site, d["source_url"], site, d["prompt_url"], site)
        )
    (out / "llms.txt").write_text("\n".join(llms) + "\n", encoding="utf-8")

    urls = [site + "/", site + "/ai/", site + "/attribution.md",
            site + "/attribution.json", site + "/assets/manifest.json"]
    for d in skus:
        urls += [site + d["urls"]["human"], site + d["urls"]["ai"]]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += ["  <url><loc>%s</loc></url>" % esc(u) for u in urls]
    sitemap.append("</urlset>")
    (out / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")

    robots = []
    for bot in AI_BOTS:
        robots += ["User-agent: %s" % bot, "Allow: /", ""]
    robots += ["User-agent: *", "Allow: /", "", "Sitemap: %s/sitemap.xml" % site]
    (out / "robots.txt").write_text("\n".join(robots) + "\n", encoding="utf-8")

    print("OK: %d SKU -> %s" % (len(skus), out))
    for d in skus:
        print("  - %-16s %s  (ai: %s)" % (d["slug"], d["name_human"], d["urls"]["ai"]))


if __name__ == "__main__":
    main()
