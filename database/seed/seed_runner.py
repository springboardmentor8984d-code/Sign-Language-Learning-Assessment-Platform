import sys
import os
from datetime import datetime

# Add backend to sys path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../backend")))

from app.database import SessionLocal, engine, Base
from app.models.user import User, UserRole, LearnerProfile, LearningLevel
from app.models.course import Course, CourseCategoryEnum, DifficultyLevel, Module, Lesson, Sign
from app.models.progress import Skill, SkillProgress
from app.models.certification import Certification, CertificationLevel, CertificationStatus, Notification, NotificationType, Achievement
from app.utils.security import get_password_hash

def seed_database():
    print("🌱 Initializing Database Tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Users & Roles
        users_data = [
            {"email": "learner@sllap.edu", "full_name": "Maya Lin (Learner)", "role": UserRole.LEARNER},
            {"email": "instructor@sllap.edu", "full_name": "Prof. David Vance (Instructor)", "role": UserRole.INSTRUCTOR},
            {"email": "trainer@sllap.edu", "full_name": "Elena Rostova (Accessibility Trainer)", "role": UserRole.ACCESSIBILITY_TRAINER},
            {"email": "admin@sllap.edu", "full_name": "Sarah Connor (Administrator)", "role": UserRole.ADMINISTRATOR},
        ]
        
        created_users = {}
        for u in users_data:
            user = db.query(User).filter(User.email == u["email"]).first()
            if not user:
                user = User(
                    email=u["email"],
                    hashed_password=get_password_hash("Password123!"),
                    full_name=u["full_name"],
                    role=u["role"],
                    is_active=True
                )
                db.add(user)
                db.commit()
                db.refresh(user)
                
                # Profile for learner
                if u["role"] == UserRole.LEARNER:
                    prof = LearnerProfile(
                        user_id=user.id,
                        learning_level=LearningLevel.BEGINNER,
                        streak_days=5,
                        total_practice_minutes=140,
                        overall_performance_score=84.5
                    )
                    db.add(prof)
                    db.commit()
            created_users[u["role"]] = user
        print("✅ 4 Core Role Users created.")

        # 2. Courses across 6 categories
        courses_data = [
            {
                "title": "Beginner ASL Alphabet & Numbers",
                "slug": "beginner-asl-alphabet",
                "category": CourseCategoryEnum.BEGINNER_SIGN_LANGUAGE,
                "level": DifficultyLevel.BEGINNER,
                "desc": "Master static hand shapes for the 26 ASL alphabet letters and basic numerals 1-10.",
                "icon": "Hand"
            },
            {
                "title": "Everyday Communication & Greetings",
                "slug": "everyday-communication",
                "category": CourseCategoryEnum.EVERYDAY_COMMUNICATION,
                "level": DifficultyLevel.BEGINNER,
                "desc": "Learn essential conversational signs: Hello, Thank You, Please, Yes, No, and Help.",
                "icon": "MessageSquare"
            },
            {
                "title": "Intermediate Conversational Flow",
                "slug": "intermediate-conversational",
                "category": CourseCategoryEnum.INTERMEDIATE_SIGN_LANGUAGE,
                "level": DifficultyLevel.INTERMEDIATE,
                "desc": "Connect dynamic expressions, spatial referencing, and two-handed interaction phrases.",
                "icon": "Users"
            },
            {
                "title": "Educational & Classroom Vocabulary",
                "slug": "educational-vocabulary",
                "category": CourseCategoryEnum.EDUCATIONAL_VOCABULARY,
                "level": DifficultyLevel.INTERMEDIATE,
                "desc": "Specialized signs for academic environments, instructions, questions, and subjects.",
                "icon": "GraduationCap"
            },
            {
                "title": "Professional Workplace Communication",
                "slug": "professional-communication",
                "category": CourseCategoryEnum.PROFESSIONAL_COMMUNICATION,
                "level": DifficultyLevel.ADVANCED,
                "desc": "Corporate dialogue, meeting terminology, agreements, scheduling, and presentations.",
                "icon": "Briefcase"
            },
            {
                "title": "Advanced Dynamic Syntax & Idioms",
                "slug": "advanced-syntax-idioms",
                "category": CourseCategoryEnum.ADVANCED_SIGN_LANGUAGE,
                "level": DifficultyLevel.ADVANCED,
                "desc": "Complex grammatical structures, facial inflection alignment, and fluent storytelling.",
                "icon": "Sparkles"
            }
        ]

        for idx, c_data in enumerate(courses_data):
            c = db.query(Course).filter(Course.slug == c_data["slug"]).first()
            if not c:
                c = Course(
                    title=c_data["title"],
                    slug=c_data["slug"],
                    description=c_data["desc"],
                    category=c_data["category"],
                    level=c_data["level"],
                    estimated_hours=4.0 + idx,
                    icon=c_data["icon"],
                    order_index=idx
                )
                db.add(c)
                db.commit()
                db.refresh(c)

                # Add Modules & Lessons
                mod = Module(course_id=c.id, title=f"Module 1: Core Fundamentals", order_index=0)
                db.add(mod)
                db.commit()
                db.refresh(mod)

                les = Lesson(module_id=mod.id, title=f"Lesson 1.1: Key Sign Articulation", order_index=0)
                db.add(les)
                db.commit()
                db.refresh(les)

                # Add Signs
                if idx == 0:
                    signs_to_add = [
                        ("Sign 'A'", "Alphabet", "Fist closed with thumb upright resting on outer edge of index finger.", "Static closed fist", "Chest level center"),
                        ("Sign 'B'", "Alphabet", "Four fingers held upright with thumb folded across palm.", "Static vertical palm", "Chest level center"),
                        ("Sign 'C'", "Alphabet", "Curved hand forming a 'C' shape with thumb and fingers.", "C-shape contour", "Eye/chest level"),
                        ("Sign 'D'", "Alphabet", "Index finger pointing upright, other fingers touching thumb to form an 'o'.", "Single index pointer", "Chest level"),
                    ]
                else:
                    signs_to_add = [
                        ("Hello", "Greeting", "Dominant hand touches near temple and salutes outward gently.", "Outward fluid wave", "Head/temple level"),
                        ("Thank You", "Courtesy", "Fingertips touch chin/lips then move forward toward conversation partner.", "Forward arc", "Chin to chest"),
                        ("Please", "Courtesy", "Open palm rubs gently in circular clockwise motion on chest.", "Circular rubbing", "Chest center"),
                        ("Yes", "Affirmation", "Closed fist nods up and down pivoting at the wrist.", "Vertical wrist nod", "Chest level"),
                    ]

                for s_idx, (s_name, s_cat, s_desc, s_shape, s_pos) in enumerate(signs_to_add):
                    s = Sign(
                        lesson_id=les.id,
                        name=s_name,
                        category=s_cat,
                        description=s_desc,
                        hand_shape_guide=s_shape,
                        motion_guide="Smooth steady motion with proper cadence",
                        position_guide=s_pos,
                        order_index=s_idx
                    )
                    db.add(s)
                db.commit()

        # 3. Skills
        skills = [
            ("Finger Articulation", "Hand Control", "Precision in individual finger isolation"),
            ("Spatial Orientation", "Motion", "Accurate hand positioning relative to body"),
            ("Rhythm & Cadence", "Timing", "Natural pacing and steady hold periods"),
            ("Two-Hand Coordination", "Advanced", "Synchronous multi-hand gesture flow")
        ]
        for sk_name, sk_cat, sk_desc in skills:
            if not db.query(Skill).filter(Skill.name == sk_name).first():
                sk = Skill(name=sk_name, category=sk_cat, description=sk_desc)
                db.add(sk)
                db.commit()
                db.refresh(sk)

                # Give learner skill progress
                learner = created_users.get(UserRole.LEARNER)
                if learner:
                    db.add(SkillProgress(user_id=learner.id, skill_id=sk.id, mastery_level=82.0, practice_count=14))
                    db.commit()

        print("✅ Courses, Modules, Lessons, Signs, and Skills seeded successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
