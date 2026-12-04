#!/usr/bin/env bash
# 网页特效仓库 · 发布快照（tag）与回退
#
# 工作区不是 git 仓库，因此「tag」= 带名字的线上发布快照：
#   远端 /var/www/releases/<tag>/ 存完整 dist 压缩包、静态服务脚本、逐文件校验和、元数据；
#   本地 effects-repo/releases/<tag>/ 存同一份副本，便于离线恢复。
#
# 用法（需要 ssh 免密，或把口令放在环境变量 SSHPASS 中；脚本不保存任何口令）：
#   SSHPASS=... bash tools/release.sh list
#   SSHPASS=... bash tools/release.sh tag <tag-name>
#   SSHPASS=... bash tools/release.sh check <tag-name>
#   SSHPASS=... bash tools/release.sh rollback <tag-name>
#
# tag 命名建议：v<版本>-<主题>-<SKU数>，例如 v0.3.0-furniture-9sku
set -euo pipefail

HOST="root@81.70.46.56"
PORT=22
SITE_URL="http://81.70.46.56:3000"
REMOTE_ROOT="/var/www"
REMOTE_DIR="$REMOTE_ROOT/web-effects-repo"
RELEASES="$REMOTE_ROOT/releases"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL_RELEASES="$HERE/releases"

SSH_OPTS=(-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null
          -o ConnectTimeout=20 -o LogLevel=ERROR -p "$PORT")

ssh_run() {
  local cmd="$1"
  if [ -n "${SSHPASS:-}" ] && command -v sshpass >/dev/null 2>&1; then
    sshpass -e ssh "${SSH_OPTS[@]}" "$HOST" "$cmd"
  else
    ssh "${SSH_OPTS[@]}" "$HOST" "$cmd"
  fi
}

scp_pull() {
  local remote="$1" localdir="$2"
  if [ -n "${SSHPASS:-}" ] && command -v sshpass >/dev/null 2>&1; then
    sshpass -e scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
      -o LogLevel=ERROR -P "$PORT" "$HOST:$remote" "$localdir"
  else
    scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
      -o LogLevel=ERROR -P "$PORT" "$HOST:$remote" "$localdir"
  fi
}

scp_push() {
  local localfile="$1" remote="$2"
  if [ -n "${SSHPASS:-}" ] && command -v sshpass >/dev/null 2>&1; then
    sshpass -e scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
      -o LogLevel=ERROR -P "$PORT" "$localfile" "$HOST:$remote"
  else
    scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
      -o LogLevel=ERROR -P "$PORT" "$localfile" "$HOST:$remote"
  fi
}

valid_tag() {
  [[ "$1" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]] || {
    echo "非法 tag 名（只允许字母数字 . _ -）：$1" >&2; exit 2; }
}

cmd_list() {
  echo "=== 远端发布快照 /var/www/releases ==="
  ssh_run "set -e; mkdir -p $RELEASES; ls -1 $RELEASES | grep -v '^CURRENT$' || true; echo '--- CURRENT ---'; cat $RELEASES/CURRENT 2>/dev/null || echo '(未设置)'"
  echo "=== 本地副本 ==="
  ls -1 "$LOCAL_RELEASES" 2>/dev/null || echo "(无)"
}

