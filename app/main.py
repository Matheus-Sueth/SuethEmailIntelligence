from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.core.health import check_dependencies

app = FastAPI(title="Sueth Email Intelligence", version="0.6.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

TRANSLATIONS = {
    "pt-BR": {
        "heading": "Sueth Email Intelligence",
        "intro": "Fundação técnica V0.6.0. Importação de e-mails e IA ainda não disponíveis.",
        "health": "Status dos serviços",
        "language": "English",
    },
    "en-US": {
        "heading": "Sueth Email Intelligence",
        "intro": "Technical foundation V0.6.0. Email imports and AI are not available yet.",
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
