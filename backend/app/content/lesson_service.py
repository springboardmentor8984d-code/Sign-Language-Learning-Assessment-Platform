from backend.app.content.lessons import LESSONS


class LessonService:

    def get_all_lessons(self):
        return LESSONS

    def get_lesson_by_id(self, lesson_id: int):

        for lesson in LESSONS:

            if lesson["id"] == lesson_id:
                return lesson

        return None