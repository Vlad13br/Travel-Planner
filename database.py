# database.py
from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy import create_engine

DATABASE_URL = "sqlite:///./travel.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)

Base = declarative_base()

class ProjectDB(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    start_date = Column(Date, nullable=True)
    completed = Column(Boolean, default=False)
    places = relationship("PlaceDB", back_populates="project", cascade="all, delete-orphan")

class PlaceDB(Base):
    __tablename__ = "places"
    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    notes = Column(String, nullable=True)
    visited = Column(Boolean, default=False)
    project_id = Column(Integer, ForeignKey("projects.id"))
    project = relationship("ProjectDB", back_populates="places")

Base.metadata.create_all(bind=engine)
