import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.course import Course, Module, Lesson, DifficultyLevel, SignType, Enrollment, Quiz, QuizQuestion, Notification

logger = logging.getLogger(__name__)

STARTER_COURSES = [
    {
        "title": "ASL Alphabet Basics",
        "description": "Master the 26 foundational fingerspelling letter shapes in American Sign Language with real-time feedback.",
        "level": DifficultyLevel.BEGINNER,
        "modules": [
            {
                "title": "Letters A to M",
                "description": "First half of the ASL manual alphabet",
                "order_index": 1,
                "lessons": [
                    {"title": f"Letter {letter}", "target_sign": letter, "sign_type": SignType.LETTER, "order_index": idx+1, "content": f"Form the hand shape for letter {letter}."}
                    for idx, letter in enumerate(["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M"])
                ]
            },
            {
                "title": "Letters N to Z",
                "description": "Second half of the ASL manual alphabet",
                "order_index": 2,
                "lessons": [
                    {"title": f"Letter {letter}", "target_sign": letter, "sign_type": SignType.LETTER, "order_index": idx+1, "content": f"Form the hand shape for letter {letter}."}
                    for idx, letter in enumerate(["N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z"])
                ]
            }
        ]
    },
    {
        "title": "Essential Conversational Signs",
        "description": "Learn 10 essential everyday ASL vocabulary words for smooth daily communication.",
        "level": DifficultyLevel.INTERMEDIATE,
        "modules": [
            {
                "title": "Daily Greetings & Etiquette",
                "description": "Common conversational openers and polite phrases",
                "order_index": 1,
                "lessons": [
                    {"title": "Sign 'Hello'", "target_sign": "Hello", "sign_type": SignType.WORD, "order_index": 1, "content": "Wave palm outward near temple level."},
                    {"title": "Sign 'Thank You'", "target_sign": "Thank You", "sign_type": SignType.WORD, "order_index": 2, "content": "Move fingertips from chin forward toward recipient."},
                    {"title": "Sign 'Please'", "target_sign": "Please", "sign_type": SignType.WORD, "order_index": 3, "content": "Circular motion with flat palm over chest."},
                    {"title": "Sign 'Sorry'", "target_sign": "Sorry", "sign_type": SignType.WORD, "order_index": 4, "content": "Rub 'S' fist in circular motion over chest."},
                    {"title": "Sign 'Help'", "target_sign": "Help", "sign_type": SignType.WORD, "order_index": 5, "content": "Place thumb-up fist on flat non-dominant palm and lift."}
                ]
            },
            {
                "title": "Social Expressions & Needs",
                "description": "Expressing needs, feelings, and responses",
                "order_index": 2,
                "lessons": [
                    {"title": "Sign 'Water'", "target_sign": "Water", "sign_type": SignType.WORD, "order_index": 1, "content": "Tap 'W' hand shape index finger against chin."},
                    {"title": "Sign 'Love'", "target_sign": "Love", "sign_type": SignType.WORD, "order_index": 2, "content": "Cross arms into fists over chest."},
                    {"title": "Sign 'Yes'", "target_sign": "Yes", "sign_type": SignType.WORD, "order_index": 3, "content": "Nod 'S' fist up and down like a head nod."},
                    {"title": "Sign 'No'", "target_sign": "No", "sign_type": SignType.WORD, "order_index": 4, "content": "Snap index and middle finger down onto thumb tip."},
                    {"title": "Sign 'Family'", "target_sign": "Family", "sign_type": SignType.WORD, "order_index": 5, "content": "Circle both 'F' hand shapes from pinky touch to thumb touch."}
                ]
            }
        ]
    },
    {
        "title": "Emergency & Help Signs",
        "description": "Critical ASL signs for urgent situations, safety, medical assistance, and emergency response.",
        "level": DifficultyLevel.ADVANCED,
        "modules": [
            {
                "title": "Urgent Assistance & Safety",
                "description": "Emergency signals and urgent requests",
                "order_index": 1,
                "lessons": [
                    {"title": "Sign 'Danger'", "target_sign": "Danger", "sign_type": SignType.WORD, "order_index": 1, "content": "Arc curved hands upward in front of chest."},
                    {"title": "Sign 'Fire'", "target_sign": "Fire", "sign_type": SignType.WORD, "order_index": 2, "content": "Wiggle fingers while alternating hands upward."},
                    {"title": "Sign 'Hospital'", "target_sign": "Hospital", "sign_type": SignType.WORD, "order_index": 3, "content": "Draw a cross on upper arm with 'H' hand shape."},
                    {"title": "Sign 'Doctor'", "target_sign": "Doctor", "sign_type": SignType.WORD, "order_index": 4, "content": "Tap bent hand shape onto wrist pulse point."},
                    {"title": "Sign 'Stop'", "target_sign": "Stop", "sign_type": SignType.WORD, "order_index": 5, "content": "Chop open palm down into flat non-dominant palm."}
                ]
            },
            {
                "title": "First Responders & Health",
                "description": "Interacting with emergency medical services",
                "order_index": 2,
                "lessons": [
                    {"title": "Sign 'Call'", "target_sign": "Call", "sign_type": SignType.WORD, "order_index": 1, "content": "'C' hand shape brought from ear forward."},
                    {"title": "Sign 'Police'", "target_sign": "Police", "sign_type": SignType.WORD, "order_index": 2, "content": "Tap 'C' hand shape against chest badge position."},
                    {"title": "Sign 'Medicine'", "target_sign": "Medicine", "sign_type": SignType.WORD, "order_index": 3, "content": "Twist middle finger in palm of non-dominant hand."},
                    {"title": "Sign 'Emergency'", "target_sign": "Emergency", "sign_type": SignType.WORD, "order_index": 4, "content": "Shake 'E' hand shape side to side with urgency."},
                    {"title": "Sign 'Safe'", "target_sign": "Safe", "sign_type": SignType.WORD, "order_index": 5, "content": "Cross 'S' fists at wrists and uncross dynamically outward."}
                ]
            }
        ]
    }
]

