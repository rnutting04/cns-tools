# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.routers import (
    accounting,
    association,
    audit,
    auth,
    budget,
    excel,
    financials,
    jobs,
    mail_out,
    managers,
    reminders,
    request_forms,
    templates,
    user,
)

app = FastAPI(title="C&S Tool Hub")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:4173",
        settings.FRONTEND_URL,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(user.router, prefix="/api")
app.include_router(association.router, prefix="/api")
app.include_router(templates.router, prefix="/api")
app.include_router(managers.router, prefix="/api")
app.include_router(audit.router, prefix="/api")
app.include_router(budget.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(financials.router, prefix="/api")
app.include_router(excel.router, prefix="/api")
app.include_router(accounting.router, prefix="/api")
app.include_router(reminders.router, prefix="/api")
app.include_router(request_forms.router, prefix="/api")
app.include_router(mail_out.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
