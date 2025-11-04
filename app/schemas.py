from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from datetime import date
from app.models import ExpenseCategory


class UserCreate(BaseModel):
    username: str
    salary: float = 0.0

    @validator("salary")
    def salary_non_negative(cls, v):
        if v < 0:
            raise ValueError("Salary cannot be negative")
        return v


class UserOut(BaseModel):
    user_id: int
    username: str
    salary: float

    class Config:
        from_attributes = True


class ExpenseCreate(BaseModel):
    user_id: int
    name: str
    amount: float
    category: ExpenseCategory

    @validator("amount")
    def amount_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be greater than 0")
        return v


class ExpenseOut(BaseModel):
    expense_id: int
    user_id: int
    name: str
    amount: float
    category: ExpenseCategory
    created_at: date

    class Config:
        from_attributes = True


class BudgetSummary(BaseModel):
    total_expense: float
    total_salary: float
    remaining_amount: float
    category_breakdown: Dict[str, float]