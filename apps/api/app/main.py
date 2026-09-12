"""HTTP API for transaction monitoring and fraud detection."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.alerts import router as alerts
from app.audit import router as audit
from app.cases import evidence_router, router as cases
from app.core import log_filters
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.dashboard import router as dashboard
from app.db.session import SessionLocal
from app.identity import auth_router, users_router
from app.monitoring import config_router, queue_router
from app.monitoring.queue import client
from app.realtime import router as realtime
from app.reports import router as reports
from app.rules import router as rules
from app.transactions import auth_events_router, router as transactions
from app.watchlist import router as watchlist

# Keep query-string credentials (WebSocket token) out of uvicorn's logs.
log_filters.install()

app = FastAPI(
    title="Transaction Monitoring and Fraud Detection API",
    description="Hệ thống giám sát giao dịch tài chính trực tuyến và cảnh báo giao dịch bất thường",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)

for module in (auth_router, users_router, transactions, auth_events_router, alerts, cases, evidence_router,
               reports, dashboard, rules, config_router, queue_router, watchlist, audit, realtime):
    app.include_router(module.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get('/health/ready')
def readiness():
    checks = {}
    try:
        with SessionLocal() as db:
            db.execute(text('SELECT 1 FROM transaction_jobs LIMIT 1'))
        checks['postgresql'] = True
    except Exception:
        checks['postgresql'] = False
    try:
        with client() as r:
            checks['redis'] = bool(r.ping())
    except Exception:
        checks['redis'] = False
    return JSONResponse(status_code=200 if all(checks.values()) else 503, content=checks)
