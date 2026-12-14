from __future__ import annotations
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

def ask_for_file() -> Path:
    """Selector gráfico si está disponible; si no, pide la ruta por consola."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askopenfilename(
            title="Selecciona el archivo de resultados (.json)",
            filetypes=[("JSON", "*.json"), ("Todos", "*.*")])
        root.destroy()
        if chosen:
            return Path(chosen)
    except Exception:
        pass
    raw = input("Ruta del archivo .json de resultados: ").strip().strip('"').strip("'")
    return Path(raw)

def load_data(path):
    return json.loads(path.read_text(encoding="utf-8"))

TRANSLATION = {
    "M" : "move",
    "S0" : "shield_set",
    "S1" : "shield_set",
    "S" : "shield_toggle",
    "C" : "rotate_cw",
    "A" : "rotate_ccw",
    "B" : "shoot",
    None : "invalid"
}
def analyze_based_on_model(data):
    models = {}
    for result in data:
        model_name = result["model"]
        if model_name not in models.keys():
            models[model_name] = {"matches" : 0, "total" : 0}
        models[model_name]["total"] += 1
        models[model_name]["matches"] += int(result["is_match"])
    return models
        
def analyze_based_on_valid(data):
    results = {}
    for result in data:
        model_name = result["model"]
        mode = result["mode"]
        expected_type = result["expected"]["kind"] != "invalid" if mode == "unstructured" else not result["expected"]["error"]
        if (model_name, expected_type) not in results:
            results[(model_name, expected_type)] = {"matches" : 0, "total" : 0}
        results[(model_name, expected_type)]["total"] += 1
        results[(model_name, expected_type)]["matches"] += int(result["is_match"])
    return results

def analyze_based_on_type(data):
    results = {}
    for result in data:
        model_name = result["model"]
        mode = result["mode"]
        expected_valid = result["expected"]["kind"] if mode == "unstructured" else TRANSLATION[result["expected"]["action"]]
        if (model_name, expected_valid) not in results:
            results[(model_name, expected_valid)] = {"matches" : 0, "total" : 0}
        results[(model_name, expected_valid)]["total"] += 1
        results[(model_name, expected_valid)]["matches"] += int(result["is_match"])
    return results

def analyze_time_statistics(data):
    models = {}
    for res in data:
        model_name = res["model"]
        if model_name not in models:
            models[model_name] = {"mean" : 0, "std" : 1, "times" : []}
        models[model_name]["times"].append(res["elapsed_time_ms"]/1000)
    for model in models:
        models[model]["mean"] = statistics.mean(models[model]["times"])
        models[model]["std"] = statistics.stdev(models[model]["times"])
    return models

def main():
    data = load_data(ask_for_file())
    models_times = analyze_time_statistics(data) # All prompts TODO: evaluate per model
    model_res = analyze_based_on_model(data) # Results discriminating only based on model
    valid_res = analyze_based_on_valid(data) # Results discriminating based on expected valid value
    type_res = analyze_based_on_type(data) # Results discriminating based on action type

    print("TIME PER PROMPT")
    for model in models_times:
        print(f"{model}: ({models_times[model]["mean"]:.2f} ± {models_times[model]["std"]:.2f})s")
    
    # Valid expected outcomes (true positives) are much more valuable than false negatives 
    print("\nEXPECTED VALID PROMPTS")
    for key in valid_res:
        if key[1] == True: print(f"{key[0]}: {100*valid_res[key]["matches"] / valid_res[key]["total"]:.2f}%")

if __name__ == "__main__":
    main()