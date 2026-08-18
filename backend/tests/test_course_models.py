import pytest
from app.db.session import SessionLocal, engine
from app.db.models import Base, User
from app.models.course import Course, Module, Lesson, Enrollment, DifficultyLevel, SignType

@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_course_hierarchy_creation(db_session):
    # 1. Create course
    course = Course(
        title="ASL Beginner Course",
        description="Foundational fingerspelling",
        level=DifficultyLevel.BEGINNER
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    # 2. Create module
    mod = Module(
        course_id=course.id,
        title="Module 1: Letters A-E",
        order_index=1
    )
    db_session.add(mod)
    db_session.commit()
    db_session.refresh(mod)

    # 3. Create lesson
    lesson = Lesson(
        module_id=mod.id,
        title="Letter A",
        content="Hold fist with thumb resting against index finger.",
        sign_type=SignType.LETTER,
        target_sign="A",
        order_index=1
    )
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)

    # Verify relationships
    assert len(course.modules) == 1
    assert course.modules[0].title == "Module 1: Letters A-E"
    assert len(mod.lessons) == 1
    assert mod.lessons[0].target_sign == "A"

def test_enrollment_relationship(db_session):
    import uuid
    email = f"enroll_{uuid.uuid4().hex[:8]}@example.com"
    user = User(email=email, hashed_password="pw")
    course = Course(title="ASL Conversational", level=DifficultyLevel.INTERMEDIATE)
    db_session.add_all([user, course])
    db_session.commit()

    enrollment = Enrollment(user_id=user.id, course_id=course.id, progress_percent=25.0)
    db_session.add(enrollment)
    db_session.commit()
    db_session.refresh(enrollment)

    assert enrollment.course.title == "ASL Conversational"
    assert enrollment.progress_percent == 25.0
