from arena.config import settings
from arena.seed import ensure_house_bot

from .conftest import WINNER_BOT, upload_bot


def test_upload_list_and_manage_bot(client):
    response = upload_bot(client, "  Alfa  ")
    assert response.status_code == 201, response.text
    payload = response.json()
    bot = payload["bot"]
    token = payload["token"]

    assert bot["name"] == "Alfa"
    assert bot["version"] == 1
    assert bot["rating"] == 1500.0
    assert bot["games"] == 0
    assert len(token) >= 32

    listed = client.get("/bots")
    assert listed.status_code == 200
    assert [item["name"] for item in listed.json()] == ["Alfa"]

    detail = client.get(f"/bots/{bot['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == bot["id"]

    no_token = client.delete(f"/bots/{bot['id']}")
    assert no_token.status_code == 401

    wrong_token = client.delete(
        f"/bots/{bot['id']}", headers={"X-Bot-Token": "no-es-el-token"}
    )
    assert wrong_token.status_code == 403

    updated = client.put(
        f"/bots/{bot['id']}",
        headers={"X-Bot-Token": token},
        files={"file": ("v2.py", WINNER_BOT, "text/x-python")},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["version"] == 2

    deleted = client.delete(
        f"/bots/{bot['id']}", headers={"X-Bot-Token": token}
    )
    assert deleted.status_code == 204
    assert client.get(f"/bots/{bot['id']}").status_code == 404
    assert client.get("/bots").json() == []


def test_upload_rejects_invalid_files(client):
    no_py = client.post(
        "/bots",
        data={"name": "Malo"},
        files={"file": ("bot.txt", WINNER_BOT, "text/plain")},
    )
    assert no_py.status_code == 400

    syntax = upload_bot(client, "Sintaxis", "class Player(:\n")
    assert syntax.status_code == 400
    assert "Python válido" in syntax.json()["detail"]

    no_class = upload_bot(client, "Sin clase", "x = 1\n")
    assert no_class.status_code == 400
    assert "Player" in no_class.json()["detail"]

    no_play = upload_bot(
        client,
        "Sin play",
        "class Player:\n    def __init__(self, player_id):\n        pass\n",
    )
    assert no_play.status_code == 400
    assert "play" in no_play.json()["detail"]

    empty = upload_bot(client, "Vacío", "   \n")
    assert empty.status_code == 400

    bad_name = upload_bot(client, "   ")
    assert bad_name.status_code == 400

    too_large = upload_bot(
        client,
        "Grande",
        WINNER_BOT + "\n# " + ("x" * (settings.max_bot_file_bytes + 10)),
    )
    assert too_large.status_code == 413


def test_house_bot_is_protected(client, db, monkeypatch):
    monkeypatch.setattr(settings, "seed_house_bot", True)
    house = ensure_house_bot(db)
    assert house is not None

    delete = client.delete(f"/bots/{house.id}")
    assert delete.status_code == 403

    update = client.put(
        f"/bots/{house.id}",
        files={"file": ("v2.py", WINNER_BOT, "text/x-python")},
    )
    assert update.status_code == 403

    listed = client.get("/bots").json()
    assert [item["is_house"] for item in listed] == [True]
