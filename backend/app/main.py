import uuid
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum

from app.config import get_settings
from app.core.logging import get_logger, log_event
from app.routers import (
    analysis,
    assessments,
    auth,
    aws_proof,
    credential,
    dashboard,
    github,
    jobs,
    matcher,
    profile,
    projects,
    resume,
    roadmap,
    skillgraph,
)

settings = get_settings()
logger = get_logger("skillgraph.api")

app = FastAPI(
    title="SkillGraph API",
    version="1.0.0",
    description="Know what you need. Learn what matters. Build what proves it.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    log_event(
        logger,
        "http_request",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        request_id=request_id,
    )
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": f"HTTP_{exc.status_code}",
            "detail": str(exc.detail),
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "skillgraph-api", "modes": settings.mode_badges()}


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(resume.router)
app.include_router(jobs.router)
app.include_router(analysis.router)
app.include_router(skillgraph.router)
app.include_router(roadmap.router)
app.include_router(projects.router)
app.include_router(github.router)
app.include_router(assessments.router)
app.include_router(dashboard.router)
app.include_router(matcher.router)
app.include_router(credential.router)
app.include_router(aws_proof.router)

# AWS Lambda handler via Mangum
handler = Mangum(app)
