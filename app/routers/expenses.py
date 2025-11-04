from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.future import select
from sqlalchemy import func, and_
from datetime import datetime, date
from typing import Optional, List
from app.models import Expense, User, ExpenseCategory
from app.schemas import ExpenseCreate, ExpenseOut, BudgetSummary
from app.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession


router = APIRouter()


@router.post("/", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
async def create_expense(expense: ExpenseCreate, db: AsyncSession = Depends(get_db)):
    # Check user exists
    result = await db.execute(select(User).where(User.user_id == expense.user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db_expense = Expense(
        user_id=expense.user_id,
        name=expense.name,
        amount=expense.amount,
        category=expense.category,
    )
    db.add(db_expense)
    await db.commit()
    await db.refresh(db_expense)
    return db_expense


@router.get("/{user_id}", response_model=List[ExpenseOut])
async def get_user_expenses(
    user_id: int,
    day: Optional[str] = Query(None, regex=r"^\d{4}-\d{2}-\d{2}$"),
    week: Optional[int] = Query(None, ge=1, le=53),
    year: Optional[int] = Query(None, ge=2000),
    month: Optional[int] = Query(None, ge=1, le=12),
    category: Optional[ExpenseCategory] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    # Validate user
    user_result = await db.execute(select(User).where(User.user_id == user_id))
    if not user_result.scalars().first():
        raise HTTPException(status_code=404, detail="User not found")

    query = select(Expense).where(Expense.user_id == user_id)

    # Apply filters
    if day:
        target_date = datetime.strptime(day, "%Y-%m-%d").date()
        query = query.where(func.date(Expense.created_at) == target_date)

    if week is not None and year is not None:
        # SQLite doesn't support strftime('%W'), so we do it in Python (or use raw SQL)
        # For simplicity, we'll filter in memory if needed, or use raw SQL.
        # Better: use raw SQL for ISO week.
        from sqlalchemy import text
        query = query.where(text(f"strftime('%Y', created_at) = '{year}' AND strftime('%W', created_at) = '{week:02d}'"))

    if month is not None and year is not None:
        query = query.where(
            and_(
                func.strftime("%Y", Expense.created_at) == str(year),
                func.strftime("%m", Expense.created_at) == f"{month:02d}",
            )
        )

    if category:
        query = query.where(Expense.category == category)

    result = await db.execute(query.order_by(Expense.created_at.desc()))
    expenses = result.scalars().all()
    return expenses


@router.get("/totals/{user_id}", response_model=BudgetSummary)
async def get_budget_summary(user_id: int, db: AsyncSession = Depends(get_db)):
    user_result = await db.execute(select(User).where(User.user_id == user_id))
    user = user_result.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Total expenses
    total_expense_result = await db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0.0)).where(Expense.user_id == user_id)
    )
    total_expense = total_expense_result.scalar()

    # Category breakdown
    category_breakdown = {}
    category_result = await db.execute(
        select(Expense.category, func.sum(Expense.amount))
        .where(Expense.user_id == user_id)
        .group_by(Expense.category)
    )
    for cat, amt in category_result:
        category_breakdown[cat.value] = float(amt)

    remaining = user.salary - total_expense

    return BudgetSummary(
        total_expense=float(total_expense),
        total_salary=user.salary,
        remaining_amount=remaining,
        category_breakdown=category_breakdown,
    )