def seed_starter_courses(db: Session) -> int:
    """
    Seeds starter courses into the database if the Course table is empty.
    Returns the number of created courses.
    """
    existing_count = db.query(Course).count()
    if existing_count > 0:
        logger.info(f"Database already contains {existing_count} courses. Skipping seeding.")
        return 0

    logger.info("Seeding 3 starter courses into database...")
    created_courses = 0
    for course_data in STARTER_COURSES:
        course = Course(
            title=course_data["title"],
            description=course_data["description"],
            level=course_data["level"],
            is_approved=True
        )
        db.add(course)
        db.flush()

        for mod_data in course_data["modules"]:
            module = Module(
                course_id=course.id,
                title=mod_data["title"],
                description=mod_data["description"],
                order_index=mod_data["order_index"]
            )
            db.add(module)
            db.flush()

            for les_data in mod_data["lessons"]:
                lesson = Lesson(
                    module_id=module.id,
                    title=les_data["title"],
                    content=les_data["content"],
                    sign_type=les_data["sign_type"],
                    target_sign=les_data["target_sign"],
                    order_index=les_data["order_index"]
                )
                db.add(lesson)

        created_courses += 1

    db.commit()
    logger.info(f"Successfully seeded {created_courses} starter courses.")
    return created_courses


def seed_users(db: Session):
    """
    Seeds default role-based users if they do not exist.
    """
    from app.db import models
    from app.core import security
    
    users_to_seed = [
        {"email": "learner@signlingo.com", "role": "Learner", "first_name": "Alex", "last_name": "Learner"},
        {"email": "instructor@signlingo.com", "role": "Instructor", "first_name": "Prof. Sarah", "last_name": "Jenkins"},
        {"email": "trainer@signlingo.com", "role": "Trainer", "first_name": "Taylor", "last_name": "Reed"},
        {"email": "admin@signlingo.com", "role": "Admin", "first_name": "System", "last_name": "Administrator"},
        {"email": "maya.learner@signlingo.com", "role": "Learner", "first_name": "Maya", "last_name": "Patel"},
        {"email": "jordan.learner@signlingo.com", "role": "Learner", "first_name": "Jordan", "last_name": "Reed"},
        {"email": "sam.learner@signlingo.com", "role": "Learner", "first_name": "Sam", "last_name": "Kim"}
    ]
    
    for udata in users_to_seed:
        existing = db.query(models.User).filter(models.User.email == udata["email"]).first()
        if not existing:
            user = models.User(
                email=udata["email"],
                hashed_password=security.get_password_hash("Password123!"),
                role=udata["role"],
                is_superuser=(udata["role"] == "Admin")
            )
            db.add(user)
            db.flush()
            
            profile = models.Profile(
                user_id=user.id,
                first_name=udata["first_name"],
                last_name=udata["last_name"]
            )
            db.add(profile)
            
            notif_settings = models.NotificationSettings(
                user_id=user.id
            )
            db.add(notif_settings)
            
    db.commit()
    logger.info("Successfully seeded default role-based users.")


