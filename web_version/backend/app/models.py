from typing import Optional
from sqlmodel import SQLModel, Field, create_engine
from datetime import datetime

# -------- Database Models -------- #
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    hashed_password: str

class Screenshot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    filename: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# -------- DB Initialization -------- #
def init_db(sqlite_path: str = "sqlite:///./db.sqlite3"):
    """
    Creates the database tables if they don't exist and 
    returns the engine for further use.
    """
    engine = create_engine(sqlite_path, echo=False)
    SQLModel.metadata.create_all(engine)
    return engine