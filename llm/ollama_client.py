import json
import urllib.request
import urllib.error
import os

OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gemma:2b" # Or use "mistral" if preferred

def get_system_prompt():
    """Reads system prompt from the file."""
    # Ensure current directory is relative to the project root
    prompt_path = os.path.join(os.path.dirname(__file__), "..", "prompts", "system_prompt_en.txt")
    try:
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        print(f"Warning: Could not read system prompt file: {e}")
        return "You are a simple farming assistant responding in Tamil."

def generate_response_en(user_input: str, intent: str) -> str:
    """
    Calls the local Ollama API to generate a response entirely in English.
    """
    system_prompt = get_system_prompt()
    
    # Pass the inputs properly
    prompt = f"User category: {intent}\nUser question: {user_input}"
    
    data = {
        "model": MODEL_NAME,
        "system": system_prompt,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,  # Critical to prevent hallucination in small models
            "top_p": 0.9
        }
    }
    
    req = urllib.request.Request(
        OLLAMA_API_URL,
        data=json.dumps(data).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            ans = result.get("response", "Sorry, I couldn't get a response. Error in generation.")
            
            # Clean and Ensure output max 5 lines
            lines = [line.strip() for line in ans.strip().split('\n') if line.strip()]
            
            clean_lines = []
            for line in lines:
                # Remove common prefixes small models hallucinate
                upper_line = line.upper()
                if upper_line.startswith("AI:"):
                    line = line[3:].strip()
                elif upper_line.startswith("ASSISTANT:"):
                    line = line[10:].strip()
                
                if line:
                    clean_lines.append(line)
                    
            return '\n'.join(clean_lines[:5])
    except urllib.error.URLError as e:
        return f"Could not connect to Ollama. Make sure the server is running locally.\n(Error: {str(e)})"
    except Exception as e:
        return f"Unexpected Error: {str(e)}"
