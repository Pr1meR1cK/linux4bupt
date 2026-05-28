"""Handler for command demonstration questions.

Handles questions that ask to run specific commands and
screenshot/document the output.
"""

import os, sys
_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)

from scripts.handlers.base import AbstractQuestionHandler, AnswerResult


class CommandHandler(AbstractQuestionHandler):
    """Handle command-demonstration questions."""

    def can_handle(self, question) -> bool:
        return question.question_type.name == "COMMAND"

    def generate_answer(self, question, context: dict) -> AnswerResult:
        """Generate answer for a command demonstration question.

        context should include:
            - 'commands': list of str (the commands to demonstrate)
            - 'terminal_output': list of str (cleaned script recording lines)
            - 'explanation': str (explanation text)
            - 'builder': XmlBuilder instance
        """
        from scripts.utils.xml_builder import build_answer_block

        builder = context.get("builder")
        if builder is None:
            raise ValueError("context must include 'builder' (XmlBuilder)")

        commands = context.get("commands", [])
        terminal_output = context.get("terminal_output", [])
        explanation = context.get("explanation", "")

        command_text = "\n".join(commands) if commands else ""

        paragraphs = build_answer_block(
            builder,
            command_text.split("\n") if command_text else [],
            terminal_output,
            explanation
        )

        return AnswerResult(
            xml_paragraphs=paragraphs,
            note_text=explanation,
            metadata={"question_type": "COMMAND"}
        )
