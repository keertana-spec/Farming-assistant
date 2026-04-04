"""
services/ai_bridge.py

Connects the Gradio UI directly to our new Scheme search backend.
"""

from services.weather_service import get_weather
from services.scheme_service import search_schemes


def process_user_query(user_input: str) -> str:
    """
    Entry point called by the UI.

    Dynamically searches the agricultural schemes dataset.
    """
    user_input_lower = user_input.lower().strip()

    # 1. Simple intent check for "Weather" (வானிலை)
    if "வானிலை" in user_input_lower or "weather" in user_input_lower:
        return get_weather(user_input)

    # 2. Search Schemes
    results = search_schemes(user_input_lower)

    if not results:
        return "மன்னிக்கவும், உங்கள் கேள்விக்கு பொருத்தமான விவசாயத் திட்டங்கள் எதுவும் கிடைக்கவில்லை. (Sorry, I couldn't find any agricultural schemes matching your query.)"

    # Grab the top matching result
    top_match = results[0]
    
    scheme_name = top_match.get("scheme_name", "Unknown")
    description = top_match.get("description", "")
    benefits = top_match.get("benefits", "")
    apply_link = top_match.get("application_process", "")

    # Format a response beautifully
    response = f"✅ **{scheme_name}**\n\n"
    
    if description:
        response += f"📖 **விவரம் (Description):**\n{description}\n\n"
    
    if benefits:
        response += f"💰 **நன்மைகள் (Benefits):**\n{benefits}\n\n"
        
    if apply_link:
        response += f"📝 **விண்ணப்பிக்கும் முறை (How to apply):**\n{apply_link}\n"
        
    return response
