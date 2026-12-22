"""The fixed list of categories. Every transaction ends up in exactly one of these."""

CATEGORIES = {
    # money in
    "SALARY": "credit",
    "OTHER_INCOME": "credit",
    "REFUND": "credit",
    # money out
    "EMI_LOAN": "debit",
    "CREDIT_CARD_BILL": "debit",
    "RENT": "debit",
    "FOOD_DINING": "debit",
    "GROCERIES": "debit",
    "SHOPPING": "debit",
    "TRAVEL_TRANSPORT": "debit",
    "UTILITIES_BILLS": "debit",
    "ENTERTAINMENT": "debit",
    "HEALTH": "debit",
    "EDUCATION": "debit",
    "INVESTMENTS": "debit",
    "INSURANCE": "debit",
    "CASH_WITHDRAWAL": "debit",
    "FEES_CHARGES": "debit",
    "BOUNCE_PENALTY": "debit",
    # either direction
    "TRANSFER": "any",
    "OTHER": "any",
}

INCOME_CATEGORIES = {"SALARY", "OTHER_INCOME"}
NON_SPEND_CATEGORIES = {"TRANSFER", "INVESTMENTS", "CREDIT_CARD_BILL"}  # money moved, not consumed


def allowed_for(direction: str) -> list[str]:
    return [c for c, d in CATEGORIES.items() if d in (direction, "any")]
