# Changelog

All notable changes to this project are documented here.

## 0.1.0

- Recursive directory scanner with hidden-file filtering.
- Classification rules by extension, filename keyword, size and
  modification time, with built-in office categories
  (文档 / 表格 / 演示 / 图片 / 压缩包 / 音频 / 视频 / 代码 / 其他).
- Batch renaming with template variables `{date}`, `{seq}`, `{name}`,
  `{ext}`, `{category}`, `{size}`, zero-padded sequences and automatic
  conflict avoidance.
- Duplicate detection via size prescreen plus SHA-256 confirmation,
  with a JSON-serializable report.
- Archive planning for `year_month`, `category_year`, `category` and
  `year_month_category` layouts.
- JSON execution journal: dry-run by default, real runs refuse to
  overwrite, partial failures still journal completed moves, and any
  executed journal can be rolled back to the original layout.
- End-to-end `organize_directory` helper and a runnable demo.
