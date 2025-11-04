from fastapi import FastAPI
from app.routers import users, expenses
from app.models import Base
from app.database import engine
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title="Expense & Budget Management API", version="1.0")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev only! Restrict in prod.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(expenses.router, prefix="/expenses", tags=["Expenses"])

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)