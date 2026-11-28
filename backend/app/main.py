from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.database.connection import engine, Base
from backend.app.routers import (
    auth_router, farms_router, livestock_router, health_records_router,
    feeding_records_router, diseases_router, vaccines_router, treatments_router,
    ai_predictions_router, health_alerts_router, dashboard_router,
    reports_router, users_router, sync_router
)
from backend.setup_db import init_db

app = FastAPI(
    title="SmartLivestock API",
    description="AI-Powered Livestock Health Monitoring and Disease Risk Management System REST API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware Setup
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(farms_router)
app.include_router(livestock_router)
app.include_router(health_records_router)
app.include_router(feeding_records_router)
app.include_router(diseases_router)
app.include_router(vaccines_router)
app.include_router(treatments_router)
app.include_router(ai_predictions_router)
app.include_router(health_alerts_router)
app.include_router(dashboard_router)
app.include_router(reports_router)
app.include_router(sync_router)


@app.on_event("startup")
def startup_event():
    print("[Startup] Initializing SmartLivestock API & Database...")
    try:
        init_db(run_migrations=False)
    except Exception as e:
        print(f"[Startup Warning] Database setup encountered issue: {e}")

@app.get("/")
def root():
    return {
        "system": "SmartLivestock API",
        "status": "Online",
        "version": "1.0.0",
        "docs": "/docs",
        "disclaimer": "AI output is a risk estimate for monitoring purposes and is not a veterinary diagnosis."
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
