# Local AI Farming Assistant 🌾

A minimal, clean, and modular offline AI assistant for farmers, powered by Ollama and Gradio. This assistant understands agricultural queries in Tamil and responds with simple, actionable advice.

It is designed to run entirely offline on low-end systems without heavy backend frameworks, database connections, or authentication.

## Dependencies Needed

1. **Python 3.8+**
2. **Ollama**: Download and install from [ollama.com](https://ollama.com/download)

## Getting Started

### 1. Setup Local LLM with Ollama

First, make sure Ollama is installed and running on your system. Open a new terminal and download your preferred small model. 
`gemma:2b` is highly recommended for low-end hardware as it is only ~1.6GB and blazing fast.

```powershell
ollama run gemma:2b
```

*(Once it says "success" and gives you a prompt, you can type `/bye` to exit. The model is safely stored locally.)*

### 2. Install Project Requirements

Navigate to this folder (`farm-ai-assistant`) in your terminal and install Gradio:

```powershell
pip install -r requirements.txt
```

### 3. Run the App

Start the Gradio web server:

```powershell
python app.py
```

Click the local URL (usually `http://127.0.0.1:7860`) that prints in your terminal to open the UI in your web browser.

## Test Inputs in Tamil

Copy-paste these into your Local Farming Assistant:

- **Pests:** "என் தக்காளி செடியில் வெள்ளை பூச்சி இருக்கு, என்ன செய்வது?" 
  *(There are white bugs on my tomato plant, what to do?)*
- **Nutrients:** "என் நெல் பயிர் மஞ்சள் ஆகுது" 
  *(My paddy crop is turning yellow)*
- **General advice:** "வாழை மரத்திற்கு என்ன உரம் போடலாம்?" 
  *(What fertilizer can I apply to the banana tree?)*

## Architecture

- `/app.py`: Entrypoint. Holds the minimal Gradio UI.
- `/llm/ollama_client.py`: Local REST connection to Ollama's `generate` API endpoint.
- `/prompts/system_prompt.txt`: Hardcoded simple instructions prioritizing short, farmer-friendly terminology.
- `/utils/tamil_text.py`: Helpers for input text cleansing.
