def test_get_courses_list(client):
    r = client.get("/courses")
    assert r.status_code == 200
    courses = r.json()
    ids = {c["id"] for c in courses}
    assert "asl-alphabet-fundamentals" in ids
    assert len(courses) == 6  # 1 real + 5 placeholder categories


def test_get_course_detail(client):
    r = client.get("/courses/asl-alphabet-fundamentals")
    assert r.status_code == 200
    course = r.json()
    assert len(course["modules"]) == 4
    total_lessons = sum(len(m["lessons"]) for m in course["modules"])
    assert total_lessons == 26


def test_get_course_not_found(client):
    r = client.get("/courses/does-not-exist")
    assert r.status_code == 404
    assert r.json()["success"] is False


def test_get_course_modules(client):
    r = client.get("/courses/asl-alphabet-fundamentals/modules")
    assert r.status_code == 200
    modules = r.json()
    assert len(modules) == 4
    assert modules[0]["title"] == "Module 1: A-F"


def test_get_module_lessons(client):
    r = client.get("/modules/asl-alpha-m1/lessons")
    assert r.status_code == 200
    signs = [l["sign"] for l in r.json()]
    assert signs == ["A", "B", "C", "D", "E", "F"]


def test_get_module_lessons_not_found(client):
    r = client.get("/modules/does-not-exist/lessons")
    assert r.status_code == 404


def test_lessons_filter_by_difficulty(client):
    r = client.get("/lessons", params={"difficulty": "Beginner"})
    assert r.status_code == 200
    assert len(r.json()) == 26


def test_lessons_filter_by_recognition_mode(client):
    r = client.get("/lessons", params={"recognition_mode": "dynamic"})
    assert r.status_code == 200
    signs = {l["sign"] for l in r.json()}
    assert signs == {"J", "Z"}

    r = client.get("/lessons", params={"recognition_mode": "static"})
    assert len(r.json()) == 24
