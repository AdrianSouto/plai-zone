def test_play_endpoint_still_works(client):
    response = client.post(
        "/play/",
        json={
            "matrix": [
                [1, 1, 0],
                [2, 2, 0],
                [0, 0, 0],
            ],
            "ai_player": 1,
        },
    )
    assert response.status_code == 200, response.text
    move = response.json()
    assert isinstance(move, list)
    assert len(move) == 2
    assert 0 <= move[0] < 3
    assert 0 <= move[1] < 3
