"""Handler for text/narrative discussion questions."""

import os, sys
_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)

from scripts.handlers.base import AbstractQuestionHandler, AnswerResult


class DiscussionHandler(AbstractQuestionHandler):
    """Handle discussion/text-based questions."""

    def can_handle(self, question) -> bool:
        return question.question_type.name == "DISCUSSION"

    def generate_answer(self, question, context: dict) -> AnswerResult:
        """Generate a text answer.

        context should include:
            - 'answer_text': str (the answer in narrative form)
            - 'builder': XmlBuilder instance
        """
        builder = context.get("builder")
        if builder is None:
            raise ValueError("context must include 'builder' (XmlBuilder)")

        answer_text = context.get("answer_text", "")

        paragraphs = []
        paragraphs.append(builder.answer_header())
        for para in answer_text.split("\n"):
            para = para.strip()
            if para:
                paragraphs.append(builder.body_paragraph(para, indent="420"))

        return AnswerResult(
            xml_paragraphs=paragraphs,
            note_text=answer_text,
            metadata={"question_type": "DISCUSSION"}
        )
