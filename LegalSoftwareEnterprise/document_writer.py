"""
Writes legal document TEMPLATES to .docx / .pdf (STUB).
"""
from models import DocumentTemplate


def write_template(title: str, text: str, kind: str = "", file_format: str = "docx") -> DocumentTemplate:
    """TODO: render `text` to a .docx (python-docx) or .pdf with standard legal formatting:
    standard margins, numbered lines for pleadings, formal captions.
    TODO: always include a visible "template, not legal advice; review by a licensed attorney"
          notice (the plan's unauthorized-practice-of-law warning).
    TODO: store the file somewhere durable. Azure Functions' local disk is temporary, so upload to
          Azure Blob Storage (an earlier plan overview mentions Blob Storage) and return its
          location in DocumentTemplate.file_path.
    """
    raise NotImplementedError
