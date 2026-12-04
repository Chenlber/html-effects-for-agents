# 发布快照台账 / Release Tags

工作区**不是 git 仓库**，因此这里的「tag」指**带名字的线上发布快照**：把当前 `/var/www/web-effects-repo/` 原样打包，连同静态服务脚本、逐文件校验和与元数据一起固化。目的只有一个——**后续可以精确地回退到这一版**。

站点：http://81.70.46.56:3000/ ｜ 服务：`web-effects-repo.service` ｜ 端口：3000

---

## 当前 tag

| tag | 创建时间 | 内容 | schema | SKU | dist 文件 | 图片 | 快照 tar sha256 |
|---|---|---|---|---|---|---|---|
| **`v0.3.0-furniture-9sku`** | 2026-12-04T15:32:57+0800 | 9 SKU 家具主题「栖物 QIWU」+ 自由许可家居摄影 + 复制提示词三级回退修复 | 1.1 | 9 | 84 | 18 | `8f548edfeed9588a…` |

对应 PRD：`PRD-v0.2.md`（实例链接线，schema 1.0 + `examples[]` 空态）与 `PRD-v0.3.md`（本实现线增补草案，待用户确认）。

9 个 SKU：`intro-animation` · `parallax-scroll` · `hover-menu` · `horizontal-scroll` · `scroll-reveal` · `sticky-header` · `mask-reveal` · `marquee` · `scrollytelling`

### 快照内容

远端 `/var/www/releases/v0.3.0-furniture-9sku/`，本地同构副本 `effects-repo/releases/v0.3.0-furniture-9sku/`：

| 文件 | 用途 |
|---|---|
| `web-effects-repo.tar.gz` | 线上 `dist` 完整压缩包（84 个文件，1.7 MB） |
| `serve-static.py` | 同版静态服务脚本（决定 MIME / charset，回退时必须一起还原） |
| `files.sha256` | 84 个文件逐文件校验和 |
| `SHA256SUMS` | 上述三个文件自身的校验和 |
| `manifest.json` | tag / 时间 / SKU 清单 / schema / 校验值 / 回退命令 |
| `CURRENT` | 远端 `/var/www/releases/CURRENT` 指针，值为当前 tag |

---

## 命令

脚本不保存任何口令：需要 ssh 免密，或临时把口令放进环境变量 `SSHPASS`。

```bash
cd effects-repo
SSHPASS='<口令>' bash tools/release.sh list                         # 列出所有 tag + CURRENT
SSHPASS='<口令>' bash tools/release.sh check v0.3.0-furniture-9sku  # 只校验，不改动线上
SSHPASS='<口令>' bash tools/release.sh rollback v0.3.0-furniture-9sku # 回退
SSHPASS='<口令>' bash tools/release.sh tag v0.3.1-xxx               # 部署新版本后打新 tag
```

**回退动作**：校验快照 → 把当前线上目录 `mv` 成 `web-effects-repo.bak.<时间戳>`（不删除）→ 解压快照 → 还原 `serve-static.py` → 重启服务 → 自动检查首页 / AI 版 / 索引等 12 个 URL 均为 200 → 更新 `CURRENT`。

回滚失败时可再回退到任一已有 tag；旧目录始终以 `.bak.<时间戳>` 保留。

---

## 校验记录（2026-12-04 15:33）

- 打 tag 前：本地 `dist` 与线上 **84 个文件逐文件 sha256 完全一致**
- `check`：压缩包 / 服务脚本 / 校验清单三项 `OK`，`files.sha256` 84 行
- 解压演练：临时目录解出 84 个文件、全部校验通过、`index.json` 含 9 个 SKU，随后清理
- **真实回退演练**：执行 `rollback v0.3.0-furniture-9sku`（回退到自身）→ 服务 `active`、12 个 URL 全 200、线上 84 个文件再次与快照逐文件一致、内容零变化
- 演练产生一个备份目录 `/var/www/web-effects-repo.bak.1796369853`，与下列历史备份一样保留未删

---

## 已有的无语义备份（保留，未清理）

部署过程中产生的 `/var/www/web-effects-repo.bak.<时间戳>` 共 5 个，没有名字、没有校验和，不建议作为回退依据；**请优先用上面的命名 tag**。这些目录未删除，如需清理请由用户确认后再操作。

---

## tag 之后的增量（尚未打新 tag）

| 时间 | 改动 | 线上状态 | 改动前副本 |
|---|---|---|---|
| 2026-12-04 16:06 | 人视图补 `name_term` 眉题（9 个 SKU 的卡片 + 详情页），`name_human` 原样保留并移到其下方 | 已部署；84 个文件与本地 `dist` 逐文件 sha256 一致，服务 `active`，12 个抽样端点全 200 | `/var/www/web-effects-repo.bak.1796371605`（部署前完整副本，保留未删） |

**`v0.3.0-furniture-9sku` 快照未改动**，仍是用户认可的改动前版本，`CURRENT` 指针仍指向它。因此：

- 回退到「用户认可的那版」：`rollback v0.3.0-furniture-9sku`（会把当前目录再 `mv` 成一份 `.bak`，不删除）。
- 只回退这次文字层改动：可直接用上面的 `.bak.1796371605` 覆盖。
- 若要把本次改动也固化成命名版本，需另行 `tag v0.3.1-...`，**当前未打**，等用户确认。

---

## 备注

- 若后续把工作区 `git init` 并纳入版本管理，可以再补打一个同名 annotated git tag（`git tag -a v0.3.0-furniture-9sku -m ...`）作为代码层锚点，与这里的部署快照互补。当前未擅自初始化仓库。
- 每次部署新版本后建议立刻 `tag <新名字>`，并先在预发或低峰执行 `check`。
- 域名 / HTTPS 确定后，`llms.txt` 的绝对 URL 会变，届时新 tag 需在 manifest 中记录新的 `site_url`。
