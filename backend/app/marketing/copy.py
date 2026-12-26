"""Local campaign wording. Telugu and Hindi need review by a fluent speaker."""

TEXT = {
    "en": {
        "weekly_savings": ("Weekly Grocery Savings", "Everyday essentials at better prices."),
        "monthly_savings": ("Monthly Grocery Savings", "Stock up for the month and save."),
        "festival": ("Festival Offers", "Celebrate with savings from your neighbourhood store."),
        "category": ("This Week's Picks", "Good prices at your neighbourhood store."),
        "terms": "While stocks last. Prices include all taxes.",
        "mrp": "MRP", "save": "Save", "off": "OFF", "valid": "Valid", "per_kg": "",
    },
    "te": {
        "weekly_savings": ("వారపు కిరాణా ఆదా", "రోజువారీ సరుకులు తక్కువ ధరలకు."),
        "monthly_savings": ("నెలవారీ కిరాణా ఆదా", "నెలకు సరిపడా కొని ఆదా చేయండి."),
        "festival": ("పండుగ ఆఫర్లు", "మీ దగ్గరి దుకాణంలో పండుగ ఆదా."),
        "category": ("ఈ వారం ప్రత్యేకం", "మీ దగ్గరి దుకాణంలో మంచి ధరలు."),
        "terms": "స్టాక్ ఉన్నంత వరకు. ధరలలో అన్ని పన్నులు కలిపి.",
        "mrp": "MRP", "save": "ఆదా", "off": "తగ్గింపు", "valid": "చెల్లుబాటు", "per_kg": "",
    },
    "hi": {
        "weekly_savings": ("साप्ताहिक किराना बचत", "रोज़ का सामान बेहतर दाम पर।"),
        "monthly_savings": ("मासिक किराना बचत", "महीने का सामान लें और बचाएँ।"),
        "festival": ("त्योहार ऑफ़र", "आपकी पड़ोस की दुकान पर त्योहार की बचत।"),
        "category": ("इस सप्ताह के ऑफ़र", "आपकी पड़ोस की दुकान पर अच्छे दाम।"),
        "terms": "स्टॉक रहने तक। कीमतें सभी करों सहित।",
        "mrp": "MRP", "save": "बचत", "off": "छूट", "valid": "मान्य", "per_kg": "",
    },
}


def defaults(language: str, objective: str) -> dict:
    headline, body = TEXT[language][objective]
    return {"headline": headline, "body": body, "terms": TEXT[language]["terms"]}
