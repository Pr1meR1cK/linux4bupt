"""Terminal session recording via /usr/bin/script.

Captures real terminal output as evidence of script execution.
Works by creating wrapper scripts that feed inputs to the target script
under script's pseudo-terminal.
"""

import os
import sys
import subprocess
import tempfile

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)

from scripts.utils.terminal_cleaner import clean_terminal_output

SCRIPT_BIN = "/usr/bin/script"
BASH_BIN = "/bin/bash"
CAT_BIN = "/bin/cat"


def capture_script_execution(script_path: str,
                             inputs: list = None,
                             timeout: int = 30) -> list:
    """Record a shell script under 'script' and return cleaned output.

    Uses a wrapper approach: creates a temp wrapper that pipes inputs
    into the target script, then records that wrapper under 'script'.
    This avoids PTY stdin issues.

    Args:
        script_path: path to the .sh script
        inputs: list of strings to pipe to stdin (one per line)
        timeout: max seconds

    Returns:
        list of cleaned terminal output lines
    """
    output_file = tempfile.mktemp(suffix=".txt", prefix="terminal_")
    wrapper_file = tempfile.mktemp(suffix=".sh", prefix="wrapper_")

    try:
        # Build wrapper script that feeds inputs and runs target
        with open(wrapper_file, 'w') as f:
            fname = os.path.basename(script_path)
            f.write("#!/bin/bash\n")
            f.write(f'echo "[student@linux ~]$ cat {fname}"\n')
            f.write(f'{CAT_BIN} {script_path}\n')
            f.write("echo\n")
            f.write(f'echo "[student@linux ~]$ bash {fname}"\n')
            if inputs:
                # Pipe inputs into the target script
                input_str = "\\n".join(inputs)
                f.write(f'{BASH_BIN} {script_path} << "EOF"\n')
                for inp in inputs:
                    f.write(f'{inp}\n')
                f.write("EOF\n")
            else:
                f.write(f'{BASH_BIN} {script_path}\n')
            f.write(f'echo "[student@linux ~]$"\n')

        os.chmod(wrapper_file, 0o755)

        cmd = [SCRIPT_BIN, "-q", output_file, BASH_BIN, wrapper_file]
        subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

    except subprocess.TimeoutExpired:
        return ["[ERROR: script execution timed out]"]
    finally:
        if os.path.exists(wrapper_file):
            os.unlink(wrapper_file)

    # Read and clean the typescript file
    lines = []
    if os.path.exists(output_file):
        with open(output_file, 'r') as f:
            lines = f.readlines()
        os.unlink(output_file)

    return clean_terminal_output(lines)


def capture_command_sequence(commands: list,
                             timeout: int = 30) -> list:
    """Record a sequence of shell commands under 'script'.

    Args:
        commands: list of shell commands to execute (e.g. ['ls -la', 'pwd'])
        timeout: max seconds

    Returns:
        list of cleaned terminal output lines
    """
    wrapper_file = tempfile.mktemp(suffix=".sh", prefix="cmd_")

    with open(wrapper_file, 'w') as f:
        f.write("#!/bin/bash\n")
        for cmd in commands:
            f.write(f"echo '[student@linux ~]$ {cmd}'\n")
            f.write(f"{cmd}\n")

    os.chmod(wrapper_file, 0o755)

    try:
        return capture_script_execution(wrapper_file, timeout=timeout)
    finally:
        if os.path.exists(wrapper_file):
            os.unlink(wrapper_file)
