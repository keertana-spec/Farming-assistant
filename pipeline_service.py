from utils.translation_service import translate_ta_to_en, translate_en_to_ta
from utils.intent_service import detect_intent
from llm.ollama_client import generate_response_en
from utils.retrieval_service import get_rag_answer
def handle_weather(query):
    import subprocess
    try:
        result=subprocess.run(
            ["python","check_weather.py"],
            input=query+"\n",
            text=True,
            capture_output=True
        )
        return result.stdout.strip()

    except Exception as e:
        return f"Weather error:{str(e)}"
def process_query(user_input: str) -> str:
    """
    Main offline pipeline routing query translation -> intent -> generation -> back-translation.
    """
    if not user_input.strip():
        return "தயவுசெய்து உங்கள் கேள்வியை மீண்டும் கேட்கவும்."
        
    print(f"[PIPELINE Step 1] Translating Tamil to English...")
    english_query = translate_ta_to_en(user_input)
    print(f"Translated query: {english_query}")
    
    print(f"[PIPELINE Step 2 & 3] Detecting intent...")
    intent = detect_intent(english_query)
    print(f"Detected intent: {intent}")
    
    rag_answer=get_rag_answer(english_query)
    if rag_answer:
        print("[PIPELINE] Using datset {RAG}")
        english_response=rag_answer
    elif intent == "weather":
        print("[PIPELINE] Using Weather")
        english_response=handle_weather(english_query)
    elif intent == "scheme":
        print("[PIPELINE] Using Scheme")
        english_response="Contact the nearby agriculture office or use uzhavan app."
    else:
        print("[PIPELINE] Using LLM")
        english_response=generate_response_en(english_query,intent)

    
    print(f"LLM/Base English Response:\n{english_response}")
    
    print(f"[PIPELINE Step 5] Translating English back to Tamil...")
    tamil_response = translate_en_to_ta(english_response)
    
    print(f"[PIPELINE Step 6] Completed Pipeline.")
    return tamil_response