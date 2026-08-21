from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from app.models.user import User, LearnerProfile
from app.models.practice import PracticeAttempt, PracticeSession
from app.models.assessment import AssessmentHistory, AssessmentStatus
from app.models.progress import Progress, ProgressStatus, SkillProgress
from app.models.course import Lesson
from app.schemas.schemas import LearningPerformanceScore

class ScoringEngine:
    """
    Weighted Scoring Model:
    Learning Performance Score =
    - Gesture Accuracy (40%)
    - Assessment Performance (25%)
    - Lesson Completion (15%)
    - Practice Consistency (10%)
    - Skill Improvement Rate (10%)
    """
    @classmethod
    def calculate_score(cls, db: Session, user_id: int) -> LearningPerformanceScore:
        # 1. Gesture Accuracy (40%)
        avg_gesture = db.query(func.avg(PracticeAttempt.overall_score)).filter(
            PracticeAttempt.user_id == user_id
        ).scalar() or 75.0
        gesture_score = min(100.0, max(0.0, float(avg_gesture)))

        # 2. Assessment Performance (25%)
        avg_assessment = db.query(func.avg(AssessmentHistory.overall_score)).filter(
            AssessmentHistory.user_id == user_id,
            AssessmentHistory.status == AssessmentStatus.PASSED
        ).scalar() or 80.0
        assessment_score = min(100.0, max(0.0, float(avg_assessment)))

        # 3. Lesson Completion (15%)
        total_lessons = db.query(func.count(Lesson.id)).scalar() or 1
        completed_lessons = db.query(func.count(Progress.id)).filter(
            Progress.user_id == user_id,
            Progress.status == ProgressStatus.COMPLETED
        ).scalar() or 0
        completion_rate = min(100.0, (completed_lessons / total_lessons) * 100.0) if total_lessons > 0 else 50.0

        # 4. Practice Consistency (10%)
        # Sessions in the last 14 days
        two_weeks_ago = datetime.utcnow() - timedelta(days=14)
        active_days = db.query(func.count(func.distinct(func.date(PracticeSession.started_at)))).filter(
            PracticeSession.user_id == user_id,
            PracticeSession.started_at >= two_weeks_ago
        ).scalar() or 0
        consistency_score = min(100.0, (active_days / 10.0) * 100.0)

        # 5. Skill Improvement Rate (10%)
        avg_mastery = db.query(func.avg(SkillProgress.mastery_level)).filter(
            SkillProgress.user_id == user_id
        ).scalar() or 70.0
        improvement_score = min(100.0, max(0.0, float(avg_mastery)))

        # Final Weighted Score
        final_score = (
            (gesture_score * 0.40) +
            (assessment_score * 0.25) +
            (completion_rate * 0.15) +
            (consistency_score * 0.10) +
            (improvement_score * 0.10)
        )
        final_score = round(final_score, 1)

        # Grade Assignment
        if final_score >= 90:
            grade = "A+"
        elif final_score >= 80:
            grade = "A"
        elif final_score >= 70:
            grade = "B"
        elif final_score >= 60:
            grade = "C"
        else:
            grade = "D"

        # Update profile cached overall score
        profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user_id).first()
        if profile:
            profile.overall_performance_score = final_score
            db.commit()

        return LearningPerformanceScore(
            gesture_accuracy_score=round(gesture_score, 1),
            assessment_performance_score=round(assessment_score, 1),
            lesson_completion_score=round(completion_rate, 1),
            practice_consistency_score=round(consistency_score, 1),
            skill_improvement_rate_score=round(improvement_score, 1),
            final_learning_performance_score=final_score,
            grade=grade
        )
