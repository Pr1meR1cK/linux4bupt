"""Abstract base class for question type handlers.

New question types register via subclassing AbstractQuestionHandler.
The orchestrator discovers all handlers via __subclasses__().
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class AnswerResult:
    """Result of generating an answer for a question."""
    xml_paragraphs: list = field(default_factory=list)
    script_files: list = field(default_factory=list)
    terminal_sessions: list = field(default_factory=list)
    note_text: str = ""
    metadata: dict = field(default_factory=dict)


class AbstractQuestionHandler(ABC):
    """Base handler interface for question types.

    Subclass this to add support for new question types.
    The orchestrator auto-discovers subclasses via __subclasses__().
    """

    @abstractmethod
    def can_handle(self, question) -> bool:
        """Return True if this handler can process the given question."""
        ...

    @abstractmethod
    def generate_answer(self, question, context: dict) -> AnswerResult:
        """Generate an answer for the question.

        Args:
            question: Question object from question_parser
            context: dict with keys:
                - 'work_dir': str, temp working directory
                - 'config': dict, loaded configuration
                - 'slides_dir': str (optional), path to course slides

        Returns:
            AnswerResult with XML paragraphs, script files, and terminal output.
        """
        ...
