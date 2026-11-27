from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import engine, Base
from app.api.auth         import router as auth_router
from app.api.groups       import router as groups_router
from app.api.members      import router as members_router
from app.api.loan_schemes import schemes_router, applications_router
from app.api.routes       import (deposits_router, loans_router,
                                   meetings_router, users_router)
from app.api.penalties    import penalties_router, schedule_router
from app.services.scheduler import create_scheduler

import app.models.models  # noqa — register all models
Base.metadata.create_all(bind=engine)

# ── Lifespan: start/stop the background scheduler ─────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = create_scheduler()
    scheduler.start()
    import logging
    logging.getLogger(__name__).info(
        "✅ Deposit reminder scheduler started — runs daily at 9:00 AM"
    )
    yield
    scheduler.shutdown()

# ── App ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Smart BachatGat API",
    description="Backend API for Smart BachatGat — Self Help Group Management System",
    version="2.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(groups_router)
app.include_router(members_router)
app.include_router(deposits_router)
app.include_router(loans_router)
app.include_router(meetings_router)
app.include_router(users_router)
app.include_router(schemes_router)
app.include_router(applications_router)
app.include_router(penalties_router)
app.include_router(schedule_router)

@app.get("/")
def root():
    return {
        "message": "Smart BachatGat API is running!",
        "docs": "/docs",
        "version": "2.1.0",
        "auto_scheduler": "Deposit reminders run automatically every day at 9:00 AM",
    }

@app.get("/health")
def health():
    return {"status": "healthy"}
