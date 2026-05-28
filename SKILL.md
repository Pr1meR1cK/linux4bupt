---
name: linux4bupt
description: Use when processing Linux course homework in .doc format — reading assignment files, writing shell scripts, recording terminal output, and inserting answers into .doc templates. Triggers on: Linux 作业, .doc homework, shell scripting assignments, /linux4bupt. SKIP: non-Linux-course assignments, general shell scripting unrelated to homework .doc files.
license: MIT
---

# Linux 课程作业自动化 (linux4bupt)

自动化处理 Linux 课程作业：读题 → 写脚本 → 录制终端证据 → 插入 .doc 保留原格式 → 输出提交文件。

> **适用场景**：作业文件为 .doc 格式，包含 Shell 脚本编写、命令演示、文本论述等题型。
> **注意**：本 skill 的工作流基于特定教师的作业模板设计（"今天作业"标记、提交命名规范等）。如果换一位授课老师，作业格式可能不同，请先检查作业文件格式是否匹配后再使用。

## Quick Start

首次使用时，skill 会自动检测配置并提示输入学生信息（姓名、学号、班级）。

也可以手动配置：

```bash
/usr/bin/python3 ~/.claude/skills/linux4bupt/scripts/orchestrator.py --config
```

之后每次作业只需在对话中说"处理 XX 作业"或"做一下 X月X日 的 Linux 作业"，skill 会自动加载并处理。

## Core Workflow

当用户提供一份 Linux 课程空白作业文件时，按以下流程处理：

### Step 1: 读取作业文件

```
原始 .doc 文件 → textutil 转 .docx → 解包为 ZIP → 读取 word/document.xml
```

关键工具：
- `/usr/bin/textutil` — macOS 自带文档转换
- `scripts/utils/zip_packager.py` — 标准库解包/打包

### Step 2: 解析题目

```python
from scripts.question_parser import parse_questions_from_docx_editor
from scripts.docx_editor import DocxEditor

editor = DocxEditor(work_dir)
editor.load()
questions = parse_questions_from_docx_editor(editor)
```

每道题被解析为 `Question` 对象，包含题号、原文、题型（SCRIPT/COMMAND/DISCUSSION/MIXED）、关键词、锚点定位词。

### Step 3: 生成答案

根据题型路由到对应 handler：

| 题型 | Handler | 策略 |
|------|---------|------|
| SCRIPT | `handlers/script_handler.py` | 编写 .sh 脚本 → `script` 录制终端 → 构建代码+输出段落 |
| COMMAND | `handlers/command_handler.py` | 组合命令序列 → `script` 录制 → 构建操作演示段落 |
| DISCUSSION | `handlers/discussion_handler.py` | 生成论述文字 → 构建格式化正文段落 |

**脚本生成注意事项：**
- 使用 `/bin/bash` shebang
- 命令使用绝对路径（`/bin/cat`, `/bin/ls` 等），因为 macOS script 环境 PATH 受限
- 每道题至少测试两组输入：合法输入验证正确性 + 非法输入验证 test 校验
- 脚本写入 `/tmp/`，执行后清理

### Step 4: 录制终端证据

使用 `scripts/terminal_capture.py` 封装 `/usr/bin/script` 命令：

```python
from scripts.terminal_capture import capture_script_execution

# 录制脚本执行过程
output_lines = capture_script_execution(
    "/tmp/q1_script.sh",
    inputs=["5", "abc"]  # 合法 + 非法输入
)
```

录制内容包括：源码展示（`cat xxx.sh`）+ 执行过程 + 输出结果。用 `utils/terminal_cleaner.py` 清理控制字符。

### Step 5: 插入答案到 docx

使用 `scripts/utils/xml_builder.py` 构建 OOXML 段落，使用 `scripts/docx_editor.py` 定位插入点：

```python
from scripts.utils.xml_builder import XmlBuilder, build_answer_block
from scripts.docx_editor import DocxEditor

editor = DocxEditor(work_dir)
editor.load()
builder = XmlBuilder(editor.doc)

# 构建自然风格的答案块（无模板标签）
paras = build_answer_block(
    builder, code_lines, terminal_lines,
    intro_text="首先编写 xxx.sh 脚本，...：",
    note_text="可以看到 xxx。结果正确。"
)

# 关键：用题目的最后一行文字做锚点，确保答案在整个题目之后
editor.insert_answer_after_keyword('显示该脚本的文件名和进程号', paras)
```

