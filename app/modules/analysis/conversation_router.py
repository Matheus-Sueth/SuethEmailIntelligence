from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlmodel import Session, select

from app.core.database import get_session
from app.modules.processing.models import utc_now
from app.modules.analysis.api_schemas import (
    CategoryDimensionInput,
    ManualCategoryInput,
    validate_dimension_key,
)
from app.modules.processing.models import (
    CategoryDimension,
    ConversationCategoryValue,
    EmailConversation,
    EmailRecord,
)

router = APIRouter(prefix="/api/v1", tags=["conversations"])


@router.get("/category-dimensions")
def list_category_dimensions(
    session: Session = Depends(get_session),
) -> dict[str, object]:
    dimensions = session.exec(
        select(CategoryDimension).order_by(CategoryDimension.position, CategoryDimension.key)
    ).all()
    return {
        "items": [
            {
                "key": item.key,
                "label": item.label,
                "enabled": item.enabled,
                "position": item.position,
            }
            for item in dimensions
        ]
    }


@router.put("/category-dimensions/{key}")
def upsert_category_dimension(
    key: str,
    payload: CategoryDimensionInput,
    session: Session = Depends(get_session),
) -> dict[str, object]:
    try:
        dimension_key = validate_dimension_key(key)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    dimension = session.exec(
        select(CategoryDimension).where(CategoryDimension.key == dimension_key)
    ).first()
    if dimension is None:
        dimension = CategoryDimension(key=dimension_key, label=payload.label)
    dimension.label = payload.label
    dimension.updated_at = utc_now()
    dimension.enabled = payload.enabled
    dimension.position = payload.position
    session.add(dimension)
    session.commit()
    session.refresh(dimension)
    return {
        "key": dimension.key,
        "label": dimension.label,
        "enabled": dimension.enabled,
        "position": dimension.position,
    }


@router.put("/conversations/{conversation_id}/categories/{dimension_key}")
def set_manual_category(
    conversation_id: str,
    dimension_key: str,
    payload: ManualCategoryInput,
    session: Session = Depends(get_session),
) -> dict[str, object]:
    conversation = session.get(EmailConversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    dimension = session.exec(
        select(CategoryDimension).where(CategoryDimension.key == dimension_key)
    ).first()
    if dimension is None:
        raise HTTPException(status_code=404, detail="Category dimension not found")

    value = session.exec(
        select(ConversationCategoryValue).where(
            ConversationCategoryValue.conversation_id == conversation_id,
            ConversationCategoryValue.dimension_key == dimension_key,
        )
    ).first()
    if value is None:
        value = ConversationCategoryValue(
            conversation_id=conversation_id,
            dimension_key=dimension_key,
        )
    value.manual_value = payload.value
    value.updated_at = utc_now()
    session.add(value)
    session.commit()
    return {
        "conversation_id": conversation_id,
        "dimension_key": dimension_key,
        "suggested_value": value.suggested_value,
        "manual_value": value.manual_value,
        "effective_value": value.manual_value if value.manual_value is not None else value.suggested_value,
    }


@router.get("/conversations")
def list_conversations(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    session: Session = Depends(get_session),
) -> dict[str, object]:
    total = session.exec(select(func.count()).select_from(EmailConversation)).one()
    conversations = session.exec(
        select(EmailConversation)
        .order_by(EmailConversation.updated_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    conversation_ids = [item.id for item in conversations]
    counts: dict[str, int] = {}
    values_by_conversation: dict[str, list[dict[str, str | None]]] = {}
    if conversation_ids:
        rows = session.exec(
            select(EmailRecord.conversation_id, func.count(EmailRecord.id))
            .where(EmailRecord.conversation_id.in_(conversation_ids))
            .group_by(EmailRecord.conversation_id)
        ).all()
        counts = {conversation_id: count for conversation_id, count in rows}
        values = session.exec(
            select(ConversationCategoryValue).where(
                ConversationCategoryValue.conversation_id.in_(conversation_ids)
            )
        ).all()
        for value in values:
            values_by_conversation.setdefault(value.conversation_id, []).append(
                {
                    "dimension_key": value.dimension_key,
                    "suggested_value": value.suggested_value,
                    "manual_value": value.manual_value,
                    "effective_value": value.manual_value or value.suggested_value,
                }
            )

    return {
        "items": [
            {
                "id": item.id,
                "source_conversation_id": item.source_conversation_id,
                "summary": item.summary,
                "message_count": counts.get(item.id, 0),
                "last_analyzed_at": (
                    item.last_analyzed_at.isoformat() if item.last_analyzed_at else None
                ),
                "categories": values_by_conversation.get(item.id, []),
            }
            for item in conversations
        ],
        "total": total,
        "offset": offset,
        "limit": limit,
    }
