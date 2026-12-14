
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from database import check_db_connection, engine

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_ok, error = check_db_connection()
    if db_ok:
        logger.info("Database connected successfully.")
    else:
        logger.error("Database connection failed: %s", error)
    yield
    engine.dispose()


app = FastAPI(
    title="Rita Tutor API",
    description="Backend API for Rita Tutor App",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
def home():
    return {
        "message": "Rita Tutor Backend is running!",
        "status": "success",
    }


@app.get("/health")
def health():
    db_ok, error = check_db_connection()
    if not db_ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "database": "disconnected",
                "detail": error,
            },
        )
    return {"status": "healthy", "database": "connected"}
