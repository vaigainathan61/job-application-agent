from sqlalchemy import JSON, Column, ForeignKey, Integer, String, Text

from backend.models.base import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    phone = Column(String)
    education = Column(Text)
    experience = Column(Text)
    skills = Column(JSON)
    links = Column(JSON)
