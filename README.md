# Realtime Lead Pipeline

Event-driven lead ingestion with **FastAPI, Kafka, Redis and PostgreSQL**.
A personal reference implementation of an event-driven lead pipeline for CRMs.
Written from scratch for learning and demonstration; it contains no employer code,
data or credentials.

```
Meta Lead Ads ┐
WhatsApp      ├─► FastAPI /leads ─► Kafka (leads.incoming) ─► Worker
Website form  ┘     validate,          durable buffer,          │
                    return 202         retries                  ├─ dedupe   (Redis SET NX, 7 days)
                                                                ├─ score    (rules, 0-100)
                                                                ├─ assign   (Redis INCR round-robin)
                                                                ├─ save     (PostgreSQL)
                                                                └─ follow-up job (Redis list)
```

## Why this design
- **API never blocks on the database.** It validates and publishes to Kafka, so a spike from an ad campaign does not slow the form or webhook.
- **No lost leads.** The worker commits the Kafka offset only after the lead is saved.
- **Safe with many workers.** Round-robin pointer and duplicate check live in Redis and are atomic.
- **Duplicates removed.** Same phone (normalised, so `+91`, `0` and spaces don't matter) within 7 days is one lead.

## Run
```bash
docker compose up --build
curl -X POST localhost:8000/leads -H 'content-type: application/json' \
  -d '{"name":"Asha","phone":"+91 98765 43210","source":"whatsapp","budget_lakh":30,"message":"site visit?"}'
```

## Tests
```bash
pip install -r requirements.txt && pytest -q
```
Kafka and Redis are mocked in tests, so they run without any services.
CI (GitHub Actions) runs the tests and builds the Docker image on every push.

## Stack
Python 3.12 · FastAPI · Pydantic v2 · Kafka · Redis · PostgreSQL · Docker · GitHub Actions
