from backend.app.routers.auth import router as auth_router
from backend.app.routers.farms import router as farms_router
from backend.app.routers.livestock import router as livestock_router
from backend.app.routers.health_records import router as health_records_router
from backend.app.routers.feeding_records import router as feeding_records_router
from backend.app.routers.diseases import router as diseases_router
from backend.app.routers.vaccines import router as vaccines_router
from backend.app.routers.treatments import router as treatments_router
from backend.app.routers.ai_predictions import router as ai_predictions_router
from backend.app.routers.health_alerts import router as health_alerts_router
from backend.app.routers.dashboard import router as dashboard_router
from backend.app.routers.reports import router as reports_router
from backend.app.routers.users import router as users_router
from backend.app.routers.sync import router as sync_router

__all__ = [
    "auth_router", "farms_router", "livestock_router", "health_records_router",
    "feeding_records_router", "diseases_router", "vaccines_router", "treatments_router",
    "ai_predictions_router", "health_alerts_router", "dashboard_router",
    "reports_router", "users_router", "sync_router"
]

