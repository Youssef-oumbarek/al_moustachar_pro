"""Document upload and legal analysis endpoints (Document Agent & Vision OCR)."""

import io
import uuid
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from orchestration.nodes.document import execute_live_document_analysis
from orchestration.adapters.openrouter_client import OpenRouterAdapter

router = APIRouter(prefix="/documents", tags=["Analyse Documentaire & OCR"])


def extract_pdf_text(raw_bytes: bytes) -> str:
    """Extract text from PDF byte stream using pypdf."""
    pdf_start = raw_bytes.find(b"%PDF-")
    if pdf_start == -1:
        return ""
    pdf_end = raw_bytes.rfind(b"%%EOF")
    pdf_bytes = raw_bytes[pdf_start : pdf_end + 5] if pdf_end != -1 else raw_bytes[pdf_start:]
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = [page.extract_text() for page in reader.pages if page.extract_text()]
        return "\n\n".join(pages_text).strip()
    except Exception:
        return ""


class DocumentAnalysisResponse(BaseModel):
    document_id: str
    filename: str
    document_type: str
    analysis: str
    confidence: float
    sources: list[str]
    status: str = "completed"
    requires_human_review: bool = False
    error: Optional[str] = None


class TextAnalysisRequest(BaseModel):
    text: str
    language: str = "fr"
    title: Optional[str] = "Document Juridique"


@router.post("/analyze-text", response_model=DocumentAnalysisResponse)
def analyze_document_text(req: TextAnalysisRequest):
    """Analyze raw legal contract or judicial act text."""
    if len(req.text.strip()) < 10:
        raise HTTPException(status_code=400, detail="Texte de document trop court pour analyse.")

    try:
        res = execute_live_document_analysis(doc_text=req.text, language=req.language)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Échec de l'audit documentaire. Veuillez réessayer plus tard.")

    doc_id = str(uuid.uuid4())

    return DocumentAnalysisResponse(
        document_id=doc_id,
        filename=req.title or "document.txt",
        document_type=res.get("agent", "document_agent"),
        analysis=res.get("answer", ""),
        confidence=res.get("confidence", 0.0),
        sources=res.get("sources", []),
        status=res.get("status", "completed"),
        requires_human_review=res.get("requires_human_review", False),
        error=res.get("error"),
    )


@router.post("/upload", response_model=DocumentAnalysisResponse)
async def upload_document(
    file: UploadFile = File(...),
    language: str = Form("fr"),
):
    """Upload PDF, image (scanned act), or text document and produce structured legal audit."""
    filename = file.filename or "document_televerse"
    contents = await file.read()

    if not contents or len(contents) == 0:
        raise HTTPException(status_code=400, detail="Le fichier téléversé est vide.")

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Le fichier dépasse la taille maximale autorisée (10 Mo).")

    doc_text = ""
    is_pdf = filename.lower().endswith(".pdf") or contents.startswith(b"%PDF-")
    is_image = (
        (file.content_type and file.content_type.startswith("image/"))
        or filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        or contents.startswith(b"\x89PNG")
        or contents.startswith(b"\xff\xd8")
    )

    # 1. Traitement des fichiers PDF
    if is_pdf:
        pdf_text = extract_pdf_text(contents)
        if pdf_text and len(pdf_text.strip()) > 20:
            doc_text = pdf_text
        else:
            raise HTTPException(
                status_code=422,
                detail="Aucun texte exploitable n'a été extrait du PDF. Lancez un OCR avant l'audit.",
            )

    # 2. Traitement des images scannées via Vision OCR
    elif is_image:
        mime = file.content_type or ("image/png" if filename.lower().endswith(".png") else "image/jpeg")
        try:
            openrouter = OpenRouterAdapter()
            ocr_text = openrouter.extract_text_from_image(contents, mime_type=mime, language=language)
            if ocr_text and len(ocr_text.strip()) > 10:
                doc_text = ocr_text
        except Exception:
            pass

        if not doc_text:
            raise HTTPException(
                status_code=422,
                detail="L'OCR n'a pas extrait de texte lisible de l'image. Réessayez avec une image plus nette.",
            )

    # 3. Traitement texte standard
    else:
        try:
            doc_text = contents.decode("utf-8").strip()
        except UnicodeDecodeError:
            doc_text = contents.decode("latin-1", errors="ignore").strip()

    if not doc_text or len(doc_text.strip()) < 10:
        raise HTTPException(status_code=422, detail="Aucun texte exploitable n'a été extrait du document.")

    try:
        res = execute_live_document_analysis(doc_text=doc_text, language=language)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Erreur lors de l'analyse du document. Veuillez réessayer plus tard.")

    doc_id = str(uuid.uuid4())

    return DocumentAnalysisResponse(
        document_id=doc_id,
        filename=filename,
        document_type="Document Juridique Analysé",
        analysis=res.get("answer", ""),
        confidence=res.get("confidence", 0.0),
        sources=res.get("sources", []),
        status=res.get("status", "completed"),
        requires_human_review=res.get("requires_human_review", False),
        error=res.get("error"),
    )
