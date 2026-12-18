from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from urllib.parse import urlparse
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.schemas import JobCreateRequest, JobFromUrlRequest, JobUpdateRequest
from app.services.ai import get_ai
from app.services.db import get_db

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


class _ReadableHTMLParser(HTMLParser):
    """Lightweight stdlib HTML-to-text extractor that skips scripts/styles."""

    def __init__(self):
        super().__init__()
        self._skip = False
        self._in_title = False
        self.title = ""
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            self._skip = True
        elif t == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            self._skip = False
        elif t == "title":
            self._in_title = False
        elif t in ("p", "div", "li", "br", "h1", "h2", "h3", "tr"):
            self.parts.append("\n")

    def handle_data(self, data):
        if self._skip:
            return
        text = data.strip()
        if not text:
            return
        if self._in_title and not self.title:
            self.title = text
        self.parts.append(text + " ")


def extract_job_text_from_html(html: str) -> tuple[str, str]:
    parser = _ReadableHTMLParser()
    parser.feed(html)
    raw = "".join(parser.parts)
    cleaned = re.sub(r"[ \t]+", " ", raw)
    cleaned = re.sub(r"\n\s*\n+", "\n\n", cleaned).strip()
    return parser.title.strip(), cleaned[:20000]


async def fetch_job_page(url: str) -> tuple[str, str]:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Please enter a valid http:// or https:// job URL.")

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; SkillGraphBot/1.0; +https://github.com/Rishi-nitw/skillgraph)",
        "Accept": "text/html,application/xhtml+xml",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url.strip())
            if resp.status_code in (401, 403):
                raise HTTPException(
                    status_code=422,
                    detail="This job site blocked automated fetching (403/401). Please copy and paste the job description text instead.",
                )
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="Job link not found (404). Please check the URL.")
            resp.raise_for_status()
            html = resp.text
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not fetch job link automatically ({exc}). Please paste the job description text instead.",
        )

    title, text = extract_job_text_from_html(html)
    if len(text) < 40:
        raise HTTPException(
            status_code=422,
            detail="Could not extract enough job text from this link (it may require JavaScript). Please copy and paste the job description.",
        )
    return title, text


@router.post("/from-url", status_code=status.HTTP_201_CREATED)
async def create_job_from_url(payload: JobFromUrlRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    fetched_title, description = await fetch_job_page(payload.url)
    title = (payload.title or fetched_title or "Target Role").strip()[:200]
    company = (payload.company or urlparse(payload.url).netloc.replace("www.", "")).strip()[:200]

    extracted = get_ai().extract_job(title, company, description, user_id=uid)
    job_id = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "PK": f"USER#{uid}",
        "SK": f"JOB#{job_id}",
        "id": job_id,
        "title": title,
        "company": company,
        "description": description,
        "source_url": payload.url.strip(),
        "summary": extracted.summary,
        "requirements": [r.model_dump() for r in extracted.requirements],
        "is_sample": False,
        "created_at": now,
    }
    get_db().put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_job(payload: JobCreateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    description = payload.description.strip()
    title = payload.title.strip()
    company = payload.company.strip()

    if payload.source_url and len(description) < 20:
        fetched_title, fetched_text = await fetch_job_page(payload.source_url)
        description = fetched_text
        if not title or title == "Target Role":
            title = fetched_title[:200] or "Target Role"
        if not company:
            company = urlparse(payload.source_url).netloc.replace("www.", "")[:200]

    if len(description) < 20:
        raise HTTPException(
            status_code=400,
            detail="Please provide a job description (at least 20 characters) or a valid job link.",
        )

    extracted = get_ai().extract_job(title, company, description, user_id=uid)
    job_id = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "PK": f"USER#{uid}",
        "SK": f"JOB#{job_id}",
        "id": job_id,
        "title": title,
        "company": company,
        "description": description,
        "source_url": payload.source_url or "",
        "summary": extracted.summary,
        "requirements": [r.model_dump() for r in extracted.requirements],
        "is_sample": payload.is_sample,
        "created_at": now,
    }
    get_db().put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.get("")
def list_jobs(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "JOB#", user_id=uid)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items]


@router.get("/{job_id}")
def get_job(job_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.put("/{job_id}")
def update_job(job_id: str, payload: JobUpdateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    item = db.get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Job not found.")
    if payload.title is not None:
        item["title"] = payload.title
    if payload.company is not None:
        item["company"] = payload.company
    if payload.description is not None:
        item["description"] = payload.description
    if payload.requirements is not None:
        item["requirements"] = [r.model_dump() for r in payload.requirements]
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.delete("/{job_id}")
def delete_job(job_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    if not db.get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid):
        raise HTTPException(status_code=404, detail="Job not found.")
    db.delete_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    return {"deleted": True, "id": job_id}
