#!/usr/bin/env python3
"""
生成 Awesome-Go-CN 的 README。

只替换上游的英文头部（徽章、赞助商表格、英文介绍），
从「## 目录」开始的内容原样保留 —— 那里有 151 个锚点链接，动不得。
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, "tools")
from parse import render  # noqa: E402

HEADER = """<a id="awesome-go"></a>
# Awesome Go 中文版

[![Awesome](https://awesome.re/badge.svg)](https://github.com/sindresorhus/awesome)
[![Stars](https://img.shields.io/github/stars/Geek0ne/Awesome-Go-CN?style=social)](https://github.com/Geek0ne/Awesome-Go-CN/stargazers)
[![Forks](https://img.shields.io/github/forks/Geek0ne/Awesome-Go-CN?style=social)](https://github.com/Geek0ne/Awesome-Go-CN/forks)
[![Last Commit](https://img.shields.io/github/last-commit/Geek0ne/Awesome-Go-CN)](https://github.com/Geek0ne/Awesome-Go-CN/commits/main)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/Geek0ne/Awesome-Go-CN/pulls)

> **[Awesome Go](https://github.com/avelino/awesome-go) 的中文汉化版本** ——
> 收录 Go 生态中优秀的库、框架与工具，共 **84 个分类、3200+ 条目**，并持续与上游同步。
>
> **在线浏览**：[geek0ne.github.io/Awesome-Go-CN](https://geek0ne.github.io/Awesome-Go-CN/)（支持全文搜索，分类独立成页）

覆盖 Web 框架、数据库与 ORM、并发与性能、微服务、云原生、AI 与机器学习等方向，
可作为 **Golang 学习路线**、技术选型与日常开发的参考索引。

## 关于本项目

这是对上游项目 [avelino/awesome-go](https://github.com/avelino/awesome-go)（**186K Stars**）的**中文翻译版本**。

- **分类标题、条目描述已汉化**为中文，**库名、框架名、命令、字段等专有名词保持英文原样**，方便检索与对照
- 每条目的**链接均指向原项目地址**，功能与上游完全一致
- 持续跟踪上游更新，上游新增或修改的条目会陆续翻译同步

## 快速导航

- 按分类浏览：见下方[目录](#contents)
- 按热度浏览：见上游的 [Star History](https://star-history.com/#avelino/awesome-go)
- 贡献新条目：请遵循上游的[贡献指南](#contribution)
- **同步上游更新**：GitHub Actions 每日自动**检查**上游差异，有变化会开启带 `上游同步` 标签的 Issue；
  翻译、重建与推送由人工执行，完整流程见 [SYNC-GUIDE.md](SYNC-GUIDE.md)

## 致谢与许可

本项目内容翻译自 [avelino/awesome-go](https://github.com/avelino/awesome-go)，原作者 **Thiago Avelino**。

上游项目采用 [MIT 许可证](https://github.com/avelino/awesome-go/blob/main/LICENSE)。本中文翻译版本沿用同一许可协议，版权归原作者所有。

如发现翻译有误或有更好的译法，欢迎提交 PR。

---

"""

blocks = json.loads(Path("blocks.json").read_text(encoding="utf-8"))

# 找到「目录」标题的块索引，从它开始保留
start = next(
    i for i, b in enumerate(blocks)
    if b["type"] == "heading" and b["text"] == "目录"
)
body_blocks = blocks[start:]
body = render(body_blocks, anchors=True)

# 目录标题本身也钉锚点，保持 #contents 可跳转
# 渲染器可能已为该标题注入同名锚点，先判重避免产生重复 id
if 'id="contents"' not in body:
    body = body.replace("## 目录", '<a id="contents"></a>\n## 目录', 1)

out = HEADER + body
Path("README.md").write_text(out, encoding="utf-8")

print(f"README.md 生成完成")
print(f"  总字符   : {len(out):,}")
print(f"  总行数   : {out.count(chr(10)) + 1:,}")
print(f"  头部替换 : 前 {start} 块（上游英文头部）")
print(f"  目录保留 : 从第 {start} 块起，含 {sum(1 for b in body_blocks if b.get('anchor'))} 个锚点")