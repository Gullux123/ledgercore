from app.routers import auth
from fastapi import FastAPI

app = FastAPI(
    title="LedgerCore API",
    description="A simulated double-entry payment ledger",
    version="0.1.0",
)

app.include_router(auth.router)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "LedgerCore API"
    }
