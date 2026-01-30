from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import List, Optional
import uuid

from app.core.database import get_db
from app.models.category import IssueCategory, StandardIssue
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()


# ============== Schemas ==============

class StandardIssueResponse(BaseModel):
    id: str
    code: str
    name: str
    description: Optional[str]
    keywords: Optional[List[str]]

    class Config:
        from_attributes = True


class IssueCategoryResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    display_order: int
    issues: List[StandardIssueResponse]

    class Config:
        from_attributes = True


class CategoryListResponse(BaseModel):
    categories: List[IssueCategoryResponse]
    total: int


# ============== Endpoints ==============

@router.get("/", response_model=CategoryListResponse)
async def list_categories(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all issue categories with their standard issues.
    """
    result = await db.execute(
        select(IssueCategory)
        .where(IssueCategory.is_active == True)
        .options(selectinload(IssueCategory.issues))
        .order_by(IssueCategory.display_order)
    )
    categories = result.scalars().all()

    response_categories = []
    for cat in categories:
        active_issues = [
            StandardIssueResponse(
                id=str(issue.id),
                code=issue.code,
                name=issue.name,
                description=issue.description,
                keywords=issue.keywords,
            )
            for issue in cat.issues
            if issue.is_active
        ]
        response_categories.append(
            IssueCategoryResponse(
                id=str(cat.id),
                name=cat.name,
                description=cat.description,
                display_order=cat.display_order,
                issues=active_issues,
            )
        )

    return CategoryListResponse(
        categories=response_categories,
        total=len(response_categories),
    )


@router.get("/{category_id}", response_model=IssueCategoryResponse)
async def get_category(
    category_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get a specific category with its issues.
    """
    result = await db.execute(
        select(IssueCategory)
        .where(IssueCategory.id == category_id)
        .where(IssueCategory.is_active == True)
        .options(selectinload(IssueCategory.issues))
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    active_issues = [
        StandardIssueResponse(
            id=str(issue.id),
            code=issue.code,
            name=issue.name,
            description=issue.description,
            keywords=issue.keywords,
        )
        for issue in category.issues
        if issue.is_active
    ]

    return IssueCategoryResponse(
        id=str(category.id),
        name=category.name,
        description=category.description,
        display_order=category.display_order,
        issues=active_issues,
    )


@router.get("/{category_id}/issues", response_model=List[StandardIssueResponse])
async def list_category_issues(
    category_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all issues in a specific category.
    """
    result = await db.execute(
        select(StandardIssue)
        .where(StandardIssue.category_id == category_id)
        .where(StandardIssue.is_active == True)
        .order_by(StandardIssue.code)
    )
    issues = result.scalars().all()

    return [
        StandardIssueResponse(
            id=str(issue.id),
            code=issue.code,
            name=issue.name,
            description=issue.description,
            keywords=issue.keywords,
        )
        for issue in issues
    ]
