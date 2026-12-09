import json
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app import main
from app.assignment import assign
from app.models import LeadIn
from app.pipeline import process
from app.scoring import score_lead


class FakeRedis:
    def __init__(self):
        self.kv, self.lists, self.n = {}, {}, 0

    def incr(self, key):
        self.n += 1
        return self.n

    def set(self, key, value, nx=False, ex=None):
        if nx and key in self.kv:
            return None
        self.kv[key] = value
        return True

    def rpush(self, key, value):
        self.lists.setdefault(key, []).append(value)


def raw(**kw):
    base = {"name": "Asha", "phone": "+91 98765 43210", "source": "whatsapp"}
    base.update(kw)
    return json.dumps(base).encode()


def test_phone_is_normalised():
    assert LeadIn(name="a", phone="+91-98765-43210", source="website").phone == "9876543210"


def test_hot_lead_scores_higher():
    cold = LeadIn(name="a", phone="9876543210", source="meta_ads")
    hot = LeadIn(name="a", phone="9876543210", source="whatsapp", budget_lakh=30,
                 city="Noida", message="Is a site visit possible?")
    assert score_lead(hot) > score_lead(cold)
    assert score_lead(hot) <= 100


def test_round_robin_assignment():
    r = FakeRedis()
    reps = ["a", "b", "c"]
    assert [assign(r, reps) for _ in range(4)] == ["a", "b", "c", "a"]


def test_pipeline_saves_and_queues_followup():
    r, save = FakeRedis(), MagicMock()
    lead = process(raw(), r, ["rep-1"], save)
    save.assert_called_once_with(lead)
    assert lead.assigned_to == "rep-1"
    assert len(r.lists["queue:followup"]) == 1


def test_duplicate_phone_is_skipped():
    r, save = FakeRedis(), MagicMock()
    process(raw(), r, ["rep-1"], save)
    assert process(raw(phone="09876543210"), r, ["rep-1"], save) is None
    assert save.call_count == 1


def test_api_publishes_to_kafka(monkeypatch):
    producer = MagicMock()
    monkeypatch.setattr(main, "get_producer", lambda: producer)
    res = TestClient(main.app).post("/leads", json={"name": "A", "phone": "9876543210", "source": "website"})
    assert res.status_code == 202
    producer.send.assert_called_once()


def test_api_returns_503_when_kafka_down(monkeypatch):
    producer = MagicMock()
    producer.send.side_effect = RuntimeError("broker down")
    monkeypatch.setattr(main, "get_producer", lambda: producer)
    res = TestClient(main.app).post("/leads", json={"name": "A", "phone": "9876543210", "source": "website"})
    assert res.status_code == 503


def test_invalid_phone_rejected():
    with pytest.raises(ValueError):
        LeadIn(name="a", phone="123", source="website")