def seed_demo_operational_data(db: Session):
    """
    Builds a complete role-testing dataset without overwriting user-created records.
    Includes authored courses, enrollments, quizzes, attempts, and role-specific notifications.
    """
    from app.db import models

    users = {user.email: user for user in db.query(models.User).all()}
    instructor = users.get("instructor@signlingo.com")
    trainer = users.get("trainer@signlingo.com")
    admin = users.get("admin@signlingo.com")
    learners = [
        users.get("learner@signlingo.com"),
        users.get("maya.learner@signlingo.com"),
        users.get("jordan.learner@signlingo.com"),
        users.get("sam.learner@signlingo.com"),
    ]
    learners = [learner for learner in learners if learner]

    demo_courses = [
        {
            "title": "Workplace ASL Essentials",
            "description": "Role-play meetings, introductions, clarifying questions, and polite workplace exchanges.",
            "level": DifficultyLevel.INTERMEDIATE,
            "creator": instructor,
            "is_approved": True,
            "modules": [
                {
                    "title": "Meetings and Introductions",
                    "lessons": [
                        ("Introduce Yourself", "Hello", SignType.WORD, "Practice greeting a teammate and introducing yourself clearly."),
                        ("Ask for Help", "Help", SignType.WORD, "Signal that support is needed during a conversation."),
                        ("Confirm Yes", "Yes", SignType.WORD, "Use a clear nodding fist motion to confirm understanding."),
                    ],
                },
                {
                    "title": "Clarifying Conversation",
                    "lessons": [
                        ("Say No Respectfully", "No", SignType.WORD, "Practice a concise no response for workplace context."),
                        ("Request More Detail", "More", SignType.WORD, "Ask for additional information during a discussion."),
                        ("Thank a Colleague", "Thank You", SignType.WORD, "Close a workplace exchange politely."),
                    ],
                },
            ],
        },
        {
            "title": "Accessible Classroom Signs",
            "description": "Adapted classroom vocabulary with readable pacing for fine-motor and visual accessibility needs.",
            "level": DifficultyLevel.BEGINNER,
            "creator": trainer,
            "is_approved": False,
            "modules": [
                {
                    "title": "Classroom Requests",
                    "lessons": [
                        ("Ask Please", "Please", SignType.WORD, "Use a flat palm circular motion over the chest."),
                        ("Need Water", "Water", SignType.WORD, "Tap the W hand shape near the chin."),
                        ("Need a Break", "Stop", SignType.WORD, "Use a firm open-palm stop movement."),
                    ],
                },
                {
                    "title": "Accessible Practice Pace",
                    "lessons": [
                        ("Show Happy", "Happy", SignType.WORD, "Practice an upbeat two-hand chest movement."),
                        ("Show Sorry", "Sorry", SignType.WORD, "Rub the S fist in a small chest circle."),
                    ],
                },
            ],
        },
        {
            "title": "Emergency Response ASL Drill",
            "description": "Fast recognition practice for safety, medical, and first-response vocabulary.",
            "level": DifficultyLevel.ADVANCED,
            "creator": admin,
            "is_approved": True,
            "modules": [
                {
                    "title": "Safety Signals",
                    "lessons": [
                        ("Report Danger", "Danger", SignType.WORD, "Arc curved hands upward in front of the chest."),
                        ("Call for Doctor", "Doctor", SignType.WORD, "Tap a bent hand shape at the wrist."),
                        ("Say Hospital", "Hospital", SignType.WORD, "Draw a cross with an H hand shape."),
                    ],
                }
            ],
        },
    ]

    created_or_found_courses = []
    for course_data in demo_courses:
        course = db.query(Course).filter(Course.title == course_data["title"]).first()
        if not course:
            course = Course(
                title=course_data["title"],
                description=course_data["description"],
                level=course_data["level"],
                created_by_id=course_data["creator"].id if course_data["creator"] else None,
                is_approved=course_data["is_approved"],
            )
            db.add(course)
            db.flush()

            for module_index, module_data in enumerate(course_data["modules"], start=1):
                module = Module(
                    course_id=course.id,
                    title=module_data["title"],
                    order_index=module_index,
                )
                db.add(module)
                db.flush()

                for lesson_index, (title, target_sign, sign_type, content) in enumerate(module_data["lessons"], start=1):
                    db.add(Lesson(
                        module_id=module.id,
                        title=title,
                        target_sign=target_sign,
                        sign_type=sign_type,
                        content=content,
                        order_index=lesson_index,
                    ))
        else:
            course.created_by_id = course.created_by_id or (course_data["creator"].id if course_data["creator"] else None)
            course.is_approved = course_data["is_approved"]
        created_or_found_courses.append(course)

    db.flush()

    for course in db.query(Course).all():
        existing_quiz = db.query(Quiz).filter(Quiz.course_id == course.id).first()
        if existing_quiz:
            continue

        quiz = Quiz(
            course_id=course.id,
            title=f"{course.title} Gesture Check",
            description="Role-test quiz with camera verification and visual ASL recognition.",
            passing_score=70.0,
        )
        db.add(quiz)
        db.flush()

        first_lessons = db.query(Lesson).join(Module).filter(Module.course_id == course.id).order_by(Module.order_index, Lesson.order_index).limit(3).all()
        targets = [lesson.target_sign for lesson in first_lessons] or ["A", "B", "C"]
        db.add(QuizQuestion(
            quiz_id=quiz.id,
            question_text=f"Show the ASL sign for '{targets[0]}' using the camera.",
            question_type="CAMERA_GESTURE",
            option_a="PASSED",
            option_b="TRY_AGAIN",
            option_c="SKIP",
            option_d="REVIEW",
            correct_option="PASSED",
            target_sign=targets[0],
        ))
        db.add(QuizQuestion(
            quiz_id=quiz.id,
            question_text=f"Which visual sign guide matches '{targets[min(1, len(targets) - 1)]}'?",
            question_type="VISUAL_IMAGE",
            option_a=targets[0],
            option_b=targets[min(1, len(targets) - 1)],
            option_c=targets[min(2, len(targets) - 1)],
            option_d="Z",
            correct_option="B",
            target_sign=targets[min(1, len(targets) - 1)],
        ))
        db.add(QuizQuestion(
            quiz_id=quiz.id,
            question_text="What should learners do before submitting a camera gesture quiz answer?",
            question_type="TEXT_MCQ",
            option_a="Hold the sign steady inside the camera guide",
            option_b="Turn the camera off",
            option_c="Skip the reference image",
            option_d="Submit without practicing",
            correct_option="A",
            target_sign=targets[0],
        ))

    approved_courses = db.query(Course).filter(Course.is_approved == True).order_by(Course.id).all()
    progress_values = [100.0, 65.0, 35.0, 12.0]
    for learner_index, learner in enumerate(learners):
        for course_index, course in enumerate(approved_courses[:3]):
            existing = db.query(Enrollment).filter(
                Enrollment.user_id == learner.id,
                Enrollment.course_id == course.id,
            ).first()
            if existing:
                continue
            progress = progress_values[(learner_index + course_index) % len(progress_values)]
            db.add(Enrollment(
                user_id=learner.id,
                course_id=course.id,
                progress_percent=progress,
                is_completed=progress >= 100.0,
                completed_at=datetime.utcnow() - timedelta(days=1) if progress >= 100.0 else None,
            ))

    attempts_count = db.query(models.AttemptLog).count()
    if attempts_count == 0:
        signs = ["A", "B", "C", "Hello", "Help", "Please", "Danger"]
        scores = [94.0, 88.0, 76.0, 61.0, 82.0, 49.0, 91.0]
        for learner_index, learner in enumerate(learners):
            for attempt_index, sign in enumerate(signs):
                score = scores[(learner_index + attempt_index) % len(scores)]
                db.add(models.AttemptLog(
                    user_id=learner.id,
                    sign_id=sign,
                    score=score,
                    is_correct=score >= 70.0,
                    feedback="Hold the hand shape steady inside the guide box.",
                    duration_seconds=8.0 + attempt_index,
                    timestamp=datetime.utcnow() - timedelta(days=6 - attempt_index),
                    landmarks_series=[],
                ))

    demo_notifications = []
    if admin:
        demo_notifications.append((admin.id, "Course Pending Approval", "Taylor Reed submitted 'Accessible Classroom Signs' for admin review.", "PENDING_APPROVAL"))
    if instructor:
        demo_notifications.append((instructor.id, "Course Approved", "Your 'Workplace ASL Essentials' course is live in the learner catalog.", "COURSE_APPROVED"))
    if trainer:
        demo_notifications.append((trainer.id, "Trainer Submission Received", "'Accessible Classroom Signs' is waiting for admin approval.", "PENDING_APPROVAL"))
    for learner in learners[:2]:
        demo_notifications.append((learner.id, "New Course Available", "'Workplace ASL Essentials' is ready in your learner catalog.", "COURSE_UPDATE"))

    for user_id, title, message, category in demo_notifications:
        exists = db.query(Notification).filter(Notification.user_id == user_id, Notification.title == title).first()
        if not exists:
            db.add(Notification(user_id=user_id, title=title, message=message, category=category))

    db.commit()
    logger.info("Successfully seeded complete demo operational data.")
