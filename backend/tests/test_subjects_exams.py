def test_subject_crud_flow(client, auth):
    created = client.post("/api/subjects", headers=auth, json={
        "name": "  Calculus   II ", "weak_topics": "Series", "hours_per_week": 6, "exam_date": "2030-04-01"})
    assert created.status_code == 201
    sid = created.json()["id"]
    assert created.json()["name"] == "Calculus II" and created.json()["exam_date"] == "2030-04-01"

    assert len(client.get("/api/subjects", headers=auth).json()) == 1
    upd = client.put(f"/api/subjects/{sid}", headers=auth, json={"hours_per_week": 9, "exam_date": "2030-04-10"})
    assert upd.status_code == 200 and upd.json()["hours_per_week"] == 9 and upd.json()["exam_date"] == "2030-04-10"
    assert len(upd.json()["exams"]) == 1

    assert client.delete(f"/api/subjects/{sid}", headers=auth).status_code == 204
    assert client.get("/api/subjects", headers=auth).json() == []


def test_subject_validation_and_duplicates(client, auth, subject):
    assert client.post("/api/subjects", headers=auth, json={"name": "", "hours_per_week": 5}).status_code == 422
    assert client.post("/api/subjects", headers=auth, json={"name": "X", "hours_per_week": 99}).status_code == 422
    dup = client.post("/api/subjects", headers=auth, json={"name": "data structures", "hours_per_week": 5})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "SUBJECT_EXISTS"
    past = client.post("/api/subjects", headers=auth, json={"name": "Old", "hours_per_week": 5, "exam_date": "2020-01-01"})
    assert past.status_code == 422 and past.json()["error"]["code"] == "EXAM_DATE_IN_PAST"


def test_students_cannot_access_each_others_subjects(client, auth, other_auth, subject):
    sid = subject["id"]
    assert client.get("/api/subjects", headers=other_auth).json() == []
    assert client.put(f"/api/subjects/{sid}", headers=other_auth, json={"name": "Hacked"}).status_code == 403
    assert client.delete(f"/api/subjects/{sid}", headers=other_auth).status_code == 403
    assert client.delete("/api/subjects/9999", headers=auth).status_code == 404


def test_exam_endpoints(client, auth, subject):
    created = client.post("/api/exams", headers=auth, json={"subject_id": subject["id"], "title": "Midterm", "exam_date": "2030-03-12"})
    assert created.status_code == 201
    listing = client.get("/api/exams", headers=auth, params={"subject_id": subject["id"]}).json()
    assert [e["title"] for e in listing] == ["Midterm", "Final exam"]
    assert client.put(f"/api/exams/{created.json()['id']}", headers=auth, json={"title": "Quiz"}).json()["title"] == "Quiz"
    assert client.delete(f"/api/exams/{created.json()['id']}", headers=auth).status_code == 204
    assert client.post("/api/exams", headers=auth, json={"subject_id": 999, "exam_date": "2030-03-12"}).status_code == 404
