#!/usr/bin/env python3
"""作者侧：由紧凑 SPEC 生成每个 SKU 的 demo.json（schema 1.1）与 prompt.md。

用法: python3 tools/scaffold_skus.py
- demo.json 是唯一数据源；prompt_text 与 prompt.md 强制同源，禁止漂移。
- assets 只写素材 key，构建期从 content/assets/manifest.json 展开为完整署名对象。
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SKU = HERE / "content" / "sku"
DATE = "2026-12-04"

LICENSE = "代码 CC0-1.0；摄影素材逐项声明于 assets[]（Wikimedia Commons / CC0、CC BY 2.0，见 /attribution.md）"

SPEC = [
    dict(
        slug="intro-animation", order=1, journey="01 进站 · 品牌字标描边，遮罩上移露出首页",
        name_term="开场动画", name_human="进站先亮一次招牌，再让你看见屋子",
        aliases=["开场动画", "intro animation", "loading animation", "品牌字标动画", "进站动画", "网站加载过渡", "Logo 描边出场"],
        style="柔和", slot="loading",
        one_liner="进站先亮一次招牌",
        trigger="页面加载（卡片预览内为自动往返重播）",
        states=dict(initial="墨绿遮罩铺满全屏，品牌字标仅有一层描边", on="字标由描边逐字填充，进度条推进；遮罩自下而上退场", final="遮罩完全移出，露出品牌首屏与产品主图"),
        features=["字标描边填充", "遮罩上移退场", "首屏揭示", "品牌仪式感"],
        use_when=["品牌官网首屏", "新品季启动页", "作品集封面"],
        not_when=["需要立刻看到内容的信息页", "需要频繁回访的后台页", "低带宽移动端"],
        mechanism="clip-path 填充 + transform: translateY() 遮罩退场 + 时间轴进度",
        assets=["room-loft", "chair-ebony"],
    ),
    dict(
        slug="parallax-scroll", order=2, journey="02 首屏 · 远景 / 工坊 / 产品三层不同速度",
        name_term="视差滚动", name_human="滚动时背景慢慢追上来",
        aliases=["视差滚动", "parallax", "分层滚动", "背景滞后滚动", "滚动纵深", "多层背景不同速度", "Firewatch 式视差"],
        style="克制", slot="scroll",
        one_liner="背景比内容慢半拍",
        trigger="整页滚动进度；卡片预览内为自动往返循环",
        states=dict(initial="远 / 中 / 近三层对齐，静止", on="滚动过程中三层以不同速率向上位移，近层最快", final="停止滚动后保持相对位移，形成定格纵深"),
        features=["层次感", "纵深", "背景滞后", "多层位移", "摄影场景"],
        use_when=["品牌首屏 hero", "叙事长页", "产品发布页"],
        not_when=["信息密度高的列表页", "表单与操作区", "需要精确定位的界面"],
        mechanism="按滚动进度给三个图层不同 translateY 系数（0.25 / 0.8 / 1.6）",
        assets=["room-loft", "room-sun", "chair-ebony"],
    ),
    dict(
        slug="hover-menu", order=3, journey="03 导航 · 坐具 / 桌几 / 灯具 / 器物 悬停展开",
        name_term="悬停菜单", name_human="鼠标停在哪一类，那一类就摊开给你看",
        aliases=["悬停菜单", "hover menu", "mega menu", "下拉大面板", "鼠标悬停展开", "苹果官网导航", "品类导航"],
        style="柔和", slot="hover",
        one_liner="鼠标停哪，哪一类摊开",
        trigger="鼠标悬停导航项（卡片预览内自动轮播四个品类）",
        states=dict(initial="四个品类并列，默认展示第一个的大面板", on="悬停项高亮，朱砂指示条滑动到该项，大面板切换图片与清单", final="指针离开后保持当前品类，不回弹"),
        features=["大面板", "品类切换", "指示条滑动", "图文联动"],
        use_when=["多品类电商导航", "产品矩阵页", "内容门户"],
        not_when=["只有两三个入口的简站", "触屏优先的界面", "导航层级很深的后台"],
        mechanism="mouseenter 切换 activeIndex + 指示条 left/width 过渡 + 背景图替换",
        assets=["chair-wire", "table-oak", "lamp-white", "vase"],
    ),
    dict(
        slug="horizontal-scroll", order=4, journey="04 图册 · 六件家具横向胶片式展开",
        name_term="横向滚动", name_human="往下滑，整排家具横着走",
        aliases=["横向滚动", "horizontal scroll", "横向图册", "胶片式滚动", "纵向滚动驱动横移", "产品画廊", "游艇页式横滑"],
        style="张扬", slot="scroll",
        one_liner="往下滑，整排横着走",
        trigger="整页纵向滚动进度映射为横向位移；卡片预览内自动往返",
        states=dict(initial="图册停在第一件，右侧内容溢出视口", on="纵向滚动推进，横向胶片逐件向左移出 / 移入", final="停在最后一件，进度条走满"),
        features=["方向转换", "胶片感", "连续图册", "进度映射"],
        use_when=["系列图册", "案例墙", "时间轴", "产品对比"],
        not_when=["需要随机跳读的列表", "长文本阅读页", "必须一眼看全的导航"],
        mechanism="sticky 容器内，纵向 scrollProgress 乘以 (scrollWidth - innerWidth) 得 translateX",
        assets=["chair-ebony", "chair-basket", "chair-wire", "chair-detail", "table-round", "sofa-red"],
    ),
    dict(
        slug="scroll-reveal", order=5, journey="05 材质 · 木纹 / 髹漆 / 陶土依次浮出",
        name_term="滚动渐显", name_human="滚到哪儿，哪块细节才浮出来",
        aliases=["滚动渐显", "scroll reveal", "淡入上浮", "进入视口才出现", "IntersectionObserver 动画", "渐次浮现", "ChatGPT 式滚动出现"],
        style="克制", slot="scroll",
        one_liner="滚到哪儿，哪块才浮出",
        trigger="元素进入滚动进度阈值（卡片预览内按进度自动依次播放）",
        states=dict(initial="材质块透明、下移 34px、底部被裁切", on="达到阈值后透明度 / 位移 / 裁切同时过渡", final="三块全部定格，计数显示 03 / 03"),
        features=["渐次浮现", "上浮位移", "裁切揭示", "节奏分组"],
        use_when=["材质与工艺说明", "功能点罗列", "长页分段"],
        not_when=["首屏关键信息", "需要立即操作的控件", "同一屏重复使用"],
        mechanism="阈值判定 + CSS transition(opacity / translateY / clip-path)",
        assets=["wood-grain", "chair-detail", "vase"],
    ),
    dict(
        slug="sticky-header", order=6, journey="06 详情页 · 规格 / 材质 / 配送导航吸顶加投影",
        name_term="吸顶导航", name_human="滚过头图，导航就钉在最上面",
        aliases=["吸顶导航", "sticky header", "position sticky", "固定导航", "滚动后固定顶部", "MacBook 产品页导航", "子导航吸顶"],
        style="克制", slot="navigation",
        one_liner="滚过头图，导航就钉住",
        trigger="页面滚动使子导航到达视口顶部（卡片预览内自动往返）",
        states=dict(initial="子导航随内容一起上移，无投影", on="到达阈值时反向抵消容器位移，钉在顶部并出现柔和投影", final="保持吸顶，页面内容继续从下方穿过"),
        features=["吸顶", "投影反馈", "内容穿过", "状态切换"],
        use_when=["长产品详情页", "规格 / 参数分段", "文档页章节导航"],
        not_when=["单屏落地页", "导航项少于两个", "全屏沉浸叙事"],
        mechanism="容器 translateY(-travel) 与子导航 translateY(+delta) 相互抵消，越过阈值加 .stuck",
        assets=["chair-ebony", "table-round", "room-white"],
    ),
    dict(
        slug="mask-reveal", order=7, journey="07 揭幕 · 新品「叠峦椅」从遮罩中展开",
        name_term="遮罩展开", name_human="像拉开帘子，新品一点点露出来",
        aliases=["遮罩展开", "mask reveal", "clip-path 揭幕", "新品揭幕", "帘子展开", "图片从左往右露出", "内容逐渐显露的转场"],
        style="张扬", slot="transition",
        one_liner="像拉开帘子，新品露出来",
        trigger="整页滚动进度；卡片预览内为自动往返循环",
        states=dict(initial="产品画面被裁切边界完全遮住，只见白底占位", on="裁切右边界随进度由左向右移动，产品逐列露出", final="裁切归零，完整白底产品图定格，帘边淡出"),
        features=["揭幕感", "方向性展开", "内容逐列露出", "仪式感", "白底产品图"],
        use_when=["新品发布页", "章节转场", "产品图揭晓", "品牌首屏"],
        not_when=["关键信息需立即可读的页面", "同一屏重复使用", "表单与操作区"],
        mechanism="clip-path: inset(0 X% 0 0) 的右边界随进度变化驱动，不依赖整块透明度",
        assets=["chair-ebony"],
    ),
    dict(
        slug="marquee", order=8, journey="08 跑马灯 · 合作设计师 / 门店城市 / 媒体字样",
        name_term="跑马灯", name_human="名字和照片从右往左，一直慢慢走",
        aliases=["跑马灯", "marquee", "无限滚动条", "横向循环滚动", "Logo 墙滚动", "合作品牌滚动", "文字走马灯"],
        style="柔和", slot="scroll",
        one_liner="名字和照片慢慢走过",
        trigger="页面加载后持续自动播放；鼠标悬停暂停；离屏时由父页暂停",
        states=dict(initial="两条轨道（文字 / 产品缩略图）从起始位开始匀速移动", on="内容复制两份无缝衔接，上行正向、下行反向", final="循环无终态，悬停或离屏时冻结"),
        features=["无限循环", "双轨反向", "悬停暂停", "无缝衔接"],
        use_when=["合作方与媒体字样", "门店城市", "重要通知条"],
        not_when=["需要逐条细读的信息", "必须停留才有效的行动号召", "一屏内已有多个动效"],
        mechanism="重复两份内容的 flex 轨道 + @keyframes translateX(0 → -50%) + animation-play-state 暂停",
        assets=["chair-ebony", "chair-basket", "chair-wire", "vase", "lamp-white", "table-oak"],
    ),
    dict(
        slug="scrollytelling", order=9, journey="09 工艺故事 · 原木 → 打磨 → 成品三幕",
        name_term="滚动叙事", name_human="往下滚，一把椅子的故事一幕幕换",
        aliases=["滚动叙事", "scrollytelling", "滚动讲故事", "分幕叙事", "sticky 场景切换", "插画式长页", "滚动驱动章节"],
        style="克制", slot="scroll",
        one_liner="往下滚，故事一幕幕换",
        trigger="整页滚动进度；卡片预览内自动往返循环",
        states=dict(initial="第一幕「原木」全屏，章节指示停在 01", on="滚动推进时相邻两幕交叉淡入淡出，章节标题与指示点同步切换", final="第三幕「回到有光的屋里」定格，成品照片浮出"),
        features=["分幕叙事", "交叉淡入", "sticky 舞台", "章节指示", "进度映射"],
        use_when=["品牌工艺故事", "产品来龙去脉", "年度报告长页"],
        not_when=["需要跳跃式浏览的目录", "信息密度高的表格", "短落地页"],
        mechanism="sticky 舞台 + scrollProgress 映射为 0..3 幕位，按距离计算每幕 opacity 与 scale",
        assets=["wood-grain", "craft", "room-loft", "chair-ebony"],
    ),
]

PROMPT = """目标效果：{human}；视觉特征为 {features}。
触发条件：{trigger}；状态：{initial} → {on} → {final}。
技术约束：单文件 HTML + 原生 CSS/JS，无框架、无外部字体、无外链 CDN、桌面端视口；效果由 {mechanism} 驱动；需同时支持「被 iframe 嵌入时自动往返播放」与「独立打开时响应真实滚动 / 悬停」两种模式。
视觉语境：虚构家具品牌「栖物 QIWU」——米白纸感底、白蜡木 / 亚麻 / 墨绿、朱砂点缀、8px 圆角、400/700 两档字重；宜家式「白底产品主图 + 生活场景图」交替，但只借鉴版式结构，不使用其图片或商标。使用自由许可家居摄影，逐图作者与许可证见 demo.json 的 assets[] 与 /attribution.md。
输出格式：一个可直接打开运行的完整 HTML 文件，代码干净可整段复制。
参考实现：{source}（仅供对齐效果，不要求逐行照抄）。
"""


def main():
    for s in SPEC:
        slug = s["slug"]
        prompt = PROMPT.format(
            human=s["name_human"], features="、".join(s["features"]),
            trigger=s["trigger"], initial=s["states"]["initial"], on=s["states"]["on"],
            final=s["states"]["final"], mechanism=s["mechanism"],
            source="/sku/%s/source.html" % slug,
        )
        d = {
            "schema_version": "1.1",
            "id": slug, "slug": slug,
            "name_term": s["name_term"], "name_human": s["name_human"],
            "aliases": s["aliases"],
            "human": {"category_style": s["style"], "one_liner": s["one_liner"],
                      "preview_url": "/sku/%s/demo.html" % slug},
            "ai": {"slot": s["slot"], "trigger": s["trigger"], "states": s["states"],
                   "visual_features": s["features"], "use_when": s["use_when"], "not_when": s["not_when"]},
            "source_url": "/sku/%s/source.html" % slug,
            "prompt_url": "/sku/%s/prompt.md" % slug,
            "prompt_text": prompt.rstrip("\n"),
            "license": LICENSE,
            # PRD-v0.2 §4.2：真实站点同类案例，首期允许空数组（空态时不渲染入口）
            "examples": [],
            "assets": s["assets"],
            "order": s["order"], "journey": s["journey"],
            "viewport": "desktop-only",
            "published_at": DATE, "updated_at": DATE,
            "urls": {"human": "/sku/%s/" % slug, "ai": "/sku/%s/ai/" % slug,
                     "demo": "/sku/%s/demo.html" % slug, "json": "/sku/%s/demo.json" % slug},
        }
        out = SKU / slug
        out.mkdir(parents=True, exist_ok=True)
        (out / "demo.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out / "prompt.md").write_text(prompt, encoding="utf-8")
        print("OK  %-20s order=%d  slot=%-10s style=%-4s assets=%d" % (
            slug, s["order"], s["slot"], s["style"], len(s["assets"])))
    print("\nOK: %d 个 SKU 的 demo.json / prompt.md 已生成" % len(SPEC))


if __name__ == "__main__":
    main()
