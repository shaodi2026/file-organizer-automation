# file-organizer-automation

[![Tests](https://github.com/xx6708603-sys/file-organizer-automation/actions/workflows/tests.yml/badge.svg)](https://github.com/xx6708603-sys/file-organizer-automation/actions/workflows/tests.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)

零依赖 Python 3.11+ 文件整理自动化工具，面向办公大批量文件整理场景：
递归扫描、按规则分类、模板批量重命名、重复文件检测、按年/月或分类/年
归档，所有移动操作写入 JSON 日志并可一键回滚。默认 dry-run，只出计划
不执行，确认后再真正移动。

## 使用场景

- 共享盘 / 下载目录 / 项目文件夹里堆积了几百上千个文档、表格、图片、
  压缩包，需要一次性按类型与年份归档。
- 财务、行政、法务等岗位每月把发票、合同、报表按统一命名模板
  （日期_分类_序号_原名）批量重命名后入档。
- 整理前先找出重复文件（同一份报告存了多份副本），避免归档后
  继续占空间、混淆版本。
- 整理动作必须可撤销：任何一次批量移动都能凭日志恢复原状。

## 安装

无第三方依赖，Python 3.11 及以上即可。

```bash
git clone <your-repo-url>
cd file-organizer-automation
# 直接以源码方式使用（无需安装）：
PYTHONPATH=src python3 examples/demo.py
# 或安装到当前环境：
pip install .
```

## Quick start

```python
from pathlib import Path
from file_organizer import organize_directory, rollback

# 1) 先 dry-run 看计划（默认不移动任何文件）
plan = organize_directory(
    source=Path("~/Downloads").expanduser(),
    target=Path("~/Archive").expanduser(),
    structure="category_year",          # 分类/年；另有 year_month 等
    rename_template="{date}_{category}_{seq}_{name}.{ext}",
    dry_run=True,
)
for action in plan.plan:
    print(action.src, "->", action.dst)
for group in plan.duplicates:
    print("重复组:", group.sha256[:12], group.paths)

# 2) 确认计划后真正执行，并写 JSON 日志
result = organize_directory(
    source=Path("~/Downloads").expanduser(),
    target=Path("~/Archive").expanduser(),
    structure="category_year",
    rename_template="{date}_{category}_{seq}_{name}.{ext}",
    journal_path=Path("~/Archive/journal.json").expanduser(),
    dry_run=False,
)

# 3) 如需撤销，凭日志回滚
rollback(Path("~/Archive/journal.json").expanduser())
```

核心 API（均可从 `file_organizer` 直接导入）：

- `scan_directory(root, recursive=True, include_hidden=False)`：
  递归扫描，返回排序后的 `FileInfo` 列表（路径、大小、修改时间）。
- `Classifier` / `classify_file` / `default_rules`：分类规则按
  扩展名、文件名关键词、大小区间、修改时间区间匹配（多条件 AND，
  规则按顺序首个命中生效）。内置分类：文档、表格、演示、图片、
  压缩包、音频、视频、代码、其他。
- `render_name` / `plan_renames`：模板变量 `{date}`、`{seq}`
  （补零）、`{name}`/`{stem}`、`{ext}`、`{category}`、
  `{size}`；与计划内及磁盘已有文件冲突时自动追加 `_1`、`_2`。
- `find_duplicates` / `duplicate_report`：先按文件大小预筛，
  再以 SHA-256 确认，输出重复组与浪费字节数。
- `build_archive_plan`：归档结构 `year_month`（年/月）、
  `category_year`（分类/年）、`category`、`year_month_category`。
- `execute_actions` / `rollback` / `write_journal` / `read_journal`：
  执行移动并写 JSON 日志；执行拒绝覆盖已有文件，中途失败也会
  把已完成部分写入日志以便回滚。
- `organize_directory`：扫描到执行的一站式入口。

自定义分类规则示例（发票优先于普通文档）：

```python
from file_organizer import ClassificationRule, Classifier

rules = [
    ClassificationRule(category="发票", keywords=("invoice", "发票")),
    ClassificationRule(category="大文件", min_size=10 * 1024 * 1024),
    ClassificationRule(category="文档", extensions=frozenset({"pdf", "docx"})),
]
classifier = Classifier(rules=rules)
```

## Demo

`examples/demo.py` 在临时目录构造 6 个真实文件（固定修改时间），
跑完整流程：dry-run 计划 -> 重复检测 -> 执行并写日志 -> 回滚。
运行方式：`PYTHONPATH=src python3 examples/demo.py`。
实际输出（与运行结果逐字一致）：

```text
== 1. dry-run plan (nothing moves) ==
classify: 产品照片.png -> 图片
classify: 备忘.xyz -> 其他
classify: 季度报告.pdf -> 文档
classify: 报告副本.pdf -> 文档
classify: 资料包.zip -> 压缩包
classify: 预算表.xlsx -> 表格
plan: inbox/产品照片.png -> archive/图片/2025/20251201_图片_001_产品照片.png
plan: inbox/备忘.xyz -> archive/其他/2024/20240615_其他_002_备忘.xyz
plan: inbox/季度报告.pdf -> archive/文档/2026/20260309_文档_003_季度报告.pdf
plan: inbox/报告副本.pdf -> archive/文档/2026/20260311_文档_004_报告副本.pdf
plan: inbox/资料包.zip -> archive/压缩包/2025/20251202_压缩包_005_资料包.zip
plan: inbox/预算表.xlsx -> archive/表格/2026/20260310_表格_006_预算表.xlsx
inbox files still present: 6

== 2. duplicate detection ==
duplicate group sha256=dcf81a5a7e4a... size=21 files=[季度报告.pdf, 报告副本.pdf]

== 3. execute with journal ==
executed moves: 6
archived: archive/其他/2024/20240615_其他_002_备忘.xyz
archived: archive/压缩包/2025/20251202_压缩包_005_资料包.zip
archived: archive/图片/2025/20251201_图片_001_产品照片.png
archived: archive/文档/2026/20260309_文档_003_季度报告.pdf
archived: archive/文档/2026/20260311_文档_004_报告副本.pdf
archived: archive/表格/2026/20260310_表格_006_预算表.xlsx
journal written: True

== 4. rollback ==
restored files: 6
back in inbox: 产品照片.png (18 bytes)
back in inbox: 备忘.xyz (9 bytes)
back in inbox: 季度报告.pdf (21 bytes)
back in inbox: 报告副本.pdf (21 bytes)
back in inbox: 资料包.zip (12 bytes)
back in inbox: 预算表.xlsx (17 bytes)
archive files remaining: 0
```

## 运行测试

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

测试全部使用 `tempfile` 真实文件系统，覆盖分类规则、重命名模板
与冲突避让、重复检测、归档计划、执行后回滚恢复，并包含随机
对照测试（随机生成文件树，与独立的暴力参考实现对照分类与重复
检测结果）。

## 限制

- 只做移动与重命名，不删除文件：重复文件只出报告，删除与否由
  使用者决定。
- 分类只看扩展名、文件名、大小与修改时间，不读取文件内容
  （重复检测的哈希除外），不做 OCR 或内容语义分类。
- 日期变量与归档年份取文件修改时间的 UTC 值；跨时区使用时
  年份边界可能与本地时间差一天。
- 执行时若目标文件已存在会拒绝覆盖并报错，已完成部分写入
  日志，可回滚；不处理跨设备移动的权限差异以外的特殊文件
  （符号链接按其指向的普通文件元数据处理，断链跳过）。
- 隐藏文件（路径任一段以点开头）默认跳过，可用
  `include_hidden=True` 显式包含。
- 日志为本地 JSON 文件，无并发锁；同一目录不要同时跑两个
  整理任务。

## 变现对接（办公自动化服务）

本仓库可作为办公自动化接单服务的交付核心：

- 服务形态：为中小企业、财务/行政团队、律所、电商运营提供
  "共享盘大整理"服务——扫描出分类与重复报告（dry-run 计划先
  给客户确认），确认后批量归档重命名，交付 JSON 日志作为
  可回滚凭证，客户可随时要求恢复原状。
- 收费方式：按文件量或按项目报价（如每 1000 个文件一个档位），
  报告（分类清单 + 重复组 + 浪费空间）可作为免费诊断引流，
  执行与回滚保障作为付费项。
- 扩展对接：在 `Classifier` 规则层按客户行业加关键词规则
  （发票、合同、简历、订单导出等），在归档层对接客户既有
  目录规范；后续可加定时任务做"每周自动整理下载目录"的
  订阅服务。
- 交付边界：只移动与重命名、永不删除、默认 dry-run 先确认、
  全程日志可回滚，这四条正是向客户承诺安全性的卖点。

## 路线图

- 规则配置文件（JSON/TOML）与命令行入口（`--dry-run`、`--rollback`）。
- 按内容特征分类（PDF 页数、图片尺寸、Office 文档属性）。
- 重复文件处置策略（保留最新/保留最短路径）与隔离目录模式。
- 增量整理：只处理上次日志之后新增或变更的文件。
- 整理报告导出（CSV/HTML）与定时任务模板。

## License

MIT，见 `LICENSE`。


## FAQ
### How can I organize a messy Downloads folder or shared drive safely?

Run organize_directory with dry_run=True (the default) to get a complete move plan plus duplicate groups without touching any file. Review the plan, then re-run with dry_run=False to execute. Files are classified by rules, renamed with your template, and archived into structures like category/year.
### What if the organization goes wrong — can I undo it?

Yes. Every executed run writes a JSON journal of moves, and rollback(journal) restores all files to their original paths. The demo verifies this end to end: after rollback, restored files are back in place and zero archive files remain.
### How does duplicate detection work?

Files are pre-filtered by size, then hashed with SHA-256. Files with identical hashes are reported as a duplicate group with all paths, so you can decide which copy to keep before archiving.
### Can I rename files to a company naming standard in bulk?

Yes — rename_template supports variables like {date}, {category}, {seq} (zero-padded sequence), {name}, and {ext}, e.g. {date}_{category}_{seq}_{name}.{ext} for date_category_001_originalname.pdf style archives, with automatic conflict avoidance.
---

*Need this adapted to your files and rules, or done for you? Custom service: [AI Workflow Automation — n8n / Make, end to end](https://www.fiverr.com/dishaodev/build-your-ai-workflow-automation-with-n8n-or-make-end-to-end-4329) (from $60). Related open-source tools: [mcp-files-analyst](https://github.com/xx6708603-sys/mcp-files-analyst), [document-template-engine](https://github.com/xx6708603-sys/document-template-engine), [pdf-toolkit-pro](https://github.com/xx6708603-sys/pdf-toolkit-pro).*
