"""Configuration loading with three-tier priority.

Priority: Env vars > project-level JSON > skill default JSON.

Environment variables:
    LINUX_HW_STUDENT_NAME   - 姓名
    LINUX_HW_STUDENT_ID     - 学号
    LINUX_HW_CLASS_ID       - 班级
    LINUX_HW_OUTPUT_DIR     - 输出目录 (default: ./)
"""

import json
import os

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONFIG_PATH = os.path.join(SKILL_DIR, "config", "default_config.json")

DEFAULT_CONFIG = {
    "student": {
        "name": "",
        "student_id": "",
        "class_id": "",
    },
    "course": {
        "teacher_email": "teacher@example.com",
    },
    "output": {
        "name_pattern": "{date}-{class_id}-{student_id}-{name}",
        "output_dir": "./",
    },
}


def load_config(project_dir: str = None) -> dict:
    """Load configuration, merging from all sources.

    Args:
        project_dir: optional path to search for project-level config.json.
                     If None, searches from cwd upward.

    Returns:
        Merged config dict.
    """
    # Layer 1: skill default
    config = dict(DEFAULT_CONFIG)

    # Try loading skill-level default_config.json if it exists
    if os.path.exists(DEFAULT_CONFIG_PATH):
        try:
            with open(DEFAULT_CONFIG_PATH, 'r') as f:
                skill_default = json.load(f)
            _deep_merge(config, skill_default)
        except Exception:
            pass

    # Layer 2: project-level config
    project_config = _find_project_config(project_dir)
    if project_config:
        try:
            with open(project_config, 'r') as f:
                project_data = json.load(f)
            _deep_merge(config, project_data)
        except Exception:
            pass

    # Layer 3: environment variables (highest priority)
    env_overrides = {
        "student.name": os.environ.get("LINUX_HW_STUDENT_NAME"),
        "student.student_id": os.environ.get("LINUX_HW_STUDENT_ID"),
        "student.class_id": os.environ.get("LINUX_HW_CLASS_ID"),
        "output.output_dir": os.environ.get("LINUX_HW_OUTPUT_DIR"),
    }
    for key_path, value in env_overrides.items():
        if value is not None:
            _set_nested(config, key_path, value)

    return config


def save_project_config(config: dict, project_dir: str = None):
    """Save current config as project-level config."""
    target = os.path.join(project_dir or os.getcwd(),
                          ".claude", "linux-hw-config.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)

    # Only save student and course sections
    save_data = {
        "student": config.get("student", {}),
        "course": config.get("course", {}),
        "output": config.get("output", {}),
    }
    with open(target, 'w') as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)
    return target


def prompt_config() -> dict:
    """Interactively prompt for student info. Returns merged config."""
    config = load_config()
    student = config.setdefault("student", {})

    if not student.get("name"):
        student["name"] = input("请输入姓名: ").strip()
    if not student.get("student_id"):
        student["student_id"] = input("请输入学号: ").strip()
    if not student.get("class_id"):
        student["class_id"] = input("请输入班级: ").strip()

    return config


def _find_project_config(project_dir: str = None) -> str:
    """Search for .claude/linux-hw-config.json from start_dir upward."""
    start = project_dir or os.getcwd()
    current = os.path.abspath(start)
    while True:
        candidate = os.path.join(current, ".claude", "linux-hw-config.json")
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def _deep_merge(base: dict, overlay: dict):
    """Recursively merge overlay into base."""
    for key, value in overlay.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def _set_nested(d: dict, key_path: str, value):
    """Set a nested dict value by dot-separated key path."""
    keys = key_path.split(".")
    for key in keys[:-1]:
        d = d.setdefault(key, {})
    d[keys[-1]] = value
