from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.api.v1.inventory import router as inventory_router
from app.api.v1.purchase import router as purchase_router   
from app.core.config import settings
from app.db.session import engine
from app.api.v1.auth import router as auth_router  
from app.api.v1.customer import router as customer_router
from app.api.v1.sale import router as sale_router


app = FastAPI(
    title=settings.APP_NAME,
    description="Inventory Management System API",
    version="0.1.0"
)


@app.get("/")
def root():
    return {
        "message": "IMS Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )
 
app.include_router(
    auth_router,
    prefix="/api/v1"
)   


app.include_router(
    inventory_router,
    prefix="/api/v1",
)

app.include_router(
    purchase_router,
    prefix="/api/v1",
)
app.include_router(
    customer_router,
    prefix="/api/v1",
)

app.include_router(
    sale_router,
    prefix="/api/v1",
)

from app.api.v1.transaction import router as transaction_router
app.include_router(
    transaction_router,
    prefix="/api/v1",
)

from app.api.v1.reports import router as reports_router
app.include_router(
    reports_router,
    prefix="/api/v1",
)

from app.api.v1.user import router as user_router
app.include_router(
    user_router,
    prefix="/api/v1",
)
from app.api.v1.dashboard import router as dashboard_router
app.include_router(
    dashboard_router,
    prefix="/api/v1",
)