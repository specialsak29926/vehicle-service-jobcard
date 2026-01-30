from pydantic import BaseModel
from uuid import UUID
from typing import Optional, List


class StandardIssueResponse(BaseModel):
    id: UUID
    code: str
    name: str
    description: Optional[str]
    keywords: Optional[List[str]]
    is_active: bool

    class Config:
        from_attributes = True


class IssueCategoryResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    display_order: int
    is_active: bool
    issues: List[StandardIssueResponse] = []

    class Config:
        from_attributes = True


class IssueCategoryListResponse(BaseModel):
    items: List[IssueCategoryResponse]
    total: int
