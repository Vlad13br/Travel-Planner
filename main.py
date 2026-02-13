from fastapi import FastAPI, HTTPException, Depends,Security
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import secrets
from typing import Optional, List
from datetime import date
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from database import Base, ProjectDB, PlaceDB
from helpers import get_project, get_place,validate_external_place
from utils import apply_pagination, apply_sort

DATABASE_URL = "sqlite+aiosqlite:///./travel.db"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    start_date: Optional[date] = None

class ProjectCreate(ProjectBase):
    pass

class Project(ProjectBase):
    id: int
    completed: bool
    model_config = {"from_attributes": True}

class PlaceBase(BaseModel):
    notes: Optional[str] = None
    visited: Optional[bool] = False

class PlaceCreate(BaseModel):
    external_id: int
    name: str
    notes: Optional[str] = None

class Place(PlaceBase):
    id: int
    external_id: int
    name: str
    project_id: int
    model_config = {"from_attributes": True}

security = HTTPBasic()

def basic_auth(credentials: HTTPBasicCredentials = Security(security)):
    correct_username = secrets.compare_digest(credentials.username, "admin")
    correct_password = secrets.compare_digest(credentials.password, "1234")

    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )

app = FastAPI(
    title="Travel Planner",
    dependencies=[Depends(basic_auth)]
)

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session

@app.post("/projects/", response_model=Project)
async def create_project_route(project: ProjectCreate, db: AsyncSession = Depends(get_db)):
    db_project = ProjectDB(**project.dict())
    db.add(db_project)
    await db.commit()
    await db.refresh(db_project)
    return db_project

@app.get("/projects/", response_model=List[Project])
async def list_projects(
    completed: Optional[bool] = None,
    limit: int = 10,
    offset: int = 0,
    sort: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(ProjectDB)

    if completed is not None:
        stmt = stmt.where(ProjectDB.completed == completed)

    stmt = apply_sort(stmt, ProjectDB, sort)

    stmt = apply_pagination(stmt, limit, offset)

    result = await db.execute(stmt)
    return result.scalars().all()

@app.get("/projects/{project_id}", response_model=Project)
async def get_project_route(project_id: int, db: AsyncSession = Depends(get_db)):
    return await get_project(db, project_id)

@app.put("/projects/{project_id}", response_model=Project)
async def update_project_route(project_id: int, project: ProjectBase, db: AsyncSession = Depends(get_db)):
    db_project = await get_project(db, project_id, load_places=False)
    for key, value in project.dict().items():
        setattr(db_project, key, value)
    await db.commit()
    await db.refresh(db_project)
    return db_project

@app.delete("/projects/{project_id}")
async def delete_project_route(project_id: int, db: AsyncSession = Depends(get_db)):
    db_project = await get_project(db, project_id)
    if any(p.visited for p in db_project.places):
        raise HTTPException(status_code=400, detail="Cannot delete project with visited places")
    await db.delete(db_project)
    await db.commit()
    return {"detail": "Project deleted"}

@app.post("/projects/{project_id}/places/", response_model=Place)
async def add_place(project_id: int, place: PlaceCreate, db: AsyncSession = Depends(get_db)):
    db_project = await get_project(db, project_id)
    if len(db_project.places) >= 10:
        raise HTTPException(status_code=400, detail="Maximum 10 places per project")
    if any(p.external_id == place.external_id for p in db_project.places):
        raise HTTPException(status_code=400, detail="Place already added to project")
    if not await validate_external_place(place.name):
        raise HTTPException(status_code=400, detail="External place not found in Art Institute API")

    db_place = PlaceDB(**place.dict(), project_id=project_id)
    db.add(db_place)
    await db.commit()
    await db.refresh(db_place)
    return db_place

@app.get("/projects/{project_id}/places/", response_model=List[Place])
async def list_places(
    project_id: int,
    visited: Optional[bool] = None,
    limit: int = 10,
    offset: int = 0,
    sort: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(PlaceDB).where(PlaceDB.project_id == project_id)

    if visited is not None:
        stmt = stmt.where(PlaceDB.visited == visited)

    stmt = apply_sort(stmt, PlaceDB, sort)

    stmt = apply_pagination(stmt, limit, offset)

    result = await db.execute(stmt)
    return result.scalars().all()

@app.get("/projects/{project_id}/places/{place_id}", response_model=Place)
async def get_place_route(project_id: int, place_id: int, db: AsyncSession = Depends(get_db)):
    return await get_place(db, project_id, place_id)

@app.put("/projects/{project_id}/places/{place_id}", response_model=Place)
async def update_place(project_id: int, place_id: int, place: PlaceBase, db: AsyncSession = Depends(get_db)):
    db_place = await get_place(db, project_id, place_id)
    for key, value in place.dict().items():
        setattr(db_place, key, value)

    db_project = await get_project(db, project_id)
    if all(p.visited or (p.id == db_place.id and place.visited) for p in db_project.places):
        db_project.completed = True

    await db.commit()
    await db.refresh(db_place)
    return db_place

@app.delete("/projects/{project_id}/places/{place_id}")
async def delete_place_route(project_id: int, place_id: int, db: AsyncSession = Depends(get_db)):
    db_place = await get_place(db, project_id, place_id)
    await db.delete(db_place)
    await db.commit()
    return {"detail": "Place deleted"}
