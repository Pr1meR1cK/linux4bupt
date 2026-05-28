"""OOXML paragraph/run builder using xml.dom.minidom.

Zero external dependencies. All font sizes in half-points (10.5pt = "21").
"""

import xml.dom.minidom as minidom

NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# Font conventions
FONT_BODY = "Times"
FONT_CODE = "Courier New"
SIZE_BODY = "21"   # 10.5pt
SIZE_CODE = "18"   # 9pt
COLOR_CODE = "333333"
COLOR_BODY = None   # default (black)


class XmlBuilder:
    """Build OOXML elements for inserting into document.xml."""

    def __init__(self, dom: minidom.Document):
        self.dom = dom

    def create_run(self, text: str, font=FONT_BODY, size=SIZE_BODY,
                   bold=False, color=None):
        """Create a <w:r> element with formatting."""
        r = self.dom.createElementNS(NS, "w:r")
        rPr = self.dom.createElementNS(NS, "w:rPr")

        rFonts = self.dom.createElementNS(NS, "w:rFonts")
        rFonts.setAttributeNS(NS, "w:ascii", font)
        rFonts.setAttributeNS(NS, "w:hAnsi", font)
        rFonts.setAttributeNS(NS, "w:cs", font)
        rPr.appendChild(rFonts)

        sz = self.dom.createElementNS(NS, "w:sz")
        sz.setAttributeNS(NS, "w:val", size)
        rPr.appendChild(sz)

        szCs = self.dom.createElementNS(NS, "w:sz-cs")
        szCs.setAttributeNS(NS, "w:val", size)
        rPr.appendChild(szCs)

        if bold:
            b = self.dom.createElementNS(NS, "w:b")
            rPr.appendChild(b)
        if color:
            c = self.dom.createElementNS(NS, "w:color")
            c.setAttributeNS(NS, "w:val", color)
            rPr.appendChild(c)

        r.appendChild(rPr)
        t = self.dom.createElementNS(NS, "w:t")
        t.setAttribute("xml:space", "preserve")
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t.appendChild(self.dom.createTextNode(safe))
        r.appendChild(t)
        return r

    def create_paragraph(self, runs=None, indent=None, alignment="both"):
        """Create a <w:p> element."""
        p = self.dom.createElementNS(NS, "w:p")
        pPr = self.dom.createElementNS(NS, "w:pPr")
        jc = self.dom.createElementNS(NS, "w:jc")
        jc.setAttributeNS(NS, "w:val", alignment)
        pPr.appendChild(jc)
        if indent:
            ind = self.dom.createElementNS(NS, "w:ind")
            ind.setAttributeNS(NS, "w:first-line", indent)
            pPr.appendChild(ind)
        p.appendChild(pPr)
        if runs:
            for r in runs:
                p.appendChild(r)
        return p

    def body_paragraph(self, text, indent=None, bold=False):
        """A normal body paragraph in Times 10.5pt."""
        return self.create_paragraph(
            runs=[self.create_run(text, bold=bold)],
            indent=indent
        )

    def code_paragraph(self, text, indent="420"):
        """A code block line in Courier New 9pt."""
        return self.create_paragraph(
            runs=[self.create_run(text, font=FONT_CODE,
                  size=SIZE_CODE, color=COLOR_CODE)],
            indent=indent
        )

    def section_label(self, text, indent="420"):
        """A bold section label."""
        return self.body_paragraph(text, indent=indent, bold=True)

    def answer_header(self):
        """The 'A：' marker, bold, indented."""
        return self.body_paragraph("A：", indent="210", bold=True)

    def blank_line(self):
        """An empty paragraph as spacer."""
        return self.create_paragraph()


def build_answer_block(builder, code_lines, output_lines, note_text,
                       intro_text=None, code_first=True):
    """Build a natural-looking answer block.

    Produces output that reads like a student wrote it, not a template:

        A：
        首先编写脚本，内容如下：

        [code in monospace]

        在终端中执行并验证：

        [terminal output in monospace]

        可以看到结果正确。xxx

    Args:
        builder: XmlBuilder instance
        code_lines: list of script source lines (can be empty)
        output_lines: list of terminal output lines from script recording
        note_text: natural concluding explanation
        intro_text: optional custom intro. If None, auto-generates one.
        code_first: if True, show code block before terminal output

    Returns:
        list of <w:p> elements ready for insertion
    """
    paras = []
    paras.append(builder.answer_header())

    # Intro text — natural transition
    if intro_text:
        paras.append(builder.body_paragraph(intro_text, indent="420"))
    elif code_lines:
        paras.append(builder.body_paragraph(
            "首先编写脚本，内容如下：", indent="420"))

    # Code block
    for line in code_lines:
        paras.append(builder.code_paragraph(line))

    if code_lines and output_lines:
        paras.append(builder.body_paragraph(
            "在终端中执行并验证：", indent="420"))

    # Terminal output
    for line in output_lines:
        if line.strip():
            paras.append(builder.code_paragraph(line))
        else:
            paras.append(builder.code_paragraph(""))

    # Concluding note — natural language
    if note_text:
        for para_text in note_text.split('\n'):
            para_text = para_text.strip()
            if para_text:
                paras.append(builder.body_paragraph(para_text, indent="420"))

    return paras
