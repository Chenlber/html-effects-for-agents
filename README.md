# html-effects-for-agents

> An AI-native catalog of web motion effects. The first reader is an AI / agent / crawler; the human is the second.
>
> **AI-native 网页特效仓库**：人视图是橱窗（零讲解），AI 视图是构建期静态直出的结构化字段层。

线上站点：http://81.70.46.56:3000/ ｜ 发现入口：[/llms.txt](http://81.70.46.56:3000/llms.txt) · [/index.json](http://81.70.46.56:3000/index.json)
（域名待定。所有绝对 URL 由 `build.py --site-url` 统一生成，换域名时需重建。）

## 为什么这样做

普通动效展示站靠客户端 JS 渲染卡片，不执行 JS 的抓取器什么都读不到。这里反过来：每个动效是一个 **SKU**，有永久稳定的 slug，配一条**无需交互、无需 JS、HTTP GET 直达**的 AI 版 URL `/sku/<slug>/ai/`，字段在构建期写进 HTML。人看得见的部分只放橱窗与复制提示词按钮，不出现参数、代码或原理说明。

## 首批 9 个 SKU

虚构家具品牌「栖物 QIWU」，9 个 demo 共用一套 design token 与运行时，按品牌站用户旅程（`order` 1–9）排序。

| order | slug | 专业名词 | 人话名 |
|---|---|---|---|
| 1 | `intro-animation` | 开场动画 | 进站先亮一次招牌，再让你看见屋子 |
| 2 | `parallax-scroll` | 视差滚动 | 滚动时背景慢慢追上来 |
| 3 | `hover-menu` | 悬停菜单 | 鼠标停在哪一类，那一类就摊开给你看 |
| 4 | `horizontal-scroll` | 横向滚动 | 往下滑，整排家具横着走 |
| 5 | `scroll-reveal` | 滚动渐显 | 滚到哪儿，哪块细节才浮出来 |
| 6 | `sticky-header` | 吸顶导航 | 滚过头图，导航就钉在最上面 |
| 7 | `mask-reveal` | 遮罩展开 | 像拉开帘子，新品一点点露出来 |
| 8 | `marquee` | 跑马灯 | 名字和照片从右往左，一直慢慢走 |
| 9 | `scrollytelling` | 滚动叙事 | 往下滚，一把椅子的故事一幕幕换 |

## URL 契约

| 层 | URL | 说明 |
|---|---|---|
| 人视图 | `/sku/<slug>/` | 整页演示 + 复制提示词 |
| **AI 视图** | `/sku/<slug>/ai/` | 静态直出，不执行 JS 即可读全字段 |
| 结构化 | `/sku/<slug>/demo.json` | 单一数据源，schema 1.1 |
| 可借鉴源码 | `/sku/<slug>/source.html` | 单文件 HTML，CSS/JS 内联 |
| 提示词 | `/sku/<slug>/prompt.md` | 与 `demo.json` 的 `prompt_text` 同源 |
| 发现入口 | `/llms.txt` `/index.json` `/ai/mapping.json` `/sitemap.xml` `/robots.txt` | robots 显式放行主流 AI 爬虫，零 Disallow |
| 署名 | `/attribution.md` `/attribution.json` `/assets/manifest.json` | 逐图作者、许可证、原图页 |

人版 `<head>` 带 `rel=alternate`、`canonical` 和 `SoftwareSourceCode` JSON-LD；`Content-Type` 精确带 `charset=utf-8`。

## 目录结构

```
content/
  sku/<slug>/{demo.json, demo.html, source.html, prompt.md}   # 单一数据源
  templates/*.html                                            # demo 模板（含 {{KIT_CSS}}/{{KIT_JS}} 占位）
  brand/{kit.css, kit.js}                                     # 共用 design token / mini·full 运行时
  assets/{manifest.json, ATTRIBUTION.md, img/*.webp}           # 18 张自由许可素材
tools/
  build.py           # 唯一构建入口：content/ + demo.json -> dist/ 全部页面与索引
  verify.py          # PRD §9 文件层验收
  serve-static.py    # 纯静态服务，补足 MIME / charset
  release.sh         # 命名发布快照：list / tag / check / rollback
  fetch_assets.py    # 作者侧：Commons 素材采集与署名生成
  scaffold_skus.py   # 作者侧：从 SPEC 生成 demo.json / prompt.md
  prepare_demos.py   # 作者侧：内联 kit 到模板，生成单文件 demo.html
deploy/              # systemd unit
dist/                # 构建产物（.gitignore 排除，不入库）
releases/            # 发布快照（.gitignore 排除，不入库）
```

