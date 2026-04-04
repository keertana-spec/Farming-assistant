"""
Local AI Farming Assistant - Gradio UI
ui/app.py
"""

import sys
import os

# Ensure project root is on the path so service imports work
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import gradio as gr
from services.ai_bridge import process_user_query


def handle_submit(user_input: str) -> str:
    """Handle the Submit button click: call AI bridge and return response."""
    if not user_input or not user_input.strip():
        return "தயவுசெய்து உங்கள் கேள்வியை உள்ளிடவும்."  # Please enter your question
    return process_user_query(user_input)


# ---------------------------------------------------------------------------
# Gradio Interface
# ---------------------------------------------------------------------------
with gr.Blocks(title="உள்ளூர் AI விவசாய உதவியாளர்") as demo:
    gr.Markdown("## 🌾 உள்ளூர் AI விவசாய உதவியாளர்")
    gr.Markdown("உங்கள் கேள்வியை தமிழில் தட்டச்சு செய்து **சமர்ப்பி** பொத்தானை அழுத்தவும்.")

    with gr.Row():
        with gr.Column():
            input_box = gr.Textbox(
                label="உங்கள் கேள்வி (Tamil)",
                placeholder="எ.கா. நெல் பயிருக்கு என்ன உரம் கொடுக்கணும்?",
                lines=3,
                interactive=True,
                elem_id="user_input",
            )
            submit_btn = gr.Button("சமர்ப்பி", variant="primary", elem_id="submit_btn")

        with gr.Column():
            output_box = gr.Textbox(
                label="பதில்",
                lines=5,
                interactive=False,
                elem_id="response_output",
            )

    submit_btn.click(
        fn=handle_submit,
        inputs=input_box,
        outputs=output_box,
    )

    # Also allow pressing Enter inside the textbox to submit
    input_box.submit(
        fn=handle_submit,
        inputs=input_box,
        outputs=output_box,
    )


if __name__ == "__main__":
    demo.launch()
