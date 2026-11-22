import sys
import json
import logging
from enum import Enum
from urllib.parse import urlsplit
from pathlib import Path

import requests
from pydantic import BaseModel

# Disables warning logs
logging.getLogger("urllib3").setLevel(logging.WARNING)

CURRENT_DIR = Path(__file__).resolve().parent
BASE_DIR = CURRENT_DIR.parents[2]
SRC_DIR = BASE_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Kivy (from app_config) changes default logging
_orig_stderr = sys.stderr
_orig_excepthook = sys.excepthook

from configs.app_config import config # type: ignore[import-not-found]

# Restore original logging (pre-Kivy)
sys.stderr = _orig_stderr
sys.excepthook = _orig_excepthook

class Action(Enum):
    """ Enumeration of all valid actions with their parser name """
    ROTATE_CLOCKWISE = "C"
    ROTATE_ANTICLOCKWISE = "A"
    MOVE = "M"
    SHIELD_UP = "S1"
    SHIELD_DOWN = "S0"
    SHIELD_TOGGLE = "S"
    BULLET = "B"

class Response(BaseModel):
    """ Class to create JSON format to get response """
    action : Action
    value : float | None
    error : bool
KEYS = list(Response.model_fields.keys())

def match(response, expected):
    if "error" in KEYS:
        if response.get("error") != expected.get("error"):
            return False
        elif response.get("error") is True:
            return True
    for key in KEYS:
        if response.get(key) != expected.get(key):
            return False
    return True

def send_prompt(model, prompt, host, system_directive="", response_format: dict | None = None, timeout=60.0):
    if response_format is None:
        response_format = Response.model_json_schema()
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_directive},
                    {"role": "user", "content": prompt}],
        "stream": False,
        "format": response_format,
        "options": {"temperature": 0}, # Ensure reproducibility
        }
    model_response = requests.post(f"{host}/api/chat", json=payload, timeout=timeout)
    model_response.raise_for_status()
    return model_response

def main():
    ITERATIONS = 2

    # Get URL from BatLLM' config file
    url = config.get("llm", "url").strip()
    port = str(config.get("llm", "port") or "").strip()
    parsed = urlsplit(url if "://" in url else f"http://{url}")
    scheme = parsed.scheme or "http"
    hostname = parsed.hostname or "localhost"
    final_port = parsed.port or port
    host = f"{scheme}://{hostname}:{final_port}" if final_port else f"{scheme}://{hostname}"

    # Lists available Ollama models
    models = requests.get(f"{host}/api/tags", timeout=10.0)
    models.raise_for_status()
    models_list = [model["name"] for model in models.json().get("models", [])]

    model = models_list[0] # TODO: iterate with multiple models
    
    # Get prompts
    system_directive = (SRC_DIR / "assets/system_instructions/augmented_independent_1.txt").read_text(encoding="utf-8")
    prompts = json.loads((CURRENT_DIR / "prompt_bank.json").read_text(encoding="utf-8"))

    for prompt_num, prompt in enumerate(prompts):
        print(f"\nPrompt n°{prompt_num}: '{prompt.get('prompt')}'")
        for iteration in range(ITERATIONS):
            model_response = send_prompt(model=model, prompt=prompt.get("prompt"), host=host, system_directive=system_directive)
            expected_content = prompt.get("expected")
            response_content = json.loads(model_response.json()["message"]["content"])
            correct_response = match(response_content, expected_content)
            print(f"{correct_response}")
            if not correct_response:
                print(f"\tresponse: {response_content}\n\texpected: {expected_content}\n")

if __name__ == "__main__":
    main()