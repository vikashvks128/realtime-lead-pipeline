"""HTTP entry point. Channels (Meta webhook, WhatsApp, website form) POST here;
the API only validates and publishes to Kafka, so it stays fast under load."""
import os

from fastapi import FastAPI, HTTPException

from .models import LeadIn

TOPIC = os.getenv("LEADS_TOPIC", "leads.incoming")
app = FastAPI(title="Realtime Lead Pipeline")
_producer = None


def get_producer():
    global _producer
    if _producer is None:
        from kafka import KafkaProducer
        _producer = KafkaProducer(
            bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
            acks="all", retries=5,
        )
    return _producer


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/leads", status_code=202)
def ingest(lead: LeadIn):
    try:
        get_producer().send(TOPIC, key=lead.phone.encode(), value=lead.model_dump_json().encode())
    except Exception as exc:  # broker down -> tell the caller to retry
        raise HTTPException(status_code=503, detail="queue unavailable") from exc
    return {"accepted": True}
