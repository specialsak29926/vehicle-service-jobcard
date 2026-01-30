"""
Database seeder for Vehicle Service Job Card System.

Run with: python -m app.db.seeder
"""

import asyncio
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models.category import IssueCategory, StandardIssue
from app.models.parts import PartsCatalog
from app.db.seed_data import (
    ISSUE_CATEGORIES,
    STANDARD_ISSUES,
    COMMON_PARTS_CATALOG,
    INSPECTION_CHECKLIST,
)


async def seed_categories(db: AsyncSession) -> dict:
    """Seed issue categories and return mapping of code to id."""
    category_map = {}

    for cat_data in ISSUE_CATEGORIES:
        # Check if category exists
        result = await db.execute(
            select(IssueCategory).where(IssueCategory.name == cat_data["name"])
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"  Category '{cat_data['name']}' already exists, skipping...")
            category_map[cat_data["code"]] = existing.id
        else:
            category = IssueCategory(
                id=uuid.uuid4(),
                name=cat_data["name"],
                description=cat_data["description"],
                display_order=cat_data["display_order"],
                is_active=True,
            )
            db.add(category)
            category_map[cat_data["code"]] = category.id
            print(f"  Created category: {cat_data['name']}")

    await db.commit()
    return category_map


async def seed_standard_issues(db: AsyncSession, category_map: dict):
    """Seed standard issues."""
    for issue_data in STANDARD_ISSUES:
        # Check if issue exists
        result = await db.execute(
            select(StandardIssue).where(StandardIssue.code == issue_data["code"])
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"  Issue '{issue_data['code']}' already exists, skipping...")
            continue

        category_id = category_map.get(issue_data["category_code"])
        if not category_id:
            print(f"  Warning: Category '{issue_data['category_code']}' not found for issue '{issue_data['code']}'")
            continue

        issue = StandardIssue(
            id=uuid.uuid4(),
            category_id=category_id,
            code=issue_data["code"],
            name=issue_data["name"],
            description=issue_data.get("description"),
            keywords=issue_data.get("keywords", []),
            is_active=True,
        )
        db.add(issue)
        print(f"  Created issue: {issue_data['code']} - {issue_data['name']}")

    await db.commit()


async def seed_parts_catalog(db: AsyncSession, tenant_id: uuid.UUID = None):
    """Seed common parts catalog."""
    for part_data in COMMON_PARTS_CATALOG:
        # Check if part exists (by code)
        result = await db.execute(
            select(PartsCatalog).where(PartsCatalog.part_number == part_data["code"])
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"  Part '{part_data['code']}' already exists, skipping...")
            continue

        part = PartsCatalog(
            id=uuid.uuid4(),
            tenant_id=tenant_id,  # Can be None for global catalog
            part_number=part_data["code"],
            name=part_data["name"],
            category=part_data["category"],
            unit_price=part_data["unit_price"],
            is_active=True,
        )
        db.add(part)
        print(f"  Created part: {part_data['code']} - {part_data['name']}")

    await db.commit()


async def run_seeder():
    """Run all seeders."""
    print("\n" + "=" * 50)
    print("Vehicle Service Job Card - Database Seeder")
    print("=" * 50 + "\n")

    async with async_session_maker() as db:
        try:
            # Seed categories
            print("Seeding Issue Categories...")
            category_map = await seed_categories(db)
            print(f"  Total categories: {len(category_map)}\n")

            # Seed standard issues
            print("Seeding Standard Issues...")
            await seed_standard_issues(db, category_map)
            print(f"  Total issues: {len(STANDARD_ISSUES)}\n")

            # Seed parts catalog (global - no tenant_id)
            print("Seeding Parts Catalog...")
            await seed_parts_catalog(db)
            print(f"  Total parts: {len(COMMON_PARTS_CATALOG)}\n")

            print("=" * 50)
            print("Seeding completed successfully!")
            print("=" * 50 + "\n")

        except Exception as e:
            print(f"\nError during seeding: {e}")
            await db.rollback()
            raise


def main():
    """Entry point for seeder."""
    asyncio.run(run_seeder())


if __name__ == "__main__":
    main()
