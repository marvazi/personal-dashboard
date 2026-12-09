import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.repositories.health import check_database

logger = logging.getLogger(__name__)


def database_is_available(session: Session) -> bool:
    try:
        check_database(session)
    except SQLAlchemyError:
        # Do not expose connection details or credentials in logs or responses.
        logger.warning("Database health check failed")
        return False
    return True
