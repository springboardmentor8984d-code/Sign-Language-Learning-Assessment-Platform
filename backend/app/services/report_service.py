import os
import io
import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.practice import PracticeAttempt
from app.models.assessment import AssessmentHistory
from app.models.certification import Certification

class ReportService:
    @staticmethod
    def generate_excel_report(db: Session, user_id: int) -> bytes:
        user = db.query(User).filter(User.id == user_id).first()
        attempts = db.query(PracticeAttempt).filter(PracticeAttempt.user_id == user_id).all()
        assessments = db.query(AssessmentHistory).filter(AssessmentHistory.user_id == user_id).all()
        certs = db.query(Certification).filter(Certification.user_id == user_id).all()

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            # Summary sheet
            summary_df = pd.DataFrame([{
                "Learner Name": user.full_name if user else "N/A",
                "Email": user.email if user else "N/A",
                "Total Practice Attempts": len(attempts),
                "Assessments Taken": len(assessments),
                "Certificates Earned": len(certs),
                "Generated Date": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            }])
            summary_df.to_excel(writer, sheet_name="Learner Summary", index=False)

            # Attempts sheet
            if attempts:
                attempts_data = [{
                    "Attempt ID": a.id,
                    "Sign ID": a.sign_id,
                    "Hand Shape Score": a.hand_shape_score,
                    "Motion Score": a.motion_score,
                    "Timing Score": a.timing_score,
                    "Position Score": a.position_score,
                    "Overall Score": a.overall_score,
                    "Date": a.created_at.strftime("%Y-%m-%d %H:%M")
                } for a in attempts]
                pd.DataFrame(attempts_data).to_excel(writer, sheet_name="Practice Log", index=False)

            # Assessments sheet
            if assessments:
                assessments_data = [{
                    "Assessment ID": asmt.id,
                    "Overall Score": asmt.overall_score,
                    "Hand Shape Acc": asmt.hand_shape_acc,
                    "Motion Acc": asmt.motion_acc,
                    "Status": asmt.status,
                    "Date": asmt.completed_at.strftime("%Y-%m-%d %H:%M")
                } for asmt in assessments]
                pd.DataFrame(assessments_data).to_excel(writer, sheet_name="Assessments", index=False)

        return output.getvalue()
