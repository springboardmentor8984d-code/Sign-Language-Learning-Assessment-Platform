"""
Seed default data:
1. Admin user if none exists (admin@signlearn.ai / Admin123!)
2. Instructor user if none exists (instructor@signlearn.ai / Instructor123!)
3. Accessibility Trainer user if none exists (trainer@signlearn.ai / Trainer123!)
4. ASL Beginner Course with 4 modules, lessons, and a final assessment with 5 questions.
"""

from backend.app.database.connection import SessionLocal
from backend.app.models.user import User
from backend.app.models.course import Course
from backend.app.models.course_module import CourseModule
from backend.app.models.course_lesson import CourseLesson
from backend.app.models.course_assessment import CourseAssessment
from backend.app.models.assessment_question import AssessmentQuestion
from backend.app.core.security import hash_password


def seed():
    db = SessionLocal()
    try:
        # Seed Admin
        admin = db.query(User).filter(User.email == "admin@signlearn.ai").first()
        if not admin:
            admin = User(
                full_name="Platform Admin",
                email="admin@signlearn.ai",
                password_hash=hash_password("Admin123!"),
                role="ADMIN"
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            print("Seeded Admin: admin@signlearn.ai / Admin123!")

        # Seed Instructor
        instructor = db.query(User).filter(User.email == "instructor@signlearn.ai").first()
        if not instructor:
            instructor = User(
                full_name="Sarah Jenkins (ASL Master)",
                email="instructor@signlearn.ai",
                password_hash=hash_password("Instructor123!"),
                role="INSTRUCTOR"
            )
            db.add(instructor)
            db.commit()
            db.refresh(instructor)
            print("Seeded Instructor: instructor@signlearn.ai / Instructor123!")

        # Seed Accessibility Trainer
        trainer = db.query(User).filter(User.email == "trainer@signlearn.ai").first()
        if not trainer:
            trainer = User(
                full_name="David Miller (Accessibility Specialist)",
                email="trainer@signlearn.ai",
                password_hash=hash_password("Trainer123!"),
                role="ACCESSIBILITY_TRAINER"
            )
            db.add(trainer)
            db.commit()
            db.refresh(trainer)
            print("Seeded Trainer: trainer@signlearn.ai / Trainer123!")

        # Seed ASL Beginner Course
        existing_course = db.query(Course).filter(Course.title == "ASL Beginner Course").first()
        if not existing_course:
            course = Course(
                title="ASL Beginner Course",
                description="Master the fundamentals of American Sign Language (ASL) alphabet, fingerspelling techniques, and foundational hand posture. Includes real-time AI recognition practice and formal certification assessment.",
                instructor_id=instructor.user_id,
                difficulty="BEGINNER",
                duration_hours=4.5,
                is_published=True,
                passing_score=70.0,
                cert_level_thresholds={
                    "BEGINNER": 70,
                    "INTERMEDIATE": 80,
                    "ADVANCED": 90,
                    "PROFESSIONAL": 95
                },
                thumbnail_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=800&q=80"
            )
            db.add(course)
            db.commit()
            db.refresh(course)
            print(f"Seeded Course: {course.title} (ID: {course.course_id})")

            # Module 1: Alphabets A-F
            m1 = CourseModule(
                course_id=course.course_id,
                title="Module 1: Alphabets A to F",
                description="Learn the first six letters of the ASL alphabet with detailed finger positioning guidance.",
                order_index=1
            )
            db.add(m1)
            db.commit()
            db.refresh(m1)

            lessons_m1 = [
                ("Letter A", "Make a tight fist with your thumb resting against the side of your index finger.", "A"),
                ("Letter B", "Open your palm with fingers pointing upright and thumb folded flat across the palm.", "B"),
                ("Letter C", "Curved fingers forming a visible 'C' shape with thumb and fingers.", "C"),
                ("Letter D", "Index finger pointing up, remaining fingers touching thumb tip to form a loop.", "D"),
                ("Letter E", "Curl all fingers tightly into palm with thumb pressed against fingertips.", "E"),
                ("Letter F", "Touch index finger tip to thumb tip to form a circle, other 3 fingers fan upright.", "F"),
            ]
            for idx, (title, content, letter) in enumerate(lessons_m1, start=1):
                db.add(CourseLesson(
                    module_id=m1.module_id,
                    title=title,
                    content=content,
                    sign_letter=letter,
                    order_index=idx
                ))

            # Module 2: Alphabets G-L
            m2 = CourseModule(
                course_id=course.course_id,
                title="Module 2: Alphabets G to L",
                description="Progress to G-L signs, building fluidity in fingerspelling.",
                order_index=2
            )
            db.add(m2)
            db.commit()
            db.refresh(m2)

            lessons_m2 = [
                ("Letter G", "Extend index finger and thumb horizontally, parallel like small calipers.", "G"),
                ("Letter H", "Extend index and middle fingers together horizontally sideways.", "H"),
                ("Letter I", "Raise pinky finger straight up while curling all other fingers into a fist.", "I"),
                ("Letter J", "Raise pinky finger and trace a curve downward in the air like the letter J.", "J"),
                ("Letter K", "Raise index and middle finger with thumb tip touching middle finger joint.", "K"),
                ("Letter L", "Extend thumb and index finger at right angles forming an 'L' shape.", "L"),
            ]
            for idx, (title, content, letter) in enumerate(lessons_m2, start=1):
                db.add(CourseLesson(
                    module_id=m2.module_id,
                    title=title,
                    content=content,
                    sign_letter=letter,
                    order_index=idx
                ))

            # Module 3: Alphabets M-R
            m3 = CourseModule(
                course_id=course.course_id,
                title="Module 3: Alphabets M to R",
                description="Master middle-tier ASL alphabets M through R.",
                order_index=3
            )
            db.add(m3)
            db.commit()
            db.refresh(m3)

            lessons_m3 = [
                ("Letter M", "Tuck thumb under first three fingers (index, middle, ring).", "M"),
                ("Letter N", "Tuck thumb under first two fingers (index, middle).", "N"),
                ("Letter O", "Form a complete circle with all fingertips touching the thumb tip.", "O"),
                ("Letter P", "Form letter K pointing downward towards the floor.", "P"),
                ("Letter Q", "Form letter G pointing downward towards the floor.", "Q"),
                ("Letter R", "Cross index finger over middle finger.", "R"),
            ]
            for idx, (title, content, letter) in enumerate(lessons_m3, start=1):
                db.add(CourseLesson(
                    module_id=m3.module_id,
                    title=title,
                    content=content,
                    sign_letter=letter,
                    order_index=idx
                ))

            # Module 4: Alphabets S-Z
            m4 = CourseModule(
                course_id=course.course_id,
                title="Module 4: Alphabets S to Z",
                description="Complete the alphabet series from S through Z.",
                order_index=4
            )
            db.add(m4)
            db.commit()
            db.refresh(m4)

            lessons_m4 = [
                ("Letter S", "Make a solid fist with thumb folded across all four fingers.", "S"),
                ("Letter T", "Tuck thumb between index and middle finger.", "T"),
                ("Letter U", "Extend index and middle finger straight up together.", "U"),
                ("Letter V", "Extend index and middle finger forming a V peace sign.", "V"),
                ("Letter W", "Extend index, middle, and ring fingers upright.", "W"),
                ("Letter X", "Hook index finger like a small trigger.", "X"),
                ("Letter Y", "Extend thumb and pinky outwards (hang loose sign).", "Y"),
                ("Letter Z", "Trace a Z in the air with index finger.", "Z"),
            ]
            for idx, (title, content, letter) in enumerate(lessons_m4, start=1):
                db.add(CourseLesson(
                    module_id=m4.module_id,
                    title=title,
                    content=content,
                    sign_letter=letter,
                    order_index=idx
                ))

            db.commit()

            # Create Final Assessment
            assessment = CourseAssessment(
                course_id=course.course_id,
                title="ASL Beginner Final Certification Assessment",
                total_questions=5,
                passing_score=70.0,
                max_attempts=5,
                time_limit_minutes=10
            )
            db.add(assessment)
            db.commit()
            db.refresh(assessment)

            test_signs = ["A", "B", "C", "L", "V"]
            for idx, sign in enumerate(test_signs, start=1):
                db.add(AssessmentQuestion(
                    assessment_id=assessment.assessment_id,
                    sign_letter=sign,
                    order_index=idx
                ))
            db.commit()
            print("Seeded Final Assessment with 5 test questions (A, B, C, L, V).")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
