from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import text

from app.api import annotation, auth, data_management, download, enhancer, gene, genome, network, profile, users
from app.core.config import settings
from app.core.frontend import SinglePageApp
from app.db.database import engine


docs_url = "/docs" if settings.docs_enabled else None
openapi_url = "/openapi.json" if settings.docs_enabled else None
app = FastAPI(
    title="Pig Enhancer Regulatory Database API",
    description="Pig Enhancer Regulatory Database API for live MySQL queries, access control, and transactional research data stewardship.",
    version="1.0.0",
    docs_url=docs_url,
    redoc_url=None,
    openapi_url=openapi_url,
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.trusted_host_list or ["*"],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if settings.serve_frontend:
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob: https:; font-src 'self' data:; "
            "connect-src 'self' https:; worker-src 'self' blob:; object-src 'none'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
    if request.url.path.startswith(("/api/auth", "/api/profile", "/api/users", "/api/admin")):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(enhancer.router, prefix="/api")
app.include_router(gene.router, prefix="/api")
app.include_router(annotation.router, prefix="/api")
app.include_router(network.router, prefix="/api")
app.include_router(genome.router, prefix="/api")
app.include_router(download.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(data_management.router, prefix="/api")


if not settings.serve_frontend:
    @app.get("/")
    def root():
        return {"name": "Pig Enhancer Regulatory Database API", "version": "1.0.0", "docs": docs_url}


@app.get("/health/live", include_in_schema=False)
def health_live():
    return {"status": "ok"}


def database_health() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ok", "database": "mysql-live", "data_import": "transactional"}


@app.get("/health", include_in_schema=False)
def health():
    return database_health()


@app.get("/health/ready", include_in_schema=False)
def health_ready():
    return database_health()


if settings.serve_frontend:
    app.mount(
        "/",
        SinglePageApp(settings.frontend_dist_dir, settings.public_site_url),
        name="frontend",
    )
