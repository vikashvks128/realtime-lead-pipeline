"""Rule-based lead scoring. Kept pure so it is fast and unit-testable."""
from .models import LeadIn

SOURCE_WEIGHT = {"meta_ads": 20, "whatsapp": 30, "website": 25}
HOT_WORDS = ("site visit", "book", "price", "available", "loan")


def score_lead(lead: LeadIn) -> int:
    score = SOURCE_WEIGHT[lead.source]
    if lead.budget_lakh:
        score += min(int(lead.budget_lakh), 40)
    if lead.city:
        score += 10
    if lead.message and any(w in lead.message.lower() for w in HOT_WORDS):
        score += 20
    return min(score, 100)
