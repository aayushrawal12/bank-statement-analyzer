"""Fast, free, deterministic categorisation for the obvious cases.

Checked in order; the first matching rule wins. Anything left goes to the LLM.
"""
import re

# (category, direction or None for both, regex on the upper-cased description)
RULES: list[tuple[str, str | None, str]] = [
    ("BOUNCE_PENALTY", "debit", r"BOUNCE|RETURN CHG|ECS RTN|NACH RTN|INSUFFICIENT|DISHONOU?R"),
    ("FEES_CHARGES", "debit", r"\bCHGS?\b|CHARGES|SMS ALERT|ANNUAL FEE|GST ON|DEBIT CARD FEE|MIN BAL"),
    ("SALARY", "credit", r"SALARY|\bSAL\b|PAYROLL"),
    ("REFUND", "credit", r"REFUND|REVERSAL|CASHBACK"),
    ("OTHER_INCOME", "credit", r"\bINT\.?PD\b|INTEREST|DIVIDEND"),
    ("CREDIT_CARD_BILL", "debit", r"CREDIT CARD|CC PAYMENT|CARD ?BILL|BILLDESK.*CARD|AUTOPAY.*CARD"),
    ("CASH_WITHDRAWAL", "debit", r"\bATM\b|\bATW\b|CASH WDL|NWD|CASH WITHDRAWAL"),
    ("INVESTMENTS", "debit", r"ZERODHA|GROWW|MUTUAL FUND|\bMF\b|\bSIP\b|\bPPF\b|\bRD\b INST|INDMONEY|UPSTOX"),
    ("INSURANCE", "debit", r"INSURANCE|\bLIC\b|POLICY ?BAZAAR|PREMIUM"),
    ("EMI_LOAN", "debit", r"\bEMI\b|LOAN|\bNACH\b|\bACH D\b|BAJAJ FIN|FINSERV|HOME CREDIT|TATA CAPITAL|FULLERTON"),
    ("RENT", "debit", r"\bRENT\b|NOBROKER|HOUSING"),
    ("FOOD_DINING", "debit", r"SWIGGY|ZOMATO|DOMINOS|MCDONALD|KFC|STARBUCKS|EATCLUB|RESTAURANT|CAFE"),
    ("GROCERIES", "debit", r"BLINKIT|ZEPTO|BIGBASKET|INSTAMART|DMART|GROFERS|JIOMART|GROCERY"),
    ("SHOPPING", "debit", r"AMAZON|FLIPKART|MYNTRA|AJIO|MEESHO|NYKAA|TATACLIQ|DECATHLON"),
    ("TRAVEL_TRANSPORT", "debit", r"UBER|\bOLA\b|RAPIDO|IRCTC|METRO|MAKEMYTRIP|INDIGO|REDBUS|FASTAG|PETROL|FUEL|HPCL|BPCL|IOCL"),
    ("UTILITIES_BILLS", "debit", r"ELECTRICITY|BESCOM|BSES|TATA POWER|AIRTEL|\bJIO\b|VODAFONE|\bVI\b|BROADBAND|GAS BILL|WATER BILL|DTH|RECHARGE"),
    ("ENTERTAINMENT", "debit", r"NETFLIX|SPOTIFY|HOTSTAR|PRIME VIDEO|BOOKMYSHOW|PVR|INOX|YOUTUBE"),
    ("HEALTH", "debit", r"PHARM|APOLLO|1MG|PRACTO|HOSPITAL|CLINIC|MEDPLUS|NETMEDS"),
    ("EDUCATION", "debit", r"SCHOOL|COLLEGE|UNIVERSITY|COURSERA|UDEMY|BYJU|UNACADEMY|TUITION"),
    ("TRANSFER", None, r"SELF TRANSFER|OWN ACCOUNT|\bSELF\b|SWEEP"),
]

_COMPILED = [(cat, direction, re.compile(pattern)) for cat, direction, pattern in RULES]


def categorise_by_rules(description: str, direction: str) -> str | None:
    text = description.upper()
    for category, rule_direction, pattern in _COMPILED:
        if rule_direction in (None, direction) and pattern.search(text):
            return category
    return None
