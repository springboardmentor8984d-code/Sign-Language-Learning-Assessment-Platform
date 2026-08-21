def test_get_lessons_returns_list(client):
    r = client.get("/lessons")
    assert r.status_code == 200
    lessons = r.json()
    assert isinstance(lessons, list)
    assert len(lessons) > 0
    assert "id" in lessons[0]
    assert "sign" in lessons[0]


def test_get_single_lesson(client):
    r = client.get("/lessons/1")
    assert r.status_code == 200
    lesson = r.json()
    assert lesson["id"] == 1
    assert lesson["sign"] == "A"


def test_get_lesson_not_found_returns_standardized_error(client):
    r = client.get("/lessons/999999")
    assert r.status_code == 404
    body = r.json()
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_FOUND"
