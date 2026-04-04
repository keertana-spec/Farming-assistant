def detect_intent(text: str) -> str:
    """
    Detect intent using English keywords (runs after translation).
    """
    text_lower = text.lower()
    
    if any(k in text_lower for k in ["pest", "attack", "insect", "worm", "bug"]):
        return "pest"
    if any(k in text_lower for k in ["crop", "plant", "yellow", "grow", "paddy", "leaf"]):
        return "crop"
    if any(k in text_lower for k in ["soil", "fertilizer", "dry", "land", "earth"]):
        return "soil"
    if any(k in text_lower for k in ["rain", "sun", "weather", "hot", "water"]):
        return "weather"
    if any(k in text_lower for k in ["scheme", "government", "subsidy", "loan", "bank", "help"]):
        return "scheme"
    return "general"
