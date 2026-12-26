
from sqlalchemy import Column, String, Integer, JSON, Boolean
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)

    city = Column(String, nullable=False)
    address = Column(String, nullable=True)

    diet = Column(String, nullable=False, default="veg")
    allergens = Column(JSON, default=list)

    budget = Column(Integer, default=500)
    is_active = Column(Boolean, default=True)
