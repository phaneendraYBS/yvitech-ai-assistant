SECURITY_KEYWORDS = [
    "hacked", "ransomware", "breach", "breached", "cyber attack",
    "cyberattack", "malware", "compromised", "data leak", "ddos"
]

LEAD_TRIGGER_KEYWORDS = [
    "talk to sales", "contact me", "get a quote", "proposal",
    "book a demo", "schedule a call", "consultation", "hire you",
    "leave my contact", "leave my details"
]


def detect_security_emergency(text: str) -> bool:
    """Checks if the visitor is reporting an active cyber security incident."""
    lowered = text.lower()
    return any(kw in lowered for kw in SECURITY_KEYWORDS)


def detect_lead_intent(text: str) -> bool:
    """Checks if the visitor wants to connect with sales or leave contact details."""
    lowered = text.lower().strip()
    if lowered in ["yes", "yeah", "sure", "please do", "ok", "okay", "yes please"]:
        return True
    return any(kw in lowered for kw in LEAD_TRIGGER_KEYWORDS)


def route_lead_region(country: str) -> str:
    """Routes the lead to Dubai, Hyderabad, or Global based on Section 21/23 rules."""
    c = country.lower()
    if any(k in c for k in ["uae", "dubai", "abu dhabi", "sharjah", "saudi", "qatar", "oman", "kuwait", "bahrain", "middle east", "gcc"]):
        return "Dubai Team (+971-566381490)"
    if any(k in c for k in ["india", "hyderabad", "bangalore", "bengaluru", "mumbai", "delhi", "singapore", "malaysia", "japan", "australia", "apac", "asia"]):
        return "Hyderabad Team (+91-9014986761)"
    return "Global Desk (info@yvitech.com)"
