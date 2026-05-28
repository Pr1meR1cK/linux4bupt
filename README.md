# linux4bupt — Linux 课程作业自动化

[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blue)](https://claude.ai/code)
[![Platform](https://img.shields.io/badge/platform-macOS-lightgrey)](#局限性)
[![License](https://img.shields.io/badge/license-MIT-green)](./LICENSE.txt)
[![Version](https://img.shields.io/badge/version-0.1.0-orange)](https://github.com/Pr1meR1cK/linux4bupt)

> 自动化处理 Linux 课程作业：读题 → 写脚本 → 录制终端证据 → 插入 .doc 保留原格式 → 输出提交文件。

### 效率对比

| | 之前（手动） | 现在（linux4bupt） |
|---|---|---|
| 单次作业耗时 | ~60 分钟 | **~2 分钟** |
| 主要时间消耗 | 读题理解、手写脚本、调试、截图贴图、排版 | 对话触发 → 自动完成 |
| 出错率 | 高（漏题、格式错误、截图遗漏） | 低（锚点对齐、格式继承、全量检查） |

**目前仅支持 macOS 用户。** 核心依赖 `/usr/bin/textutil` 和 `/usr/bin/script` 为 macOS 独占工具。Linux / Windows 用户暂时无法使用。后续可通过替换文档转换和终端录制后端来扩展跨平台支持（PR welcome）。

## 适用场景

本 skill 专门针对以下场景设计：

- 课程作业以 **.doc / .docx** 文件分发，内含题面和提交格式要求
- 题目类型包括 **Shell 脚本编写**、**命令演示**、**文本论述**
- 作业模板包含 "今天作业" 标记，提交文件有固定命名规范（日期-班级-学号-姓名.doc）
- 需要在 macOS 上完成上机操作并导出 .doc 提交文件

## 局限性

> **重要：本 skill 的工作流高度依赖特定教师的作业模板格式。**

1. **作业格式耦合**：题目解析依赖 "今天作业" 标记和编号格式（"1.xxx", "2：xxx"）。如果换一位授课老师，作业要求、题目格式、提交命名规范都可能不同，此时 skill 的部分功能（尤其是自动解析和命名）可能无法正常工作。
2. **仅支持 macOS**：依赖 `/usr/bin/textutil`（.doc/.docx 转换）和 `/usr/bin/script`（终端录制），这两个是 macOS 独占工具。
3. **仅支持 .doc 格式**：输入必须是 Microsoft Word .doc 或 .docx 格式。
4. **非通用 Shell 编程工具**：不会帮你学 Shell，只是帮你完成固定格式的作业。如果你需要学习 Shell 编程本身，请配合教材或课程 slides 使用。

**使用前请检查你的作业文件格式是否匹配。如果不确定，先用 `textutil` 导出作业文本内容，确认包含 "今天作业" 等标记。**

## 安装

将 `linux4bupt/` 目录放入 `~/.claude/skills/`：

```bash
cp -r linux4bupt ~/.claude/skills/
```

Claude Code 会自动发现并加载该 skill。在对话中输入 `/linux4bupt` 或提及 "Linux 作业" 即可触发。

## 首次使用

首次使用时，skill 会检测是否已配置学生信息。如果未配置，会交互式提示输入：

```
请输入姓名: 张三
请输入学号: 2023000000
请输入班级: 2023000000
```

配置会保存到项目目录的 `.claude/linux-hw-config.json`，不会随 skill 发布泄漏。

也可以通过环境变量配置：

```bash
export LINUX_HW_STUDENT_NAME="张三"
export LINUX_HW_STUDENT_ID="2023000000"
export LINUX_HW_CLASS_ID="2023000000"
```

## 使用方式

在 Claude Code 对话中：

```
/linux4bupt 处理 linux-作业-2026-05-22.doc
```

或简单说：

```
帮我做一下这周的 Linux 作业
```

Skill 会自动：
1. 将 .doc 转为 .docx
2. 解析题目（识别脚本题/命令题/论述题）
3. 编写 Shell 脚本并录制终端执行过程
4. 将答案自然插入原文档（保留原字体格式）
5. 输出命名为 `日期-班级-学号-姓名.doc` 的提交文件

## 依赖

仅需 macOS 自带工具 + Python 3 标准库，**零 pip 依赖**：

| 工具 | 路径 | 用途 |
|------|------|------|
| python3 | `/usr/bin/python3` | 脚本执行 |
| textutil | `/usr/bin/textutil` | .doc ↔ .docx 转换 |
| script | `/usr/bin/script` | 终端录制 |
| bash | `/bin/bash` | Shell 脚本执行 |

## 项目结构

```
linux4bupt/
├── SKILL.md                    # Skill 入口 + 完整工作流文档
├── README.md                   # 本文件
├── LICENSE.txt                 # MIT
├── config/
│   └── default_config.json     # 默认配置模板
└── scripts/
    ├── orchestrator.py         # 主流水线 (7 Phase)
    ├── config.py               # 三层配置加载
    ├── docx_editor.py          # XML 编辑核心 (xml.dom.minidom)
    ├── question_parser.py      # 题目解析 + 题型检测
    ├── terminal_capture.py     # script 命令封装
    ├── handlers/               # 题型处理器（可扩展）
    │   ├── base.py
    │   ├── script_handler.py
    │   ├── command_handler.py
    │   └── discussion_handler.py
    └── utils/                  # 工具模块
        ├── xml_builder.py
        ├── zip_packager.py
        └── terminal_cleaner.py
```

## 扩展

### 新题型

在 `scripts/handlers/` 下新增文件，继承 `AbstractQuestionHandler` 并实现 `can_handle()` 和 `generate_answer()` 方法。

### 新输出格式

修改 `orchestrator.py` 的 Phase 7，切换输出格式（当前为 .doc，可扩展为 PDF、Markdown 等）。

## License

MIT
