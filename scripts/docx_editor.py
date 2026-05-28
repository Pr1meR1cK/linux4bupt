"""Core .docx XML editor using xml.dom.minidom only.

Preserves original document formatting (Times 10.5pt body text).
Answers are inserted as new paragraphs after matched keyword locations.

Usage:
    editor = DocxEditor(work_dir)
    editor.load()
    editor.insert_answer_after("写一个脚本", answer_paragraphs)
    editor.save()
"""

import os
import xml.dom.minidom as minidom

NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


class DocxEditor:
    """Edit word/document.xml preserving original formatting."""

    def __init__(self, work_dir: str):
        self.work_dir = work_dir
        self.doc_path = os.path.join(work_dir, "word", "document.xml")
        self.doc = None  # minidom.Document

    def load(self):
        """Parse document.xml into DOM."""
        self.doc = minidom.parse(self.doc_path)

    def save(self):
        """Write DOM back to document.xml."""
        xml_str = self.doc.toxml(encoding="UTF-8")
        with open(self.doc_path, "wb") as f:
            f.write(xml_str)

    def extract_all_text(self) -> str:
        """Extract all text content from the document.

        Paragraphs are separated by newlines.
        """
        if self.doc is None:
            raise RuntimeError("Document not loaded. Call load() first.")
        paras = []
        for p in self.doc.getElementsByTagNameNS(NS, "p"):
            para_text = self._paragraph_text(p)
            paras.append(para_text)
        return "\n".join(paras)

    def find_paragraph_with_text(self, keyword: str):
        """Find the first paragraph element containing keyword text.

        Returns the <w:p> element or None.
        """
        for p in self.doc.getElementsByTagNameNS(NS, "p"):
            full_text = self._paragraph_text(p)
            if keyword in full_text:
                return p
        return None

    def insert_after(self, target_para, new_elements: list):
        """Insert new_elements (list of <w:p>) after target_para."""
        parent = target_para.parentNode
        next_sibling = target_para.nextSibling
        for el in new_elements:
            parent.insertBefore(el, next_sibling)

    def insert_answer_after_keyword(self, keyword: str,
                                    paragraphs: list) -> bool:
        """Find paragraph containing keyword and insert answer after it.

        Returns True if keyword was found and insertion succeeded.
        """
        target = self.find_paragraph_with_text(keyword)
        if target is None:
            return False
        self.insert_after(target, paragraphs)
        return True

    def _paragraph_text(self, p) -> str:
        """Get concatenated text from a <w:p> element."""
        texts = []
        for t in p.getElementsByTagNameNS(NS, "t"):
            if t.firstChild and t.firstChild.nodeType == t.TEXT_NODE:
                texts.append(t.firstChild.nodeValue)
        return "".join(texts)
