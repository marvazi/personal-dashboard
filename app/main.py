from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import SQLAlchemyError

from app.api.routers.health import router as health_router
from app.core.config import get_settings, PROJECT_ROOT
from app.db.session import engine
from app.api.routers.dashboard import router as dashboard_router
from app.services.profile import DomainError


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    engine.dispose()


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(health_router)
app.include_router(dashboard_router)
app.mount("/static", StaticFiles(directory=PROJECT_ROOT / "app/static"), name="static")
templates = Jinja2Templates(directory=PROJECT_ROOT / "app/templates")


@app.exception_handler(DomainError)
async def domain_error(request: Request, exc: DomainError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message})


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse(
        status_code=503,
        content={"detail": "База данных недоступна. Проверьте PostgreSQL и миграции."},
    )


@app.get("/", include_in_schema=False)
def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")
