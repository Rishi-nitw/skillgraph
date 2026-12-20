import io
from pathlib import Path
from fastapi import HTTPException, status

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_upload(filename: str, content_bytes: bytes, max_mb: int = 5) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, DOCX, TXT.",
        )
    max_bytes = max_mb * 1024 * 1024
    if len(content_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {max_mb}MB.",
        )
    return ext


def extract_text_from_file(filename: str, content_bytes: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".txt":
        return content_bytes.decode("utf-8", errors="ignore").strip()

    if ext == ".pdf":
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise HTTPException(
                status_code=400,
                detail="PDF parsing is unavailable in this deployment runtime. Please upload a DOCX or TXT resume instead.",
            )

        doc = fitz.open(stream=content_bytes, filetype="pdf")
        try:
            pages = [page.get_text("text") for page in doc]
            return "\n".join(pages).strip()
        finally:
            doc.close()

    if ext == ".docx":
        from docx import Document

        document = Document(io.BytesIO(content_bytes))
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        return "\n".join(paragraphs).strip()

    raise HTTPException(status_code=400, detail=f"Unsupported extension: {ext}")
