
from fastapi import FastAPI

from app.routers import auth, accounts, transfers, deposits, statements

app = FastAPI(
    title="LedgerCore API",
    description="A simulated double-entry payment ledger",
    version="0.1.0",
)

app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(transfers.router)
app.include_router(deposits.router)
app.include_router(statements.router)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "LedgerCore API",
    }
