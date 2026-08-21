from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.models.practice import PracticeAttempt
from app.models.course import Sign, Lesson
from app.models.progress import Progress, ProgressStatus, SkillProgress
from app.models.certification import Recommendation
from app.schemas.schemas import RecommendationOut

class RecommendationEngine:
    @classmethod
    def generate_recommendations(cls, db: Session, user_id: int) -> List[Recommendation]:
        recommendations = []
        
        # 1. Identify low-accuracy signs (< 70% in recent attempts)
        weak_signs = db.query(
            PracticeAttempt.sign_id, 
            func.avg(PracticeAttempt.overall_score).label("avg_score")
        ).filter(
            PracticeAttempt.user_id == user_id
        ).group_by(PracticeAttempt.sign_id).having(func.avg(PracticeAttempt.overall_score) < 70.0).limit(3).all()

        for ws in weak_signs:
            sign = db.query(Sign).filter(Sign.id == ws.sign_id).first()
            if sign:
                recommendations.append(Recommendation(
                    user_id=user_id,
                    title=f"Reinforce Sign: '{sign.name}'",
                    reason=f"Average accuracy on '{sign.name}' is {round(ws.avg_score, 1)}%. A targeted 3-minute practice will solidify finger positioning.",
                    target_type="SIGN",
                    target_id=sign.id,
                    priority=1
                ))

        # 2. Next uncompleted lesson
        next_lesson = db.query(Lesson).outerjoin(
            Progress, (Progress.lesson_id == Lesson.id) & (Progress.user_id == user_id)
        ).filter(
            (Progress.id == None) | (Progress.status != ProgressStatus.COMPLETED)
        ).order_by(Lesson.order_index).first()

        if next_lesson:
            recommendations.append(Recommendation(
                user_id=user_id,
                title=f"Continue Course Pathway: '{next_lesson.title}'",
                reason="Next step in your personalized curriculum to unlock intermediate signing badges.",
                target_type="LESSON",
                target_id=next_lesson.id,
                priority=2
            ))

        # 3. Default foundational recommendation if empty
        if not recommendations:
            first_sign = db.query(Sign).first()
            recommendations.append(Recommendation(
                user_id=user_id,
                title="Daily Fluency Practice: ASL Basics",
                reason="Regular daily drills build muscle memory for natural, spontaneous signing.",
                target_type="SIGN",
                target_id=first_sign.id if first_sign else 1,
                priority=3
            ))

        return recommendations
