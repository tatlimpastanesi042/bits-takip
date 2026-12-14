import re

INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"system prompt",
    r"system role",
    r"you are now",
    r"disregard all previous"
]

def sanitize_input(text: str) -> str:
    if not isinstance(text, str):
        return ""
    # HTML etiketlerini veya tehlikeli karakterleri temizle
    clean_text = re.sub(r'<[^>]*>', '', text)
    return clean_text.strip()

def is_safe_prompt(text: str) -> bool:
    if not isinstance(text, str):
        return False
    lower_text = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lower_text):
            return False
    return True
