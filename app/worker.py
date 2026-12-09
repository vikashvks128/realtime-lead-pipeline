"""Kafka consumer that runs the pipeline and stores leads in PostgreSQL."""
import os

import psycopg
import redis
from kafka import KafkaConsumer

from .models import Lead
from .pipeline import process

REPS = os.getenv("SALES_REPS", "rep-1,rep-2,rep-3").split(",")


def main():
    r = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    db = psycopg.connect(os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/leads"), autocommit=True)
    db.execute("""CREATE TABLE IF NOT EXISTS leads(
        id uuid PRIMARY KEY, name text, phone text, source text, score int,
        assigned_to text, created_at timestamptz)""")

    def save(lead: Lead):
        db.execute("INSERT INTO leads VALUES (%s,%s,%s,%s,%s,%s,%s)",
                   (lead.id, lead.name, lead.phone, lead.source, lead.score,
                    lead.assigned_to, lead.created_at))

    consumer = KafkaConsumer(
        os.getenv("LEADS_TOPIC", "leads.incoming"),
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
        group_id="lead-workers", enable_auto_commit=False, auto_offset_reset="earliest",
    )
    for msg in consumer:
        process(msg.value, r, REPS, save)
        consumer.commit()  # commit only after the lead is saved -> no lost leads


if __name__ == "__main__":
    main()