格式约定：
- 正文：Times 10.5pt（与原文档一致）
- 代码/终端：Courier New 9pt，深灰色 #333333
- "A：" 用加粗标记（保持学生作业习惯）
- **禁止使用模板标签**：不要出现"脚本代码："、"终端执行结果："等分段标题
- 使用自然语言过渡：如"首先编写脚本..."、"在终端中执行..."、"可以看到..."
- 锚点选择：**使用题目最后一行作为锚点**，确保答案出现在完整题目之后，不截断题干

### Step 6: 打包输出

```python
# Repack as .docx
from scripts.utils.zip_packager import repack_docx
repack_docx(work_dir, "output.docx")

# Convert to .doc (submission format)
# /usr/bin/textutil -convert doc -output 日期-班级-学号-姓名.doc output.docx
```

## 完整端到端流程示例

以 5.22 作业为例，三道脚本题目的处理：

```
1. textutil 将 linux-作业-2026-05-22.doc 转为 .docx
2. 解包，解析出 3 道 SCRIPT 类型题目
3. 逐题处理：
   Q1 "写一个脚本计算阶乘"
     → 生成 factorial.sh（read + test 校验 + for + let）
     → script 录制：cat factorial.sh → bash factorial.sh（输入5和abc）
     → 构建 XML 答案块 → 插入 "1.写一个脚本" 之后
   Q2 "计算奇数总和"
     → 生成 odd_sum.sh（read + test + for + if分支 + let累加）
     → script 录制 → 插入 "4.let完成累加运算" 之后
   Q3 "统计被3整除"
     → 生成 divisible_by_3.sh（双read + test校验 + 分支交换区间 + for + let计数）
     → script 录制 → 插入 "4.let 计数统计" 之后
4. 打包 .docx → textutil 转 .doc
5. 输出: 2026-05-22-班级-学号-姓名.doc（按配置的命名格式）
```

## 项目配置

配置文件位置：`<项目根>/.claude/linux-hw-config.json`

```json
{
  "student": {
    "name": "张三",
    "student_id": "2023000000",
    "class_id": "2023000000"
  },
  "course": {
    "teacher_email": "teacher@example.com"
  },
  "output": {
    "name_pattern": "{date}-{class_id}-{student_id}-{name}",
    "output_dir": "./"
  }
}
```

也可通过环境变量覆盖：`LINUX_HW_STUDENT_NAME`, `LINUX_HW_STUDENT_ID`, `LINUX_HW_CLASS_ID`。

## 扩展新题型

在 `scripts/handlers/` 下创建新的 handler 文件，继承 `AbstractQuestionHandler`：

```python
from handlers.base import AbstractQuestionHandler, AnswerResult

class ServiceHandler(AbstractQuestionHandler):
    def can_handle(self, question) -> bool:
        return "systemd" in question.raw_text or "服务" in question.raw_text

    def generate_answer(self, question, context: dict) -> AnswerResult:
        builder = context["builder"]
        # ... build answer paragraphs ...
        return AnswerResult(xml_paragraphs=[...])
```

orchestrator 通过 `__subclasses__()` 自动发现所有 handler。

## 扩展新章节

后续可添加 `scripts/templates/` 目录，为不同章节提供知识模板：

```python
# templates/chapter17_gdb.py
class Chapter17Gdb(ChapterTemplate):
    chapter_number = 17
    keywords = ["gdb", "调试", "断点", "backtrace"]
    reference_commands = ["/usr/bin/gdb", "/usr/bin/gcc"]
```

模板为 LLM 提供章节特定的代码生成提示，提高答案质量。

## 依赖

仅需 macOS 自带工具 + Python 3 标准库，零 pip 依赖：

| 工具 | 路径 | 用途 |
|------|------|------|
| python3 | `/usr/bin/python3` | 脚本执行 |
| textutil | `/usr/bin/textutil` | .doc ↔ .docx 转换 |
| script | `/usr/bin/script` | 终端录制 |
| bash | `/bin/bash` | Shell 脚本执行 |

## 常见问题

**Q: textutil 转换失败？**
手动用 Word/WPS 将 .doc 另存为 .docx，再运行流程。

**Q: 解析不到题目？**
确认文档中包含"今天作业"标记。如果是不同格式，可修改 `question_parser.py` 中的 `QUESTION_MARKER`。

**Q: 脚本中的中文乱码？**
使用 heredoc 方式 (`/bin/cat > file << 'EOF'`) 写入脚本文件，不要用 Write 工具直接写中文内容到 shell 脚本。