`source.html` 由 `build.py` 从 `demo.html` 去掉 `DEMO_ONLY` 块自动派生，避免源码与演示漂移。

## 快速开始

```bash
git clone https://github.com/Chenlber/html-effects-for-agents.git
cd html-effects-for-agents

python3 tools/build.py                       # 生成 dist/（84 文件）
python3 tools/verify.py dist                 # 验收：9 SKU 全项通过
python3 tools/serve-static.py dist 8000      # 本地预览 http://127.0.0.1:8000/
```

换站点地址时：

```bash
python3 tools/build.py --site-url http://<host>:<port>
```

`--site-url` 会写进 `llms.txt`、`sitemap.xml`、`robots.txt` 的 Sitemap 行、`canonical` / `alternate` 与 JSON-LD，不要手改产物。

## 新增一个 SKU

1. 在 `content/sku/<slug>/` 建 `demo.json`（schema 1.1，含 `name_term` / `name_human` / `aliases` / `ai` / `prompt_text` / `assets[]` / `order` / `journey` / `urls`）与 `prompt.md`；
2. 在 `content/templates/<slug>.html` 写模板，引用站内图片一律用 `../../assets/img/<key>.webp`；
3. `python3 tools/prepare_demos.py` 内联共用 kit 生成 `content/sku/<slug>/demo.html`；
4. `python3 tools/build.py && python3 tools/verify.py dist`。

`build.py` 会校验 `assets[]` 里的每个 key 必须存在于 `content/assets/manifest.json`，`order` 必须是连续序列；`prepare_demos.py` 会正则校验模板里的图片引用。

> `fetch_assets.py` / `scaffold_skus.py` / `prepare_demos.py` 是**作者侧**脚本，会重写 `content/`，不是日常构建步骤，运行前先确认工作区状态。

## 素材与许可

代码 **CC0-1.0**。摄影素材来自 Wikimedia Commons 的自由许可家居摄影（多为 Unsplash 摄影师捐赠的 CC0，另含 1 张 CC BY 2.0），逐图声明于 `demo.json` 的 `assets[]` 与 `/attribution.json`。

**不使用宜家官网图片**：其条款禁止并入其他网站、禁止裁切编辑，与遮罩揭幕动画冲突；本项目只借鉴「白底产品主图 + 场景图交替」的版式结构。CC BY 2.0 那张须保留署名。

> 迁移提示：`source.html` 引用站内相对路径图片，**单独复制到别的站会断图**。请连同 `assets/img/` 一起复制，或按 `/attribution.json` 的 `original_url` 下载原图，或让 LLM 依 `prompt.md` 重生成不带照片的等效实现。

## 发布与回退

线上由 `web-effects-repo.service` 守护，监听 3000，服务端脚本 `/var/www/serve-static.py`，站点目录 `/var/www/web-effects-repo`。

```bash
bash tools/release.sh list
bash tools/release.sh tag <tag-name>
bash tools/release.sh check <tag-name>
bash tools/release.sh rollback <tag-name>      # 校验 -> 备份 -> 解压 -> 重启 -> 12 个 URL 健康检查
```

脚本不保存口令（用 ssh 免密或 `SSHPASS` 环境变量）。**git 管代码版本，服务器 `/var/www/releases/<tag>/` 管可一键回退的线上部署状态**，两者职责不同，详见 [RELEASES.md](RELEASES.md)。

## 单机多站点

当前按**端口隔离**部署：`serve-static.py <目录> <端口>` 本身就是无状态单实例，一个站点一个目录、一个端口、一个 systemd unit。

不使用路径前缀分发：`robots.txt`、`llms.txt` 必须是站点根级资源，且站内链接都是 `/...` 绝对路径，加前缀会破坏 AI 发现契约。域名确定后再用反向代理按 host 分发，各站路径保持不变。

## 状态

- 需求依据：`PRD-v0.1.md`（原始）、`PRD-v0.2.md`（实例链接线）、`PRD-v0.3.md`（本实现线增补草案）；后两条待合并为唯一正式版。
- 代码层 tag：`v0.3.1-human-term-label`；服务器部署快照：`v0.3.0-furniture-9sku`。
- 待办：域名 / HTTPS、实例案例采集、`prompt.md` 绝对素材 URL、每 SKU 一键 `bundle.zip`。
