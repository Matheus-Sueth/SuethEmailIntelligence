from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from redis.exceptions import RedisError
from rq.exceptions import DuplicateJobError
from sqlalchemy import func
from sqlmodel import Session, select

from app.config import get_settings
from app.core.database import engine
from app.core.health import check_dependencies
from app.modules.analysis.conversation_router import router as conversation_router
from app.modules.analysis.queue import enqueue_email_analysis
from app.modules.imports.service import MAX_IMPORT_BYTES, import_content
from app.modules.processing.models import EmailAnalysis, EmailRecord

app = FastAPI(title="Sueth Email Intelligence", version="0.8.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
app.include_router(conversation_router)

TRANSLATIONS = {
    "pt-BR": {
        "heading": "Sueth Email Intelligence",
        "intro": "Inteligência local para organizar e compreender seus e-mails.",
        "health": "Status dos serviços",
        "language": "English",
        "analysis_heading": "Análises de e-mail",
        "conversation_heading": "Conversas",
        "messages": "Mensagens",
        "dimensions_heading": "Dimensões de classificação",
        "dimension_help": "Selecione quais informações a IA deve identificar nas conversas.",
        "conversations_empty": "Nenhuma conversa identificada ainda.",
        "save_category": "Salvar",
        "saved": "Salvo.",
        "save_error": "Não foi possível salvar.",
        "refresh": "Atualizar",
        "subject": "Assunto",
        "sender": "Remetente",
        "date": "Data",
        "analysis_status": "Status da análise",
        "category": "Categoria",
        "client": "Cliente",
        "response": "Precisa responder",
        "summary": "Resumo",
        "actions": "Ações",
        "retry": "Reprocessar",
        "loading": "Carregando mensagens...",
        "empty": "Nenhum e-mail importado ainda.",
        "yes": "Sim",
        "no": "Não",
        "error": "Não foi possível carregar os e-mails.",
        "retry_error": "Não foi possível solicitar o reprocessamento.",
        "retry_success": "Reprocessamento solicitado.",
        "previous": "Anterior",
        "next": "Próxima",
    },
    "en-US": {
        "heading": "Sueth Email Intelligence",
        "intro": "Local intelligence to organize and understand your emails.",
        "health": "Service status",
        "language": "Português",
        "analysis_heading": "Email analyses",
        "conversation_heading": "Conversations",
        "messages": "Messages",
        "dimensions_heading": "Classification dimensions",
        "dimension_help": "Choose which information the AI should identify in conversations.",
        "conversations_empty": "No conversations identified yet.",
        "save_category": "Save",
        "saved": "Saved.",
        "save_error": "Unable to save.",
        "refresh": "Refresh",
        "subject": "Subject",
        "sender": "Sender",
        "date": "Date",
        "analysis_status": "Analysis status",
        "category": "Category",
        "client": "Client",
        "response": "Needs response",
        "summary": "Summary",
        "actions": "Actions",
        "retry": "Retry",
        "loading": "Loading emails...",
        "empty": "No emails imported yet.",
        "yes": "Yes",
        "no": "No",
        "error": "Unable to load emails.",
        "retry_error": "Unable to request analysis retry.",
        "retry_success": "Retry requested.",
        "previous": "Previous",
        "next": "Next",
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
        context={
            "strings": TRANSLATIONS[selected],
            "switch_lang": "en-US" if selected == "pt-BR" else "pt-BR",
            "language_code": selected,
        },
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


@app.get("/api/v1/emails")
def list_emails(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    analysis_status: str | None = Query(default=None, pattern="^(PENDING|PROCESSING|COMPLETED|FAILED)$"),
) -> dict[str, object]:
    with Session(engine) as session:
        statement = select(EmailRecord)
        count_statement = select(func.count()).select_from(EmailRecord)
        if analysis_status:
            statement = statement.where(EmailRecord.analysis_status == analysis_status)
            count_statement = count_statement.where(EmailRecord.analysis_status == analysis_status)
        total = session.exec(count_statement).one()
        records = session.exec(
            statement.order_by(EmailRecord.imported_at.desc()).offset(offset).limit(limit)
        ).all()
        record_ids = [record.id for record in records]
        analyses = session.exec(
            select(EmailAnalysis)
            .where(EmailAnalysis.email_id.in_(record_ids))
            .order_by(EmailAnalysis.created_at.desc())
        ).all() if record_ids else []
        latest_analysis: dict[str, EmailAnalysis] = {}
        for analysis in analyses:
            latest_analysis.setdefault(analysis.email_id, analysis)

        items = []
        for record in records:
            analysis = latest_analysis.get(record.id)
            items.append({
                "id": record.id,
                "subject": record.subject,
                "sender": record.sender,
                "sent_at": record.sent_at.isoformat() if record.sent_at else None,
                "imported_at": record.imported_at.isoformat(),
                "analysis_status": record.analysis_status,
                "category": analysis.category if analysis else None,
                "client_name": analysis.client_name if analysis else None,
                "needs_response": analysis.needs_response if analysis else None,
                "summary": analysis.summary if analysis else None,
            })
    return {"items": items, "total": total, "offset": offset, "limit": limit}


@app.post("/api/v1/emails/{email_id}/analysis/retry", status_code=status.HTTP_202_ACCEPTED)
def retry_email_analysis(email_id: str) -> dict[str, str]:
    with Session(engine) as session:
        email = session.get(EmailRecord, email_id)
        if email is None:
            raise HTTPException(status_code=404, detail="Email not found")
        if email.analysis_status != "FAILED":
            raise HTTPException(
                status_code=409,
                detail=f"Only failed analyses can be retried; current status: {email.analysis_status}",
            )
        email.analysis_status = "PENDING"
        session.add(email)
        session.commit()

    try:
        enqueue_email_analysis(email_id, retry_failed=True)
    except (RedisError, DuplicateJobError) as exc:
        with Session(engine) as session:
            email = session.get(EmailRecord, email_id)
            if email is not None and email.analysis_status == "PENDING":
                email.analysis_status = "FAILED"
                session.add(email)
                session.commit()
        raise HTTPException(status_code=503, detail="Analysis queue is unavailable") from exc
    return {"email_id": email_id, "status": "PENDING"}
