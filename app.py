import sys
import os

# Ensure the project root is in the path so we can import 'services' correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import gradio as gr
from services.ai_bridge import process_user_query
from services.weather_service import get_weather
from services.scheme_service import search_schemes

def handle_weather(location: str):
    if not location or not location.strip():
        return "தயவுசெய்து ஒரு ஊரின் பெயரை உள்ளிடவும் (எ.கா. Madurai, Chennai)."
    try:
        return get_weather(location.strip())
    except Exception as e:
        return f"பிழை ஏற்பட்டது (Error): {e}"

def handle_schemes(query: str):
    if not query or not query.strip():
        return "தயவுசெய்து ஒரு விவசாயத் திட்டத்தையோ அல்லது பயிரையோ தேடவும் (எ.கா. Paddy, PM Kisan)."
    try:
        results = search_schemes(query.strip())
        if not results:
            return "❌ எந்த திட்டமும் கண்டுபிடிக்கப்படவில்லை. வேறு வார்த்தைகளைப் பயன்படுத்தி முயற்சிக்கவும்."
            
        output = f"✅ **{len(results)} திட்டங்கள் கிடைத்துள்ளன:**\n\n"
        for idx, scheme in enumerate(results, 1):
            name = scheme.get("Scheme Name", "பெயரில்லாத திட்டம்")
            output += f"**{idx}. {name}**\n"
            if "Description" in scheme:
                output += f"   - **விவரம்:** {scheme['Description'][:150]}...\n"
            if "Benefits" in scheme:
                output += f"   - **பயன்கள்:** {scheme['Benefits'][:100]}\n"
            output += "\n"
        return output
    except Exception as e:
        return f"பிழை ஏற்பட்டது (Error): {e}"

def handle_general(query: str):
    if not query or not query.strip():
        return "தயவுசெய்து உங்கள் கேள்வியை உள்ளிடவும்."
    try:
        return process_user_query(query.strip())
    except Exception as e:
        return f"பிழை ஏற்பட்டது (Error): {e}"


# ---------------------------------------------------------------------------
# Beautiful Tabbed Gradio Interface
# ---------------------------------------------------------------------------
with gr.Blocks(title="உள்ளூர் AI விவசாய உதவியாளர்", theme=gr.themes.Soft()) as demo:
    gr.Markdown("<h1 style='text-align: center;'>🌾 உள்ளூர் AI விவசாய உதவியாளர்</h1>")
    gr.Markdown("<h3 style='text-align: center; color: gray;'>உங்கள் நிலத்திற்கான வானிலை, திட்டங்கள் மற்றும் ஆலோசனைகள்!</h3>")

    with gr.Tabs():
        # TAB 1: Weather
        with gr.TabItem("🌤️ வானிலை சரிபார்ப்பு (Weather)"):
            gr.Markdown("உங்கள் ஊரின் தற்போதைய வானிலை மற்றும் விவசாய ஆலோசனைகளை பெற ஊரின் பெயரை உள்ளிடவும்.")
            with gr.Row():
                with gr.Column(scale=1):
                    weather_input = gr.Textbox(label="ஊரின் பெயர் (எ.கா. Madurai, Coimbatore)", placeholder="Madurai")
                    weather_btn = gr.Button("வானிலை சரிபார்", variant="primary")
                with gr.Column(scale=2):
                    weather_output = gr.Markdown("உங்கள் வானிலை அறிக்கை இங்கே தோன்றும்...")
                    
            weather_btn.click(fn=handle_weather, inputs=weather_input, outputs=weather_output)
            weather_input.submit(fn=handle_weather, inputs=weather_input, outputs=weather_output)

        # TAB 2: Schemes
        with gr.TabItem("📜 அரசாங்க திட்டங்கள் (Schemes)"):
            gr.Markdown("மானியங்கள், கடன் உதவிகள் அல்லது திட்டங்களை தேட முக்கிய வார்த்தைகளை உள்ளிடவும்.")
            with gr.Row():
                with gr.Column(scale=1):
                    schemes_input = gr.Textbox(label="தேடல் (எ.கா. fertilizer, tractor, paddy)", placeholder="PM Kisan")
                    schemes_btn = gr.Button("திட்டங்களை தேடு", variant="primary")
                with gr.Column(scale=2):
                    schemes_output = gr.Markdown("முடிவுகள் இங்கே தோன்றும்...")
                    
            schemes_btn.click(fn=handle_schemes, inputs=schemes_input, outputs=schemes_output)
            schemes_input.submit(fn=handle_schemes, inputs=schemes_input, outputs=schemes_output)

        # TAB 3: General Chat (AI Bridge)
        with gr.TabItem("🤖 பொதுவான கேள்விகள் (General Chat)"):
            gr.Markdown("விவசாயம் தொடர்பான எந்த கேள்வியையும் நீங்கள் இங்கு கேட்கலாம்.")
            with gr.Row():
                with gr.Column(scale=1):
                    chat_input = gr.Textbox(label="உங்கள் கேள்வி", placeholder="பறவைகளை விரட்ட என்ன செய்வது?", lines=3)
                    chat_btn = gr.Button("சமர்ப்பி", variant="primary")
                with gr.Column(scale=2):
                    chat_output = gr.Markdown("பதில்...")
                    
            chat_btn.click(fn=handle_general, inputs=chat_input, outputs=chat_output)
            chat_input.submit(fn=handle_general, inputs=chat_input, outputs=chat_output)


if __name__ == "__main__":
    # Launch on all interfaces so it can be accessed locally
    demo.launch(server_name="0.0.0.0", server_port=7860)
