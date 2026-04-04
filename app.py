import sys
import os

# Ensure the project root is in the path so we can import 'services' correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import gradio as gr
from services.ai_bridge import process_user_query
from services.weather_service import get_weather
from services.scheme_service import search_schemes

def main_handler(action_choice, user_input):
    user_input = user_input or ""
    text = user_input.strip()
    
    if not text:
        return "தயவுசெய்து உங்கள் விவரங்களை தட்டச்சு செய்யவும் (Please enter the required details)."
        
    if action_choice == "🌤️ வானிலை சரிபார்ப்பு (Check Weather)":
        try:
            return get_weather(text)
        except Exception as e:
            return f"வானிலை பிழை (Weather Error): {e}"
            
    elif action_choice == "📜 அரசாங்க திட்டங்கள் மற்றும் கடன்கள் (Schemes & Loans)":
        try:
            results = search_schemes(text)
            if not results:
                return "❌ எந்த அதிகாரப்பூர்வ திட்டமும் அல்லது கடனும் கண்டுபிடிக்கப்படவில்லை."
                
            output = f"✅ **{len(results)} முடிவுகள் கிடைத்துள்ளன (Results Found):**\n\n"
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
            return f"திட்ட அமைப்பில் பிழை (Schemes Error): {e}"
            
    else:  # General Chat Fallback
        try:
            return process_user_query(text)
        except Exception as e:
            return f"AI பிழை (AI Error): {e}"


# ---------------------------------------------------------------------------
# Unified Gradio Interface (Single Unified Window)
# ---------------------------------------------------------------------------
with gr.Blocks(title="உள்ளூர் AI விவசாய உதவியாளர்") as demo:
    gr.Markdown("<h1 style='text-align: center; color: darkgreen;'>🌾 உள்ளூர் AI விவசாய உதவியாளர்</h1>")
    gr.Markdown("<h3 style='text-align: center; color: gray;'>வானிலை மற்றும் கடன்களை ஒரே பக்கத்தில் எளிதாகத் தேர்வு செய்யவும்!</h3>")

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 1. நீங்கள் என்ன தேடுகிறீர்கள்? (What are you checking?)")
            action_radio = gr.Radio(
                choices=[
                    "🌤️ வானிலை சரிபார்ப்பு (Check Weather)", 
                    "📜 அரசாங்க திட்டங்கள் மற்றும் கடன்கள் (Schemes & Loans)",
                    "🤖 பொதுவான விவசாயக் கேள்விகள் (General Help)"
                ],
                label="தேர்வு (Select Option)",
                value="🌤️ வானிலை சரிபார்ப்பு (Check Weather)"
            )
            
            gr.Markdown("### 2. விவரங்களை உள்ளிடவும் (Enter Details)")
            user_text = gr.Textbox(
                label="ஊரின் பெயர் அல்லது திட்டத்தின்/கடன் வகை", 
                placeholder="எ.கா. Madurai (அல்லது) Tractor Loan", 
                lines=2
            )
            
            submit_btn = gr.Button("சமர்ப்பி (Submit)", variant="primary")
            
        with gr.Column(scale=2):
            gr.Markdown("### அறிக்கை (Result)")
            output_box = gr.Markdown("உங்கள் அறிக்கை இங்கே தோன்றும் (Your output will load here)...")
            
    submit_btn.click(fn=main_handler, inputs=[action_radio, user_text], outputs=output_box)
    user_text.submit(fn=main_handler, inputs=[action_radio, user_text], outputs=output_box)


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
