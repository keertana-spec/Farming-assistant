import os
import warnings
import logging

# Set env vars to hide HF warnings and progress bars
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
logging.getLogger("transformers").setLevel(logging.ERROR)

# Suppress warnings for cleaner console
warnings.filterwarnings("ignore")

try:
    from transformers import MarianMTModel, MarianTokenizer
    
    print("Loading Local Translation Models... (First run may download models)")
    
    # TA -> EN
    TA_EN_MODEL = "Helsinki-NLP/opus-mt-mul-en"
    tokenizer_ta_en = MarianTokenizer.from_pretrained(TA_EN_MODEL)
    model_ta_en = MarianMTModel.from_pretrained(TA_EN_MODEL)
    
    # EN -> TA
    EN_TA_MODEL = "Helsinki-NLP/opus-mt-en-mul"
    tokenizer_en_ta = MarianTokenizer.from_pretrained(EN_TA_MODEL)
    model_en_ta = MarianMTModel.from_pretrained(EN_TA_MODEL)
    
except Exception as e:
    print(f"Warning: Failed to load huggingface transformers. Run 'pip install -r requirements.txt'")
    print(e)
    tokenizer_ta_en, model_ta_en = None, None
    tokenizer_en_ta, model_en_ta = None, None

def translate_ta_to_en(text: str) -> str:
    if not model_ta_en or not tokenizer_ta_en:
        return text
    
    try:
        inputs = tokenizer_ta_en(text, return_tensors="pt", padding=True, truncation=True)
        translated = model_ta_en.generate(**inputs, max_length=128)
        return tokenizer_ta_en.decode(translated[0], skip_special_tokens=True)
    except Exception as e:
        print(f"Translation Error (TA->EN): {e}")
        return text

def translate_en_to_ta(text: str) -> str:
    if not model_en_ta or not tokenizer_en_ta:
        return text
        
    try:
        # Translate line by line to preserve list formatting the LLM generated
        lines = text.split('\n')
        translated_lines = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Remove markdown symbols that cause the MarianMT model to clip sentences
            clean_line = line.replace('*', '').replace('#', '').strip()
            inputs = tokenizer_en_ta(f">>tam<< {clean_line}", return_tensors="pt", padding=True, truncation=True)
            translated = model_en_ta.generate(**inputs, max_length=128)
            translated_lines.append(tokenizer_en_ta.decode(translated[0], skip_special_tokens=True))
        
        return '\n'.join(translated_lines)
    except Exception as e:
        print(f"Translation Error (EN->TA): {e}")
        return text
