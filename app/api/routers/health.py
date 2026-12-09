from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.services.health import database_is_available

router = APIRouter(tags=["Health"])


@router.get("/health")
def health(response: Response, session: Annotated[Session, Depends(get_session)]):
    if not database_is_available(session):
        response.status_code = 503
        return {"status": "unavailable", "database": "unavailable"}
    return {"status": "ok", "database": "ok"}
