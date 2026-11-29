#!/usr/bin/env python3
"""月度同步助手：一条命令完成「拉上游 → 比对 → 导出待译清单」。

背景：`.github/workflows/sync-check.yml` 每天只做**检查**并开 Issue，
不做翻译与推送。真正同步按月进行一次，本脚本把开头几步串起来，
把每次同步的准备时间从十几分钟压到几十秒。

用法（在仓库根目录）：
  python3 tools/monthly_sync.py              # 下载最新上游并比对
  python3 tools/monthly_sync.py --no-fetch   # 复用上次下载的上游快照

需要代理时先设：export HTTPS_PROXY=http://127.0.0.1:7897

产出（.sync/，已 gitignore）：
  .sync/upstream.md            上游最新 README
  .sync/diff.json              完整差异报告
  .sync/todo_translate.json    待翻译清单（新增 + 变更），可直接交给 AI
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sync_check import UPSTREAM_RAW, build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".sync"
UPSTREAM_MD = CACHE / "upstream.md"


def fetch(dest: Path) -> None:
    """用 curl 下载上游 README（curl 会自动读取 HTTPS_PROXY）。"""
    CACHE.mkdir(exist_ok=True)
    cmd = ["curl", "-sL", "--max-time", "90", "-o", str(dest), UPSTREAM_RAW]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not dest.exists() or dest.stat().st_size < 10_000:
        raise SystemExit(
            f"❌ 下载上游失败（curl 退出码 {proc.returncode}）。\n"
            f"   本地访问 GitHub 通常需要代理：\n"
            f"   export HTTPS_PROXY=http://127.0.0.1:7897\n"
            f"   {proc.stderr.strip()[:300]}"
        )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true",
                    help="不下载，复用 .sync/upstream.md")
    args = ap.parse_args()

    if args.no_fetch:
        if not UPSTREAM_MD.exists():
            print("❌ 没有可复用的快照，去掉 --no-fetch 重新运行")
            return 1
        print(f"复用本地快照：{UPSTREAM_MD}")
    else:
        print("① 下载上游最新 README …")
        fetch(UPSTREAM_MD)
        print(f"   已保存 {UPSTREAM_MD.stat().st_size / 1024:.0f} KB")

    print("② 与 upstream_snapshot.json 比对 …")
    md = UPSTREAM_MD.read_text(encoding="utf-8")
    r = build(md)
    s = r["统计"]

    CACHE.mkdir(exist_ok=True)
    (CACHE / "diff.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

    total = s["新增_待翻译"] + s["变更_待重译"] + s["删除_待处理"]
    print()
    print("=" * 58)
    print(f"  上游条目      : {s['上游条目总数']}")
    print(f"  其中有描述    : {s['其中有描述_可译']}")
    print(f"  已翻译        : {s['已翻译']}")
    print(f"  新增待翻译    : {s['新增_待翻译']}")
    print(f"  变更待重译    : {s['变更_待重译']}")
    print(f"  删除待处理    : {s['删除_待处理']}")
    print("=" * 58)

    if total == 0:
        print("\n✅ 与上游完全一致，本月无需操作。")
        (CACHE / "todo_translate.json").write_text("[]", encoding="utf-8")
        return 0

    # 导出待译清单：新增 + 变更，附英文原文与现有译文
    todo = []
    for it in r["明细"]["新增"]:
        todo.append({"type": "新增", "url": it["url"], "name": it["name"],
                     "en": it["上游英文"], "zh_current": ""})
    for it in r["明细"]["变更"]:
        todo.append({"type": "变更", "url": it["url"], "name": it["name"],
                     "en": it["上游英文_新"], "en_old": it["上游英文_旧"],
                     "zh_current": it["我方现译"]})
    (CACHE / "todo_translate.json").write_text(
        json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n③ 待译清单已导出：.sync/todo_translate.json（{len(todo)} 条）")
    print("   把这个文件交给 AI 翻译，要求输出 {\"url\": \"中文\", ...} 的 JSON 对象。")

    if r["明细"]["删除"]:
        print(f"\n④ 另有 {len(r['明细']['删除'])} 条上游已移除，回填译文时一并从")
        print("   entry_translations.json 中删除（sync_check 的删除清单见 .sync/diff.json）。")

    print("\n后续步骤：")
    print("   1. 把译文合并进 entry_translations.json（新增 + 覆盖变更 + 删除失效）")
    print("   2. python3 tools/update_snapshot.py --file .sync/upstream.md")
    print("   3. SRC=.sync/upstream.md bash build.sh          # 五项验收须全绿")
    print("   4. python3 tools/sync_check.py --file .sync/upstream.md   # 须 0/0/0")
    print("   5. python3 tools/build_site.py --site-url https://geek0ne.github.io/Awesome-Go-CN")
    print("   6. git add -A && git commit && git push")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
