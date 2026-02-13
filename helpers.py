from fastapi import  HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select
import httpx
from database import ProjectDB, PlaceDB

async def get_project(db: AsyncSession, project_id: int, load_places: bool = True) -> ProjectDB:
    stmt = select(ProjectDB)
    if load_places:
        stmt = stmt.options(selectinload(ProjectDB.places))
    stmt = stmt.where(ProjectDB.id == project_id)
    result = await db.execute(stmt)
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

async def get_place(db: AsyncSession, project_id: int, place_id: int) -> PlaceDB:
    result = await db.execute(
        select(PlaceDB).where(PlaceDB.id == place_id, PlaceDB.project_id == project_id)
    )
    place = result.scalar_one_or_none()
    if not place:
        raise HTTPException(status_code=404, detail="Place not found")
    return place

async def validate_external_place(name: str) -> bool:
    url = "https://api.artic.edu/api/v1/artworks/search"
    params = {"q": name, "size": 1}
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(url, params=params, timeout=10)
            r.raise_for_status()
            data = r.json()
            return bool(data.get("data"))
    except (httpx.HTTPError, ValueError):
        return False
