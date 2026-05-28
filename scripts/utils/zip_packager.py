"""Stdlib-only .docx unpack and repack using zipfile.

No defusedxml dependency. Uses the built-in xml.dom.minidom.
"""

import os
import shutil
import zipfile


def unpack_docx(docx_path: str, work_dir: str) -> str:
    """Extract a .docx (ZIP archive) to work_dir.

    Returns the path to word/document.xml.
    """
    if os.path.exists(work_dir):
        shutil.rmtree(work_dir)
    os.makedirs(work_dir)

    with zipfile.ZipFile(docx_path, 'r') as z:
        z.extractall(work_dir)

    doc_xml = os.path.join(work_dir, "word", "document.xml")
    if not os.path.exists(doc_xml):
        raise FileNotFoundError(f"document.xml not found in {docx_path}")
    return doc_xml


def repack_docx(work_dir: str, output_path: str):
    """Repack a work directory back into a .docx file."""
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zout:
        for root, dirs, files in os.walk(work_dir):
            for fname in files:
                full = os.path.join(root, fname)
                arcname = os.path.relpath(full, work_dir)
                zout.write(full, arcname)


def verify_docx(path: str) -> bool:
    """Check if a file is a valid .docx (ZIP with document.xml)."""
    try:
        with zipfile.ZipFile(path, 'r') as z:
            names = z.namelist()
            return "word/document.xml" in names
    except Exception:
        return False
