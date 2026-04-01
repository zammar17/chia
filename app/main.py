from fastapi import FastAPI
from app.api.v1.endpoints import users, articles, auth
from app.core.config import settings

app = FastAPI(
    title="Articles API",
    version="1.0.0",
    description="REST API for managing users and articles",
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(articles.router, prefix="/api/v1/articles", tags=["articles"])

@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}