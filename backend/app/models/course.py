import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum, Float, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class CourseCategoryEnum(str, enum.Enum):
    BEGINNER_SIGN_LANGUAGE = "Beginner Sign Language"
    INTERMEDIATE_SIGN_LANGUAGE = "Intermediate Sign Language"
    ADVANCED_SIGN_LANGUAGE = "Advanced Sign Language"
    EVERYDAY_COMMUNICATION = "Everyday Communication"
    EDUCATIONAL_VOCABULARY = "Educational Vocabulary"
    PROFESSIONAL_COMMUNICATION = "Professional Communication"

class DifficultyLevel(str, enum.Enum):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"
    EXPERT = "Expert"

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    slug = Column(String(255), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(Enum(CourseCategoryEnum), nullable=False, index=True)
    level = Column(Enum(DifficultyLevel), default=DifficultyLevel.BEGINNER)
    estimated_hours = Column(Float, default=5.0)
    icon = Column(String(100), default="BookOpen")
    thumbnail_url = Column(String(500), nullable=True)
    is_published = Column(Boolean, default=True)
    order_index = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    modules = relationship("Module", back_populates="course", cascade="all, delete-orphan", order_by="Module.order_index")

class Module(Base):
    __tablename__ = "modules"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    order_index = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    course = relationship("Course", back_populates="modules")
    lessons = relationship("Lesson", back_populates="module", cascade="all, delete-orphan", order_by="Lesson.order_index")

class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    duration_minutes = Column(Integer, default=15)
    order_index = Column(Integer, default=0)
    is_published = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    module = relationship("Module", back_populates="lessons")
    signs = relationship("Sign", back_populates="lesson", cascade="all, delete-orphan", order_by="Sign.order_index")
    progress = relationship("Progress", back_populates="lesson", cascade="all, delete-orphan")

class Sign(Base):
    __tablename__ = "signs"

    id = Column(Integer, primary_key=True, index=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False, index=True)
    category = Column(String(100), default="Alphabet")
    description = Column(Text, nullable=False)
    hand_shape_guide = Column(Text, nullable=False)
    motion_guide = Column(Text, nullable=False)
    position_guide = Column(Text, nullable=False)
    timing_guide = Column(Text, default="Hold position steadily for 1.5 - 2.0 seconds")
    difficulty = Column(Enum(DifficultyLevel), default=DifficultyLevel.BEGINNER)
    video_url = Column(String(500), nullable=True)
    image_url = Column(String(500), nullable=True)
    order_index = Column(Integer, default=0)
    reference_landmarks = Column(JSON, nullable=True)  # Reference 21 hand landmarks + angles
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    lesson = relationship("Lesson", back_populates="signs")
    practice_attempts = relationship("PracticeAttempt", back_populates="sign")
