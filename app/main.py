from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from app.config import get_settings
from app.core.database import engine
from app.core.health import check_dependencies
from app.modules.imports.service import MAX_IMPORT_BYTES, import_content

app = FastAPI(title="Sueth Email Intelligence", version="0.6.1")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

TRANSLATIONS = {
    "pt-BR": {
        "heading": "Sueth Email Intelligence",
        "intro": "Importação inicial de arquivos EML e JSON disponível.",
        "health": "Status dos serviços",
        "language": "English",
    },
    "en-US": {
        "heading": "Sueth Email Intelligence",
        "intro": "Initial EML and JSON file import is available.",
        "health": "Service status",
        "language": "Português",
    },
}


@app.get("/", response_class=HTMLResponse)
def home(request: Request, lang: str | None = None) -> HTMLResponse:
    selected = lang if lang in TRANSLATIONS else get_settings().app_language
    if selected not in TRANSLATIONS:
        selected = "pt-BR"
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"strings": TRANSLATIONS[selected], "switch_lang": "en-US" if selected == "pt-BR" else "pt-BR"},
    )


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready")
def ready() -> dict[str, object]:
    statuses = check_dependencies()
    required = ("mysql", "redis")
    if any(statuses[name] != "ok" for name in required):
        raise HTTPException(status_code=503, detail={"status": "not_ready", "dependencies": statuses})
    return {"status": "ready", "dependencies": statuses}


@app.get("/health/dependencies")
def dependencies() -> dict[str, object]:
    return {"dependencies": check_dependencies()}


@app.post("/api/v1/imports")
async def import_emails(
    request: Request,
    filename: str = Query(min_length=1, max_length=255),
) -> dict[str, int]:
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > MAX_IMPORT_BYTES:
            raise HTTPException(status_code=413, detail="File exceeds the 10 MiB import limit")
        content.extend(chunk)
    try:
        with Session(engine) as session:
            return import_content(session, filename, bytes(content))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
