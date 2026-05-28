"""Parse Linux homework .docx to extract question objects.

Detects question types: SCRIPT, COMMAND, DISCUSSION, MIXED.
Distinguishes top-level questions from sub-requirements.
"""

import re
from dataclasses import dataclass, field
from enum import Enum, auto


class QuestionType(Enum):
    SCRIPT = auto()       # 脚本编写题
    COMMAND = auto()      # 命令演示题
    DISCUSSION = auto()   # 文本论述题
    MIXED = auto()        # 混合题


@dataclass
class Question:
    number: int
    raw_text: str          # Full question text including requirements
    question_type: QuestionType
    keywords: list = field(default_factory=list)
    requirements: list = field(default_factory=list)
    # Keyword used to locate this question's position in docx XML
    anchor_keyword: str = ""


QUESTION_MARKERS = ["今天作业", "作业 ："]

# Matches a top-level question: line starting with single digit + . or ：
TOP_LEVEL_RE = re.compile(
    r'(?:^|\n)(\d+)\s*[\.\．\：]\s*([^\n]+)',
    re.MULTILINE
)


def parse_questions_from_text(full_text: str) -> list:
    """Extract Question objects from the document text.

    Two-pass approach:
      1. Find all numbered items after the "今天作业" marker.
      2. Classify each: if it follows "题目要求：" or is a short requirement
         fragment, it belongs to the preceding top-level question.
    """
    # Find the question section
    marker_idx = -1
    for marker in QUESTION_MARKERS:
        idx = full_text.find(marker)
        if idx != -1:
            marker_idx = idx
            break

    if marker_idx == -1:
        return []

    section_text = full_text[marker_idx:]

    # Find all numbered items
    items = []  # [(number, title_line, full_text_until_next, start_pos)]
    matches = list(TOP_LEVEL_RE.finditer(section_text))

    for i, m in enumerate(matches):
        num = int(m.group(1))
        title = m.group(2).strip()
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(section_text)
        body = section_text[start:end].strip()
        items.append((num, title, body))

    # Phase 1: create all candidate questions from regex matches
    candidates = []
    for num, title, body in items:
        q_type = _detect_type(body)
        keywords = _extract_keywords(body)
        reqs = _extract_numbered_requirements(body)
        anchor = _build_anchor(title, body)

        candidates.append(Question(
            number=num,
            raw_text=body,
            question_type=q_type,
            keywords=keywords,
            requirements=reqs,
            anchor_keyword=anchor,
        ))

    # Phase 2: merge sub-requirements into parent questions.
    # A candidate is a sub-requirement if:
    #   - It does NOT contain "题目要求" (top-level questions with reqs have this)
    #   - It DOES contain requirement-like keywords
    #   - It's short (< 25 chars in raw_text first line)
    questions = []
    for c in candidates:
        is_sub = _looks_like_requirement(
            c.raw_text.split("\n")[0] if c.raw_text else "",
            c.raw_text
        )

        if is_sub and questions:
            # Merge into the previous question
            parent = questions[-1]
            parent.requirements.append(
                c.raw_text.split("\n")[0].strip() if c.raw_text else ""
            )
            parent.raw_text += "\n" + c.raw_text
            # Re-detect type after merge
            parent.question_type = _detect_type(parent.raw_text)
        else:
            questions.append(c)

    # Phase 3: re-number sequentially and re-detect types
    for i, q in enumerate(questions, 1):
        q.number = i
        # Re-detect type using full merged text
        q.question_type = _detect_type(q.raw_text)

    return questions


def parse_questions_from_docx_editor(editor) -> list:
    """Parse questions using a loaded DocxEditor instance."""
    text = editor.extract_all_text()
    return parse_questions_from_text(text)


def _looks_like_requirement(title: str, body: str) -> bool:
    """Heuristic: is this a sub-requirement rather than a top-level question?

    Strategy: check for top-level markers FIRST, then for requirement markers.
    Default to NOT a requirement (treat as top-level question).
    """
    title_clean = title.strip()
    title_lower = title_clean.lower()

    # --- Top-level question indicators (check FIRST) ---
    question_keywords = ["写一个脚本", "写脚本", "编写脚本", ".sh",
                         "计算", "统计", "怎样", "如何", "简述",
                         "说明", "区别", "写一个程序", "脚本"]
    if any(kw in title_clean for kw in question_keywords):
        return False

    # If body contains "题目要求", it's a top-level question
    if "题目要求" in body:
        return False

    # --- Sub-requirement indicators ---
    req_keywords = ["test", "for ", "for循环", "let", "分支", "遍历",
                    "累加", "校验", "读取", "计数", "依次", "交互"]
    if any(kw in title_lower for kw in req_keywords):
        return True

    # Very short items are likely requirements
    if len(title_clean) < 12:
        return True

    # Default: treat as top-level question
    return False


def _extract_numbered_requirements(text: str) -> list:
    """Extract numbered sub-requirements from question body.

    Looks for patterns like:
        1 .交互读取
        2.test校验
        1.依次读取
    after a "题目要求：" header.
    """
    reqs = []
    req_idx = text.find("题目要求")
    if req_idx == -1:
        return reqs

    req_section = text[req_idx:]
    # Match numbered items within requirements section
    pattern = re.findall(r'\d+\s*[\.\．]\s*(.+?)(?=\n\d+\s*[\.\．]|\n\n|\Z)',
                         req_section, re.DOTALL)
    for r in pattern:
        r_clean = r.strip().replace('\n', ' ')
        if len(r_clean) > 3:
            reqs.append(r_clean)
    return reqs


def _detect_type(text: str) -> QuestionType:
    """Heuristic question type detection."""
    script_hints = ["写一个脚本", "写脚本", "编写脚本", ".sh", "#!/bin/bash",
                    "写一个程序", "shell"]
    command_hints = ["运行", "执行", "拷屏", "显示", "命令",
                     "怎样", "如何查看", "登录"]
    discussion_hints = ["区别", "理解", "说明", "简述", "总结", "举例",
                        "验证", "为什么", "意义", "GPL"]

    has_script = any(h in text for h in script_hints)
    has_command = any(h in text for h in command_hints)
    has_discussion = any(h in text for h in discussion_hints)

    if has_script and (has_command or has_discussion):
        return QuestionType.MIXED
    if has_script:
        return QuestionType.SCRIPT
    if has_command:
        return QuestionType.COMMAND
    return QuestionType.DISCUSSION


def _extract_keywords(text: str) -> list:
    """Extract technical keywords from question text."""
    known_keywords = [
        "test", "for", "let", "read", "echo", "if", "while",
        "chmod", "chown", "chgrp", "find", "grep", "sed", "awk",
        "cat", "cp", "mv", "rm", "ln", "mount", "rpm", "yum",
        "gcc", "gdb", "makefile", "split", "md5sum", "diff",
        "vi", "useradd", "groupadd", "userdel", "passwd",
        "正则", "通配符", "软链接", "硬链接", "重定向", "管道",
    ]
    found = []
    text_lower = text.lower()
    for kw in known_keywords:
        if kw.lower() in text_lower:
            found.append(kw)
    return found


def _build_anchor(title: str, body: str) -> str:
    """Build an anchor keyword for XML insertion positioning.

    Strategy: use the title (first line of question) as anchor.
    For questions with requirements, use the LAST requirement line
    so answers appear after all requirements.
    """
    reqs = _extract_numbered_requirements(body)
    if reqs:
        last_req = reqs[-1]
        return last_req[:30] if len(last_req) > 30 else last_req

    # Otherwise use the question title
    title_clean = title.strip()
    return title_clean[:30] if len(title_clean) > 30 else title_clean
