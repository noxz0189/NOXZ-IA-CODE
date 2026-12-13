import pytest
from app.story import validate_story_input, demo_story, make_srt

def test_valid_input():
    data = validate_story_input({"idea":"Una chica encuentra una puerta secreta.", "genre":"Misterio"})
    assert data["genre"] == "Misterio"

def test_rejects_short_idea():
    with pytest.raises(ValueError):
        validate_story_input({"idea":"hola"})

def test_rejects_unknown_genre():
    with pytest.raises(ValueError):
        validate_story_input({"idea":"Una historia suficientemente larga", "genre":"No existe"})

def test_demo_has_five_scenes():
    data = validate_story_input({"idea":"Un niño busca a su perro perdido."})
    assert len(demo_story(data)["scenes"]) == 5

def test_srt_timestamp():
    srt = make_srt([{"subtitle":"Hola mundo"}], 60)
    assert "00:00:00,000 --> 00:01:00,000" in srt
    assert "Hola mundo" in srt
