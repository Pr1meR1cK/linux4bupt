#!/usr/bin/env python3
"""Main pipeline orchestrator for Linux homework automation.

Phases:
    0. Load config
    1. Convert .doc -> .docx (if needed)
    2. Unpack .docx
    3. Parse questions
    4. Generate answers (routed to handlers)
    5. Insert answers into document.xml
    6. Repack .docx
    7. Convert .docx -> .doc, rename to submission format
"""

import os
import sys
import shutil
import tempfile
import subprocess
from datetime import date

# Add skill scripts to path
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

from scripts.config import load_config, prompt_config, save_project_config
from scripts.utils.zip_packager import unpack_docx, repack_docx, verify_docx
from scripts.utils.xml_builder import XmlBuilder
from scripts.docx_editor import DocxEditor
from scripts.question_parser import parse_questions_from_docx_editor

TEXTUTIL = "/usr/bin/textutil"


def run_pipeline(input_path: str,
                 output_dir: str = None,
                 config: dict = None) -> str:
    """Execute the full homework automation pipeline.

    Args:
        input_path: path to the blank .doc or .docx homework file
        output_dir: directory for output file (default from config)
        config: loaded config dict (if None, loads automatically)

    Returns:
        path to the generated .doc submission file
    """
    work_dir = tempfile.mkdtemp(prefix="linux_hw_")

    try:
        # Phase 0: Config
        if config is None:
            config = load_config()
        student = config.get("student", {})
        name = student.get("name", "")
        sid = student.get("student_id", "")
        cid = student.get("class_id", "")
        out_dir = output_dir or config.get("output", {}).get("output_dir", "./")
        name_pattern = config.get("output", {}).get(
            "name_pattern", "{date}-{class_id}-{student_id}-{name}"
        )

        # Phase 1: Convert to .docx if needed
        print(f"[Phase 1] Processing: {input_path}")
        if input_path.lower().endswith('.doc') and not input_path.lower().endswith('.docx'):
            docx_input = os.path.join(work_dir, "input.docx")
            _run_textutil("-convert", "docx", "-output", docx_input, input_path)
        elif verify_docx(input_path):
            docx_input = input_path
        elif input_path.lower().endswith('.docx'):
            # File has .docx extension but may be binary .doc format
            # Try textutil conversion first
            docx_input = os.path.join(work_dir, "input.docx")
            _run_textutil("-convert", "docx", "-output", docx_input, input_path)
            if not verify_docx(docx_input):
                raise ValueError(f"Cannot process file: {input_path}")
        else:
            raise ValueError(f"Unsupported file format: {input_path}")

        # Phase 2: Unpack
        print("[Phase 2] Unpacking .docx ...")
        doc_xml_path = unpack_docx(docx_input, work_dir)

        # Phase 3: Parse questions
        print("[Phase 3] Parsing questions ...")
        editor = DocxEditor(work_dir)
        editor.load()
        questions = parse_questions_from_docx_editor(editor)
        print(f"  Found {len(questions)} question(s):")
        for q in questions:
            print(f"    Q{q.number}: [{q.question_type.name}] "
                  f"anchor='{q.anchor_keyword[:40]}...'")

        if not questions:
            print("  WARNING: No questions detected. "
                  "The document format may be unexpected.")
            # Still output something with original content preserved
            editor.save()
        else:
            # Phase 4+5: For each question, Claude generates answer
            # (handled by the LLM at runtime via SKILL.md instructions)
            # The SKILL.md describes how to use xml_builder + handlers
            # to generate answers and insert them
            print("[Phase 4&5] Answer generation and insertion:")
            print("  -> This phase is driven by the LLM via SKILL.md.")
            print("  -> The skill provides utilities to build answers")
            print("  -> and insert them into the document.")
            print("  -> See: scripts/handlers/ for question-type handlers")
            print("  -> See: scripts/utils/xml_builder.py for OOXML builders")

        # Save the document after edits
        editor.save()

        # Phase 6: Repack
        print("[Phase 6] Repacking .docx ...")
        out_docx = os.path.join(work_dir, "output.docx")
        repack_docx(work_dir, out_docx)

        # Phase 7: Convert to .doc and rename
        print("[Phase 7] Converting to .doc ...")
        today = date.today().strftime("%Y-%m-%d")
        filename = name_pattern.format(
            date=today, class_id=cid, student_id=sid, name=name
        )
        output_path = os.path.join(out_dir, f"{filename}.doc")
        os.makedirs(out_dir, exist_ok=True)
        _run_textutil("-convert", "doc", "-output", output_path, out_docx)

        print(f"\nDone! -> {output_path}")
        return output_path

    finally:
        # Cleanup temp dir
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)


def _run_textutil(*args):
    """Run textutil with arguments. Raises on failure."""
    cmd = [TEXTUTIL] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"textutil failed: {result.stderr.strip()}")


# CLI entry point
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="Linux 课程作业自动化处理 (灵策)"
    )
    ap.add_argument("input", help="空白作业 .doc 或 .docx 文件路径")
    ap.add_argument("-o", "--output-dir", default=None,
                    help="输出目录 (默认: 当前目录)")
    ap.add_argument("--config", action="store_true",
                    help="交互式配置学生信息")
    args = ap.parse_args()

    if args.config:
        cfg = prompt_config()
        path = save_project_config(cfg)
        print(f"配置已保存至: {path}")
        _print_submission_guide(cfg)
        sys.exit(0)

    cfg = load_config()
    student = cfg.get("student", {})

    # First-run check: if any student info missing, prompt now
    if not all([student.get("name"), student.get("student_id"),
                student.get("class_id")]):
        print("检测到您是第一次使用 linux4bupt。请先配置学生信息：\n")
        cfg = prompt_config()
        path = save_project_config(cfg)
        print(f"\n配置已保存至: {path}\n")
        _print_submission_guide(cfg)
        student = cfg.get("student", {})
        if not all([student.get("name"), student.get("student_id"),
                    student.get("class_id")]):
            print("配置不完整，无法继续。")
            sys.exit(1)

    try:
        output_path = run_pipeline(args.input, output_dir=args.output_dir,
                                   config=cfg)
        print("\n" + "=" * 50)
        _print_submission_guide(cfg)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def _print_submission_guide(cfg: dict):
    """Print submission instructions based on config."""
    course = cfg.get("course", {})
    email = course.get("teacher_email", "teacher@example.com")
    print(f"""
  作业已生成完毕。

  提交步骤:
    1. 检查 .doc 文件内容是否完整
    2. 将文件作为附件发送至: {email}
    3. 邮件标题格式: 上课日期-班级-学号-姓名
    4. 收到邮件后系统会自动回复

  注意: 作业需在下节课之前提交。
""")
