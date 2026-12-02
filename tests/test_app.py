import importlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))


def make_client():
    tmp = tempfile.mkdtemp()
    os.environ["DATABASE_PATH"] = os.path.join(tmp, "test.db")
    import app as app_module

    importlib.reload(app_module)
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_health_endpoint():
    client = make_client()
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_sign_in_and_out_flow():
    client = make_client()
    res = client.post(
        "/visitors",
        data={"name": "Ama Mensah", "resident_visited": "Kofi", "room": "B12"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Ama Mensah" in res.data

    res = client.post("/visitors/1/checkout", follow_redirects=True)
    assert res.status_code == 200
    assert b"No visitors inside." in res.data


def test_sign_in_requires_name_and_resident():
    client = make_client()
    assert client.post("/visitors", data={"name": ""}).status_code == 400
