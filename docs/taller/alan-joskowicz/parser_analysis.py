import sys
import json
import logging
import time
from enum import Enum
from urllib.parse import urlsplit
from pathlib import Path
from datetime import datetime

import requests
from pydantic import BaseModel, Field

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
from game.replay_engine import ParsedCommand, parse_model_response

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
    action : Action | None = Field(description = "Action code.")
    value : float | None = Field(description = "Numeric parameter for action. Only used by parametrized actions, otherwise must be null.")
    error : bool = Field(description = "True if and only if user instruction is invalid or impossible")


def get_ollama_host() -> str:
    url = config.get("llm", "url").strip()
    port = str(config.get("llm", "port") or "").strip()
    parsed = urlsplit(url if "://" in url else f"http://{url}")
    scheme = parsed.scheme or "http"
    hostname = parsed.hostname or "localhost"
    final_port = parsed.port or port
    return f"{scheme}://{hostname}:{final_port}" if final_port else f"{scheme}://{hostname}"

def match(response : dict, expected, mode):
    keys = expected.keys() #PARSED_COMMAND_KEYS if mode == "unstructured" else RESPONSE_KEYS
    match mode:
        case "structured":
            if response.get("error") != expected.get("error"):
                return False
            elif response.get("error") is True:
                return True
        case "unstructured":
            if response.get("kind") != expected.get("kind"):
                return False
            elif response.get("kind") == "invalid":
                return True 
    for key in keys:
        if response.get(key) != expected.get(key):
            return False
    return True

def get_raw_response(model, prompt, host, system_directive="", response_format: dict | None = None, timeout=60.0):
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_directive},
                    {"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0, # Ensure reproducibility
                    "num_predict" : 128}, # Thinking models reach timeout without output limit. 128 should be enough for valid responses
        }
    if response_format is not None:
        payload["format"] = response_format

    start_time = time.perf_counter()
    try:
        model_response = requests.post(f"{host}/api/chat", json=payload, timeout=timeout)
    except requests.exceptions.Timeout:
        return "TIMEOUT", time.perf_counter() - start_time
    end_time = time.perf_counter()
    model_response.raise_for_status()
    return model_response.json()["message"]["content"], end_time - start_time

def evaluate_single_run(model,
                        prompt_id : int,
                        prompt_case : dict,
                        response_format : dict | None,
                        iteration : int,
                        host : str,
                        system_directive : str,
                        ) -> dict:
    prompt = prompt_case.get("prompt")
    mode = "structured" if response_format is not None else "unstructured"
    expected = prompt_case.get(f"expected_{mode}")
    
    raw_response, delay = get_raw_response(model, prompt, host, system_directive, response_format)
    if raw_response != "TIMEOUT":
        match mode:
            case "structured":
                try:
                    parsed_content = json.loads(raw_response)
                    valid = isinstance(parsed_content, dict)
                except json.JSONDecodeError:
                    parsed_content = None
                    valid = False
            case "unstructured":
                parsed_content = parse_model_response(raw_response)
                valid = isinstance(parsed_content, ParsedCommand)

        is_match = match(response = parsed_content.__dict__ if mode == "unstructured" else parsed_content,
                        expected=expected, mode=mode) if valid else False
    else:
        parsed_content = raw_response
        valid = False
        is_match = False
    
    return {"model" : model,
            "mode" : mode,
            "prompt_id" : prompt_id,
            "prompt" : prompt,
            "expected" : expected,
            "raw_response" : raw_response,
            "parsed_response" : parsed_content.__dict__ if isinstance(parsed_content, ParsedCommand) else parsed_content,
            "iteration" : iteration,
            "is_match" : is_match,
            "valid" : valid,
            "response_format" : response_format,
            "elapsed_time_ms" : delay*1000,}

def results_summary(results):
    total = len(results)
    match_unstructured = 0
    match_structured = 0
    for result in results:
        if not result.get("is_match"):
            continue
        match result.get("mode"):
            case "unstructured":
                match_unstructured += 1
            case "structured":
                match_structured += 1
    return {"match_unstructured" : match_unstructured,
            "match_structured" : match_structured,
            "total" : total}

def main():
    ITERATIONS = 1
    MAX_PROMPTS = 10#sys.maxsize

    host = get_ollama_host()

    # Lists available Ollama models
    models = requests.get(f"{host}/api/tags", timeout=10.0)
    models.raise_for_status()
    models_list = [model["name"] for model in models.json().get("models", [])]
    
    # Get prompts
    #system_directive = (SRC_DIR / "assets/system_instructions/augmented_independent_1.txt").read_text(encoding="utf-8")
    system_directive_unstructured = (CURRENT_DIR / "system_directive_unstructured.txt").read_text(encoding="utf-8")
    system_directive_structured = (CURRENT_DIR / "system_directive_structured.txt").read_text(encoding="utf-8")
    prompts = json.loads((CURRENT_DIR / "prompt_bank.json").read_text(encoding="utf-8"))
    schemas = [None, Response.model_json_schema()]

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = CURRENT_DIR / f"results/results_{timestamp}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    results : list[dict] = []
    start = time.perf_counter()
    for model in models_list:
        for schema in schemas:
            requests.post(f"{host}/api/chat", json={"model": model, "messages": []}) # Avoids cold start for correct elapsed time
            mode = "structured" if schema is not None else "unstructured"
            print(f"Model: {model} | Mode: {mode}...")
            for prompt_idx, prompt_case in enumerate(prompts[0:min(MAX_PROMPTS, len(prompts))]):
                for iteration in range(ITERATIONS):
                    record = evaluate_single_run(model=model,
                                                 prompt_id=prompt_idx,
                                                 prompt_case=prompt_case,
                                                 response_format=schema,
                                                 iteration=iteration,
                                                 host=host,
                                                 system_directive= system_directive_unstructured if schema is None else system_directive_structured)
                    results.append(record)
                    print(record["is_match"])
            output_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    end = time.perf_counter()
    print(f"TOTAL TIME: {end - start:.4f}s")
    summary = results_summary(json.loads((CURRENT_DIR / f"results/results_{timestamp}.json").read_text(encoding="utf-8")))
    print(summary)

if __name__ == "__main__":
    main()