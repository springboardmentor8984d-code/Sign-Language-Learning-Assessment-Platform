from sqlalchemy import Column, Integer, String, ForeignKey
from backend.app.database.base import Base


class AssessmentQuestion(Base):

    __tablename__ = "assessment_questions"

    question_id = Column(Integer, primary_key=True, autoincrement=True)

    assessment_id = Column(Integer, ForeignKey("course_assessments.assessment_id"), nullable=False)

    # The sign letter to be tested (e.g. "A", "B", "C")
    sign_letter = Column(String(5), nullable=False)

    order_index = Column(Integer, default=0)
