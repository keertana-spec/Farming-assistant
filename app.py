import sys
import os

# Ensure the project root is in the path so we can import 'services' correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import gradio as gr
from services.ai_bridge import process_user_query
from services.weather_service import get_weather
from services.scheme_service import search_schemes

def handle_weather(city_choice: str, custom_city: str):
    # Use custom city if typed, otherwise use the Radio button choice
    location = custom_city.strip() if custom_city.strip() else city_choice
    if not location or location == "Other (Type below)":
        return "தயவுசெய்து ஒரு ஊரின் பெயரை உள்ளிடவும் (Please enter a city name)."
    try:
        return get_weather(location.strip())
    except Exception as e:
        return f"பிழை (Error): {e}"

def handle_schemes(category_choice: str, query: str):
    search_term = query.strip() if query.strip() else category_choice
    if not search_term or search_term == "Custom Search":
        return "தயவுசெய்து நீங்கள் தேடும் திட்டத்தை அல்லது தேடல் வார்த்தையை உள்ளிடவும்."
    try:
        results = search_schemes(search_term.strip())
        if not results:
            return "❌ எந்த அதிகாரப்பூர்வ திட்டமும் கண்டுபிடிக்கப்படவில்லை. வேறு வார்த்தைகளைப் பயன்படுத்தி முயற்சிக்கவும்."
            
        output = f"✅ **{len(results)} திட்டங்கள் கிடைத்துள்ளன (Schemes Found):**\n\n"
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
        return f"பிழை (Error): {e}"

def handle_general(query: str):
    if not query or not query.strip():
        return "தயவுசெய்து உங்கள் கேள்வியை உள்ளிடவும்."
    try:
        return process_user_query(query.strip())
    except Exception as e:
        return f"பிழை (Error): {e}"


# ---------------------------------------------------------------------------
# Upgraded Gradio Interface with Quick-Select Buttons
# ---------------------------------------------------------------------------
with gr.Blocks(title="உள்ளூர் AI விவசாய உதவியாளர்", theme=gr.themes.Soft()) as demo:
    gr.Markdown("<h1 style='text-align: center; color: darkgreen;'>🌾 உள்ளூர் AI விவசாய உதவியாளர்</h1>")
    gr.Markdown("<h3 style='text-align: center; color: gray;'>வானிலை, திட்டங்கள், மற்றும் உழவர் ஆளுமை (Collaborator Integration)</h3>")

    with gr.Tabs():
        # TAB 1: Weather
        with gr.TabItem("🌤️ வானிலை சரிபார்ப்பு (Weather)"):
            gr.Markdown("**உங்கள் ஊரின் வானிலை மற்றும் விவசாய ஆலோசனைகளை பெற பட்டன்களை தேர்ந்தெடுக்கவும்.**")
            with gr.Row():
                with gr.Column(scale=1):
                    weather_radio = gr.Radio(
                        choices=["Madurai", "Chennai", "Coimbatore", "Thanjavur", "Nilgiris", "Other (Type below)"],
                        label="முக்கிய மாவட்டங்கள் (Select District)",
                        value="Madurai"
                    )
                    weather_custom = gr.Textbox(label="அல்லது உங்கள் ஊரின் பெயரை தட்டச்சு செய்யவும்", placeholder="Trichy")
                    weather_btn = gr.Button("வானிலை அறிக்கை காட்டு", variant="primary")
                with gr.Column(scale=2):
                    weather_output = gr.Markdown("உங்கள் வானிலை அறிக்கை இங்கே தோன்றும்...")
                    
            weather_btn.click(fn=handle_weather, inputs=[weather_radio, weather_custom], outputs=weather_output)

        # TAB 2: Schemes
        with gr.TabItem("📜 அரசாங்க திட்டங்கள் (Schemes)"):
            gr.Markdown("**மானியங்கள் மற்றும் கடன் உதவிகளை தேட முக்கிய வகைகளை தேர்ந்தெடுக்கவும்.**")
            with gr.Row():
                with gr.Column(scale=1):
                    schemes_radio = gr.Radio(
                        choices=["Paddy Subsidy", "Tractor Loan", "Fertilizer", "Irrigation", "Custom Search"],
                        label="திட்ட வகைகள் (Quick Categories)",
                        value="Paddy Subsidy"
                    )
                    schemes_custom = gr.Textbox(label="அல்லது உங்கள் தேடலை தட்டச்சு செய்யவும்", placeholder="PM Kisan")
                    schemes_btn = gr.Button("திட்டங்களை தேடு", variant="primary")
                with gr.Column(scale=2):
                    schemes_output = gr.Markdown("முடிவுகள் இங்கே தோன்றும்...")
                    
            schemes_btn.click(fn=handle_schemes, inputs=[schemes_radio, schemes_custom], outputs=schemes_output)

        # TAB 3: General Chat
        with gr.TabItem("🤖 பொதுவான கேள்விகள் (General Chat)"):
            gr.Markdown("**விவசாயம் தொடர்பான எந்த கேள்வியையும் நீங்கள் இங்கு கேட்கலாம்.**")
            with gr.Row():
                with gr.Column(scale=1):
                    chat_input = gr.Textbox(label="உங்கள் கேள்வி", placeholder="பறவைகளை விரட்ட என்ன செய்வது?", lines=3)
                    chat_btn = gr.Button("சமர்ப்பி (Submit)", variant="primary")
                with gr.Column(scale=2):
                    chat_output = gr.Markdown("பதில்...")
                    
            chat_btn.click(fn=handle_general, inputs=chat_input, outputs=chat_output)
            
        # TAB 4: User Profile (Collaborator Window)
        with gr.TabItem("👤 உழவர் தகவல் (User Profile)"):
            gr.Markdown("### 🔒 Firebase Authentication & Profile (Collaborator API Backend)")
            gr.Markdown("Your Firebase connection and User Document history sits here. *(Note: Secure login processes via the `backend/app.py` Flask APIs. Enter a dummy UID below to test visual connection).*")
            with gr.Row():
                with gr.Column(scale=1):
                    user_uid_box = gr.Textbox(label="User Session UID", placeholder="farmer123")
                    login_btn = gr.Button("Fetch Search History", variant="secondary")
                with gr.Column(scale=2):
                    login_output = gr.Markdown("*User history and authentication profiles will load here from Firestore...*")


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