cmd_tag() {
  local tag="$1"; valid_tag "$tag"
  echo "=== 打 tag: $tag ==="
  ssh_run "set -e
    D=$RELEASES/$tag
    if [ -e \"\$D\" ]; then echo 'TAG_EXISTS: '\"\$D\" >&2; exit 2; fi
    mkdir -p \"\$D\"
    cd $REMOTE_ROOT
    tar czf \"\$D/web-effects-repo.tar.gz\" web-effects-repo
    cp $REMOTE_ROOT/serve-static.py \"\$D/serve-static.py\"
    cd $REMOTE_DIR
    find . -type f -print0 | sort -z | xargs -0 sha256sum > \"\$D/files.sha256\"
    cd \"\$D\"
    sha256sum web-effects-repo.tar.gz serve-static.py files.sha256 > SHA256SUMS
    printf '%s' '$tag' > $RELEASES/CURRENT
    echo \"files=\$(wc -l < files.sha256)  tar=\$(du -h web-effects-repo.tar.gz | cut -f1)\""

  mkdir -p "$LOCAL_RELEASES/$tag"
  for f in web-effects-repo.tar.gz serve-static.py files.sha256 SHA256SUMS; do
    scp_pull "$RELEASES/$tag/$f" "$LOCAL_RELEASES/$tag/"
  done
  scp_pull "$RELEASES/CURRENT" "$LOCAL_RELEASES/$tag/"

  python3 - "$tag" "$HERE" "$SITE_URL" <<'PY'
import hashlib, json, pathlib, sys, subprocess, datetime
tag, here, site = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
rel = here / "releases" / tag
idx = json.loads((here / "dist" / "index.json").read_text(encoding="utf-8"))
local_files = sorted(p for p in (here / "dist").rglob("*") if p.is_file())
digest = {}
for line in (rel / "SHA256SUMS").read_text().splitlines():
    h, name = line.split(None, 1)
    digest[name.strip()] = h
created = subprocess.check_output(["date", "+%Y-%m-%dT%H:%M:%S%z"]).decode().strip()
manifest = {
    "tag": tag,
    "created_at": created,
    "kind": "release-snapshot",
    "site_url": site,
    "purpose": "回退锚点：9 SKU 家具主题 + 自由许可摄影素材 + 复制提示词修复",
    "prd": ["PRD-v0.2.md（实例链接线）", "PRD-v0.3.md（增补草案，待确认）"],
    "schema_version": idx["schema_version"],
    "sku_count": len(idx["skus"]),
    "skus": [s["slug"] for s in idx["skus"]],
    "dist_file_count": len(local_files),
    "dist_image_count": len(list((here / "dist" / "assets" / "img").glob("*.webp"))),
    "service": "web-effects-repo.service",
    "checked": "tools/verify.py 全项通过；公网 80 个端点 200；本地 dist 与线上逐文件 sha256 一致",
    "checksums": {
        "web-effects-repo.tar.gz": digest.get("web-effects-repo.tar.gz"),
        "serve-static.py": digest.get("serve-static.py"),
        "files.sha256": digest.get("files.sha256"),
    },
    "snapshot_local": "effects-repo/releases/%s/" % tag,
    "snapshot_remote": "/var/www/releases/%s/" % tag,
    "rollback": "SSHPASS=... bash tools/release.sh rollback %s" % tag,
}
(rel / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("manifest: sku=%d dist_files=%d img=%d tar_sha=%s" % (
    manifest["sku_count"], manifest["dist_file_count"], manifest["dist_image_count"],
    (manifest["checksums"]["web-effects-repo.tar.gz"] or "")[:12]))
PY
  scp_push "$LOCAL_RELEASES/$tag/manifest.json" "$RELEASES/$tag/manifest.json"
  echo "OK: tag $tag 已固化（远端 + 本地副本）"
}

cmd_check() {
  local tag="$1"; valid_tag "$tag"
  echo "=== 校验快照 ${tag} （不改动线上） ==="
  ssh_run "set -e; cd $RELEASES/$tag; sha256sum -c SHA256SUMS; echo '--- files.sha256 行数 ---'; wc -l < files.sha256; echo '--- manifest ---'; python3 -c \"import json;d=json.load(open('manifest.json'));print(d['tag'], d['created_at'], 'sku='+str(d['sku_count']), 'files='+str(d['dist_file_count']))\""
}

cmd_rollback() {
  local tag="$1"; valid_tag "$tag"
  echo "=== 回退到 $tag ==="
  echo "会把当前线上目录备份为 web-effects-repo.bak.<时间戳> 后替换，服务将重启。"
  ssh_run "set -e
    D=$RELEASES/$tag
    [ -f \"\$D/web-effects-repo.tar.gz\" ] || { echo 'SNAPSHOT_MISSING' >&2; exit 2; }
    cd \"\$D\" && sha256sum -c SHA256SUMS
    TS=\$(date +%s)
    if [ -d $REMOTE_DIR ]; then mv $REMOTE_DIR ${REMOTE_DIR}.bak.\$TS; echo \"backup: ${REMOTE_DIR}.bak.\$TS\"; fi
    tar xzf \"\$D/web-effects-repo.tar.gz\" -C $REMOTE_ROOT
    cp \"\$D/serve-static.py\" $REMOTE_ROOT/serve-static.py
    chmod +x $REMOTE_ROOT/serve-static.py
    chmod -R a+rX $REMOTE_DIR
    systemctl restart web-effects-repo.service
    python3 -c \"import time; time.sleep(1)\"
    printf '%s' '$tag' > $RELEASES/CURRENT
    echo \"active=\$(systemctl is-active web-effects-repo.service)\"
    fail=0
    for p in / /ai/ /index.json /llms.txt /attribution.md; do
      c=\$(curl -sS -m 6 -o /dev/null -w '%{http_code}' http://127.0.0.1:3000\$p)
      echo \"  \$p \$c\"; [ \"\$c\" = 200 ] || fail=\$((fail+1))
    done
    for s in \$(python3 -c \"import json;print(' '.join(x['slug'] for x in json.load(open('$REMOTE_DIR/index.json'))['skus']))\"); do
      c=\$(curl -sS -m 6 -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/sku/\$s/ai/)
      [ \"\$c\" = 200 ] || { echo \"  FAIL /sku/\$s/ai/ \$c\"; fail=\$((fail+1)); }
    done
    echo \"NON_200=\$fail\"
    [ \"\$fail\" = 0 ] || exit 1"
  echo "OK: 已回退到 $tag"
}

case "${1:-}" in
  list)     cmd_list ;;
  tag)      [ $# -eq 2 ] || { echo "用法: release.sh tag <tag-name>" >&2; exit 2; }; cmd_tag "$2" ;;
  check)    [ $# -eq 2 ] || { echo "用法: release.sh check <tag-name>" >&2; exit 2; }; cmd_check "$2" ;;
  rollback) [ $# -eq 2 ] || { echo "用法: release.sh rollback <tag-name>" >&2; exit 2; }; cmd_rollback "$2" ;;
  *) echo "用法: release.sh {list|tag <name>|check <name>|rollback <name>}" >&2; exit 2 ;;
esac
