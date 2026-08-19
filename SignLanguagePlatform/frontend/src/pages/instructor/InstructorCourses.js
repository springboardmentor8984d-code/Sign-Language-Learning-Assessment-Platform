import React, { useEffect, useState } from "react";
import { instructorApi } from "../../api/client";

export default function InstructorCourses() {
  const [courses, setCourses] = useState(null);
  const [error, setError] = useState("");
  const [creating, setCreating] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [expandedCourseId, setExpandedCourseId] = useState(null);

  const refresh = () => {
    instructorApi
      .courses()
      .then(({ data }) => setCourses(data))
      .catch(() => setError("Could not load your courses."));
  };

  useEffect(refresh, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    setCreating(true);
    setError("");
    try {
      const { data } = await instructorApi.createCourse({ title: newTitle, description: newDescription });
      setNewTitle("");
      setNewDescription("");
      refresh();
      setExpandedCourseId(data.id);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not create the course.");
    } finally {
      setCreating(false);
    }
  };

  const handleTogglePublish = async (course) => {
    await instructorApi.updateCourse(course.id, { status: course.status === "published" ? "draft" : "published" });
    refresh();
  };

  const handleDelete = async (course) => {
    if (!window.confirm(`Delete "${course.title}" and all its lessons? This cannot be undone.`)) return;
    await instructorApi.deleteCourse(course.id);
    refresh();
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">My Courses</h1>
      <p className="text-slate-500 text-sm mb-6">
        Create courses, organize lessons, and add learning material for your students.
      </p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      <form onSubmit={handleCreate} className="bg-white border border-slate-200 rounded-xl p-5 mb-6 flex flex-col sm:flex-row gap-3">
        <input
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          placeholder="New course title, e.g. 'ASL Fundamentals'"
          className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          value={newDescription}
          onChange={(e) => setNewDescription(e.target.value)}
          placeholder="Short description (optional)"
          className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={creating || !newTitle.trim()}
          className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold px-5 py-2 rounded-lg transition whitespace-nowrap"
        >
          + Create Course
        </button>
      </form>

      {courses === null ? (
        <p className="text-slate-400 text-sm">Loading...</p>
      ) : courses.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center">
          <p className="text-4xl mb-3">📚</p>
          <p className="text-slate-600 font-medium">No courses yet.</p>
          <p className="text-slate-400 text-sm mt-1">Create your first course using the form above.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {courses.map((course) => (
            <CourseCard
              key={course.id}
              course={course}
              expanded={expandedCourseId === course.id}
              onToggleExpand={() => setExpandedCourseId(expandedCourseId === course.id ? null : course.id)}
              onTogglePublish={() => handleTogglePublish(course)}
              onDelete={() => handleDelete(course)}
              onLessonsChanged={refresh}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function CourseCard({ course, expanded, onToggleExpand, onTogglePublish, onDelete, onLessonsChanged }) {
  const [lessonTitle, setLessonTitle] = useState("");
  const [lessonContent, setLessonContent] = useState("");
  const [lessonGesture, setLessonGesture] = useState("");
  const [addingLesson, setAddingLesson] = useState(false);

  const handleAddLesson = async (e) => {
    e.preventDefault();
    if (!lessonTitle.trim()) return;
    setAddingLesson(true);
    try {
      await instructorApi.addLesson(course.id, {
        title: lessonTitle,
        content: lessonContent,
        gesture_focus: lessonGesture || null,
      });
      setLessonTitle("");
      setLessonContent("");
      setLessonGesture("");
      onLessonsChanged();
    } finally {
      setAddingLesson(false);
    }
  };

  const handleDeleteLesson = async (lessonId) => {
    await instructorApi.deleteLesson(lessonId);
    onLessonsChanged();
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
      <div className="p-5 flex items-center justify-between">
        <div className="cursor-pointer flex-1" onClick={onToggleExpand}>
          <div className="flex items-center gap-2 mb-1">
            <h3 className="font-semibold text-slate-800">{course.title}</h3>
            <span
              className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                course.status === "published" ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
              }`}
            >
              {course.status}
            </span>
          </div>
          <p className="text-sm text-slate-500">{course.description || "No description"}</p>
          <p className="text-xs text-slate-400 mt-1">{course.lessons.length} lesson(s)</p>
        </div>
        <div className="flex gap-2 whitespace-nowrap">
          <button onClick={onToggleExpand} className="text-xs font-semibold text-indigo-600 hover:underline">
            {expanded ? "Hide Lessons" : "Manage Lessons"}
          </button>
          <button onClick={onTogglePublish} className="text-xs font-semibold text-slate-600 hover:underline">
            {course.status === "published" ? "Unpublish" : "Publish"}
          </button>
          <button onClick={onDelete} className="text-xs font-semibold text-rose-600 hover:underline">
            Delete
          </button>
        </div>
      </div>

      {expanded && (
        <div className="border-t border-slate-100 bg-slate-50 p-5 space-y-4">
          {course.lessons.length > 0 && (
            <ul className="space-y-2">
              {course.lessons.map((lesson) => (
                <li key={lesson.id} className="bg-white rounded-lg border border-slate-200 p-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-slate-700 text-sm">
                        {lesson.title}
                        {lesson.gesture_focus && (
                          <span className="ml-2 text-xs font-bold text-indigo-600">[{lesson.gesture_focus}]</span>
                        )}
                      </p>
                      {lesson.content && <p className="text-xs text-slate-400 mt-0.5">{lesson.content}</p>}
                    </div>
                    <button
                      onClick={() => handleDeleteLesson(lesson.id)}
                      className="text-xs text-rose-500 font-semibold hover:underline"
                    >
                      Remove
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}

          <form onSubmit={handleAddLesson} className="bg-white rounded-lg border border-dashed border-slate-300 p-3 space-y-2">
            <p className="text-xs font-semibold text-slate-500 uppercase">Add a Lesson</p>
            <input
              value={lessonTitle}
              onChange={(e) => setLessonTitle(e.target.value)}
              placeholder="Lesson title, e.g. 'Letters A-E'"
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <textarea
              value={lessonContent}
              onChange={(e) => setLessonContent(e.target.value)}
              placeholder="Lesson content / learning material (optional)"
              rows={2}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <div className="flex gap-2">
              <input
                value={lessonGesture}
                onChange={(e) => setLessonGesture(e.target.value.toUpperCase())}
                placeholder="Focus letter (optional, e.g. A)"
                maxLength={1}
                className="w-40 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <button
                type="submit"
                disabled={addingLesson || !lessonTitle.trim()}
                className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold px-4 py-1.5 rounded-lg transition"
              >
                + Add Lesson
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
