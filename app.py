import gradio as gr
from pipeline_service import process_query
from utils.tamil_text import clean_tamil_text
from utils.retrieval_service import get_rag_answer
from firebase_service import save_chat, get_recent_queries
from utils.suggestions import get_suggestions
import whisper
model = whisper.load_model("base")
def speech_to_text(audio_path):
    try:
        print("Transcribing:", audio_path)
        result = model.transcribe(audio_path)
        print("Result:", result)
        return result["text"]
    except Exception as e:
        print("Speech error:", e)
        return "குரல் புரியவில்லை. தயவுசெய்து மீண்டும் முயற்சிக்கவும்."
def chat_interface(user_message, audio_input):

    # 🎤 Voice input handling
    print("Audio input:", audio_input)   # 🔥 DEBUG

    if audio_input:
        print("Processing voice...")
        user_message = speech_to_text(audio_input)

    print("Final user message:", user_message)

    cleaned_message = clean_tamil_text(user_message)
    if not cleaned_message:
        return "தயவுசெய்து உங்கள் கேள்வியை பதிவு செய்யவும்."
    
    # 🔍 RAG
    rag_answer = get_rag_answer(user_message)
    
    if rag_answer:
        response = rag_answer
        intent = "rag"
    else:
        response = process_query(cleaned_message)
        intent = "llm"
    
    # 💾 Save to Firebase
    save_chat(user_message, response, intent)

    # 🔁 Recent Queries
    recent = get_recent_queries()
    if recent:
        response += "\n\n🔁 சமீபத்திய கேள்விகள்:\n"
        for q in recent:
            response += f"- {q}\n"

    # 💡 Suggestions
    suggestions = get_suggestions(user_message)
    if suggestions:
        response += "\n\n💡 இதையும் கேளுங்கள்:\n"
        for s in suggestions:
            response += f"- {s}\n"
    
    return response

# Minimal Gradio UI Configuration
with gr.Blocks(title="Local AI Farming Assistant") as demo:
    gr.Markdown("# 🌾 உள்ளூர் விவசாய AI உதவியாளர்")
    gr.Markdown("உங்கள் விவசாய கேள்விகளை தமிழில் கேட்கவும். உழவர்களுக்கு எளிமையான பதிலை தரும். *முழுக்க முழுக்க இணைய தொடர்பின்றி (Offline) இயங்கக்கூடியது.*")
    
    with gr.Row():
        user_input = gr.Textbox(
            label="உங்கள் கேள்வி (Type)", 
            placeholder="எ.கா: என் நெல் பயிர் மஞ்சள் ஆகுது...", 
            lines=2
        )

        audio_input = gr.Audio(
            sources=["microphone"],
            type="filepath",
            format="wav",   # 🔥 ADD THIS LINE
            label="🎤 பேசுங்கள் (Speak)"
        )
    
    submit_btn = gr.Button("கேள் (Ask)", variant="primary")
    
    with gr.Row():
        output_display = gr.Textbox(
            label="பதில் (Answer)", 
            lines=4, 
            interactive=False
        )
        
    # Trigger generation on button click
    submit_btn.click(
    fn=chat_interface,
    inputs=[user_input, audio_input],
    outputs=output_display
    )

if __name__ == "__main__":
    # Launch on localhost
    print("Starting Local AI Farming Assistant...")
    demo.launch(server_name="127.0.0.1", server_port=7860)
