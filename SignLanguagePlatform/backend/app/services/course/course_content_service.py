"""
CourseContentService -- Instructor-facing CRUD for Course/Lesson content
(spec: "Create and manage courses", "Create and manage lessons/modules",
"Add learning materials/content", "Organize learning paths").

Ownership: an Instructor may only edit/delete their own courses; an Admin
may manage any course (same pattern as AdminAssessmentService).
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.course_content import Course, Lesson


class CourseNotFoundError(Exception):
    pass


class CoursePermissionError(Exception):
    pass


class CourseContentService:
    def create_course(self, db: Session, created_by: str, title: str, description: str = "") -> Course:
        course = Course(title=title.strip(), description=description.strip() or None, created_by=created_by)
        db.add(course)
        db.commit()
        db.refresh(course)
        return course

    def update_course(
        self,
        db: Session,
        course_id: str,
        actor,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Course:
        course = self._get_or_raise(db, course_id)
        self._check_ownership(course, actor)
        if title is not None:
            course.title = title.strip()
        if description is not None:
            course.description = description.strip()
        if status is not None:
            course.status = status
        db.commit()
        db.refresh(course)
        return course

    def delete_course(self, db: Session, course_id: str, actor) -> None:
        course = self._get_or_raise(db, course_id)
        self._check_ownership(course, actor)
        db.delete(course)
        db.commit()

    def list_courses(self, db: Session, created_by: Optional[str] = None) -> List[Course]:
        query = db.query(Course)
        if created_by:
            query = query.filter(Course.created_by == created_by)
        return query.order_by(Course.created_at.desc()).all()

    def get_course(self, db: Session, course_id: str) -> Course:
        return self._get_or_raise(db, course_id)

    def add_lesson(
        self,
        db: Session,
        course_id: str,
        actor,
        title: str,
        content: str = "",
        gesture_focus: Optional[str] = None,
    ) -> Lesson:
        course = self._get_or_raise(db, course_id)
        self._check_ownership(course, actor)
        order = len(course.lessons)
        lesson = Lesson(
            course_id=course_id,
            order=order,
            title=title.strip(),
            content=content.strip() or None,
            gesture_focus=(gesture_focus or "").strip().upper() or None,
        )
        db.add(lesson)
        db.commit()
        db.refresh(lesson)
        return lesson

    def update_lesson(
        self,
        db: Session,
        lesson_id: str,
        actor,
        title: Optional[str] = None,
        content: Optional[str] = None,
        gesture_focus: Optional[str] = None,
    ) -> Lesson:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        if lesson is None:
            raise CourseNotFoundError(f"Lesson not found: {lesson_id}")
        self._check_ownership(lesson.course, actor)
        if title is not None:
            lesson.title = title.strip()
        if content is not None:
            lesson.content = content.strip()
        if gesture_focus is not None:
            lesson.gesture_focus = gesture_focus.strip().upper() or None
        db.commit()
        db.refresh(lesson)
        return lesson

    def delete_lesson(self, db: Session, lesson_id: str, actor) -> None:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        if lesson is None:
            raise CourseNotFoundError(f"Lesson not found: {lesson_id}")
        self._check_ownership(lesson.course, actor)
        db.delete(lesson)
        db.commit()

    # ------------------------------------------------------------------ #
    @staticmethod
    def _check_ownership(course: Course, actor) -> None:
        if actor is None:
            return
        if getattr(actor, "role", None) == "admin":
            return
        if course.created_by != actor.id:
            raise CoursePermissionError("You can only manage courses you created.")

    @staticmethod
    def _get_or_raise(db: Session, course_id: str) -> Course:
        course = db.query(Course).filter(Course.id == course_id).first()
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_id}")
        return course
