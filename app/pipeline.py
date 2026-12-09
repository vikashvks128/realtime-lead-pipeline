"""Consumer logic: score, de-duplicate, assign, persist, and queue follow-up."""
import json
import uuid
from datetime import datetime, timezone
from typing import Callable, Optional, Sequence

from .assignment import assign
from .dedupe import is_duplicate
from .models import Lead, LeadIn
from .scoring import score_lead


def process(raw: bytes, redis, reps: Sequence[str],
            save: Callable[[Lead], None]) -> Optional[Lead]:
    lead_in = LeadIn(**json.loads(raw))
    lead_id = str(uuid.uuid4())
    if is_duplicate(redis, lead_in.phone, lead_id):
        return None
    lead = Lead(
        **lead_in.model_dump(),
        id=lead_id,
        score=score_lead(lead_in),
        assigned_to=assign(redis, reps),
        created_at=datetime.now(timezone.utc),
    )
    save(lead)
    # follow-up job: a worker pops this list and sends the first WhatsApp reply
    redis.rpush("queue:followup", lead.model_dump_json())
    return lead
