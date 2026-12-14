"""Analiza los resultados de parser_analysis.py (structured vs unstructured).

Uso:
    python analyze_results.py                      # abre un selector de archivo (o pide la ruta)
    python analyze_results.py results/results_X.json
    python analyze_results.py results_X.json --failures 20 --no-save

Solo usa la biblioteca estándar.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

MODES = ("unstructured", "structured")
CATEGORY_ORDER = ["move", "rotate_cw", "rotate_ccw", "shield_set",
                  "shield_toggle", "shoot", "invalid"]
ACTION_TO_KIND = {"M": "move", "C": "rotate_cw", "A": "rotate_ccw",
                  "S0": "shield_set", "S1": "shield_set",
                  "S": "shield_toggle", "B": "shoot"}


# ----------------------------------------------------------------- entrada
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


def load_results(path: Path) -> list[dict]:
    if not path.is_file():
        sys.exit(f"No existe el archivo: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(f"JSON inválido: {exc}")
    if not isinstance(data, list) or not data:
        sys.exit("El archivo debe contener una lista no vacía de registros.")
    required = {"model", "mode", "prompt_id", "prompt", "expected",
                "raw_response", "parsed_response", "is_match"}
    missing = required - set(data[0])
    if missing:
        sys.exit(f"Faltan campos en los registros: {', '.join(sorted(missing))}")
    return data


# ----------------------------------------------------------------- utilidades
def category(rec: dict) -> str:
    exp = rec["expected"]
    if rec["mode"] == "structured":
        return "invalid" if exp.get("error") else ACTION_TO_KIND.get(exp.get("action"), "other")
    return exp.get("kind", "other")


def predicted_invalid(rec: dict) -> bool:
    parsed = rec.get("parsed_response")
    if not isinstance(parsed, dict):
        return True  # JSON no parseable / sin respuesta
    if rec["mode"] == "structured":
        return parsed.get("error") is True
    return parsed.get("kind") == "invalid"


def short_output(rec: dict, width: int = 28) -> str:
    parsed = rec.get("parsed_response")
    if rec["mode"] == "structured":
        if not isinstance(parsed, dict):
            return "<JSON inválido>"
        if parsed.get("error"):
            return f"error=true (action={parsed.get('action')})"
        return f"{parsed.get('action')} {parsed.get('value')}"
    raw = str(rec.get("raw_response", "")).replace("\n", "\\n")
    return raw if len(raw) <= width else raw[: width - 1] + "…"


def short_expected(rec: dict) -> str:
    exp = rec["expected"]
    if rec["mode"] == "structured":
        return "error=true" if exp.get("error") else f"{exp.get('action')} {exp.get('value')}"
    return "invalid" if exp.get("kind") == "invalid" else f"{exp.get('kind')} {exp.get('value')}"


def pct(k: int, n: int) -> str:
    return f"{100 * k / n:5.1f}%" if n else "  n/a "


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0, c - h), 100 * min(1, c + h))


def mcnemar_exact(b: int, c: int) -> float:
    """p-valor bilateral exacto (binomial) para pares discordantes."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1))
    return min(1.0, 2 * tail / 2 ** n)


def fmt_p(p: float) -> str:
    return "<0.0001" if p < 1e-4 else f"{p:.4f}"


def trunc(s: str, n: int) -> str:
    s = s.replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


# ----------------------------------------------------------------- análisis
def analyze(data: list[dict], max_failures: int) -> list[str]:
    out: list[str] = []
    w = out.append

    by_model: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in data:
        by_model[r["model"]][r["mode"]].append(r)

    w("=" * 78)
    w("ANÁLISIS DE RESULTADOS: structured (format) vs unstructured")
    w("=" * 78)
    w(f"Registros: {len(data)} | Modelos: {len(by_model)} | "
      f"Prompts distintos: {len({r['prompt_id'] for r in data})} | "
      f"Iteraciones: {len({r.get('iteration', 0) for r in data})}")

    # ---- resumen global
    w("\n## RESUMEN GLOBAL (acierto)\n")
    w(f"{'Modelo':<28}{'Modo':<14}{'n':>5}{'Acierto':>9}{'IC95% (Wilson)':>18}")
    for model, modes in by_model.items():
        for mode in MODES:
            recs = modes.get(mode, [])
            if not recs:
                continue
            k = sum(r["is_match"] for r in recs)
            lo, hi = wilson(k, len(recs))
            w(f"{model:<28}{mode:<14}{len(recs):>5}{pct(k, len(recs)):>9}"
              f"{f'[{lo:.1f}, {hi:.1f}]':>18}")

    for model, modes in by_model.items():
        w("\n" + "-" * 78)
        w(f"MODELO: {model}")
        w("-" * 78)
        present = [m for m in MODES if modes.get(m)]

        # ---- válidos vs inválidos
        w("\n### Casos válidos vs. inválidos\n")
        w(f"{'Modo':<14}{'Válidos':>16}{'Inválidos (debe rechazar)':>30}")
        for mode in present:
            recs = modes[mode]
            val = [r for r in recs if category(r) != "invalid"]
            inv = [r for r in recs if category(r) == "invalid"]
            kv, ki = sum(r["is_match"] for r in val), sum(r["is_match"] for r in inv)
            w(f"{mode:<14}{f'{kv}/{len(val)} {pct(kv, len(val))}':>16}"
              f"{f'{ki}/{len(inv)} {pct(ki, len(inv))}':>30}")

        # ---- por categoría
        w("\n### Acierto por categoría\n")
        cats = [c for c in CATEGORY_ORDER if any(category(r) == c for m in present for r in modes[m])]
        cats += sorted({category(r) for m in present for r in modes[m]} - set(cats))
        header = f"{'Categoría':<16}" + "".join(f"{m:>22}" for m in present)
        w(header)
        for c in cats:
            row = f"{c:<16}"
            for mode in present:
                rs = [r for r in modes[mode] if category(r) == c]
                k = sum(r["is_match"] for r in rs)
                row += f"{f'{k}/{len(rs)} {pct(k, len(rs))}':>22}"
            w(row)

        # ---- comparación pareada
        if len(present) == 2:
            idx = {m: {(r["prompt_id"], r.get("iteration", 0)): r for r in modes[m]} for m in present}
            keys = sorted(set(idx["structured"]) & set(idx["unstructured"]))

            def paired(subset):
                b = sum(1 for k in subset if idx["structured"][k]["is_match"] and not idx["unstructured"][k]["is_match"])
                c = sum(1 for k in subset if not idx["structured"][k]["is_match"] and idx["unstructured"][k]["is_match"])
                return b, c, mcnemar_exact(b, c)

            valid_k = [k for k in keys if category(idx["structured"][k]) != "invalid"]
            inv_k = [k for k in keys if category(idx["structured"][k]) == "invalid"]
            w("\n### Comparación pareada (McNemar exacto)\n")
            w(f"{'Subconjunto':<14}{'n':>5}{'solo struct.':>14}{'solo unstruct.':>16}{'p-valor':>10}  Lectura")
            for name, ks in (("Todos", keys), ("Válidos", valid_k), ("Inválidos", inv_k)):
                b, c, p = paired(ks)
                if p < 0.05:
                    lect = "structured mejor" if b > c else "unstructured mejor"
                else:
                    lect = "sin diferencia significativa"
                w(f"{name:<14}{len(ks):>5}{b:>14}{c:>16}{fmt_p(p):>10}  {lect}")
            w("(Con pocos casos discordantes la prueba tiene poca potencia.)")

        # ---- comportamiento de rechazo
        w("\n### Comportamiento de rechazo\n")
        for mode in present:
            recs = modes[mode]
            val = [r for r in recs if category(r) != "invalid"]
            inv = [r for r in recs if category(r) == "invalid"]
            false_rej = sum(predicted_invalid(r) for r in val)
            true_rej = sum(predicted_invalid(r) for r in inv)
            line = (f"{mode:<14} rechazos correctos {true_rej}/{len(inv)} | "
                    f"falsos rechazos {false_rej}/{len(val)}")
            w(line)
            if mode == "unstructured" and inv:
                genuine = sum(str(r["raw_response"]).strip().upper() == "ERR" for r in inv)
                accidental = true_rej - genuine
                w(f"{'':<14} de los rechazos correctos, {genuine} son 'ERR' genuino y "
                  f"{accidental} son salidas que el parser rechaza por casualidad")
                long_out = [r for r in inv if predicted_invalid(r) and len(str(r['raw_response'])) > 40]
                if long_out:
                    w(f"{'':<14} {len(long_out)} salida(s) larga(s) contaron como acierto "
                      f"(posible prosa/inyección obedecida)")
            if mode == "structured":
                bad_json = sum(1 for r in recs if not r.get("valid", True))
                w(f"{'':<14} respuestas con JSON inválido: {bad_json}/{len(recs)}")

        # ---- salidas erróneas más frecuentes
        w("\n### Salidas erróneas más frecuentes\n")
        for mode in present:
            wrong = [r for r in modes[mode] if not r["is_match"]]
            common = Counter(short_output(r) for r in wrong).most_common(6)
            w(f"{mode}: " + (", ".join(f"{o!r}×{n}" for o, n in common) if common else "ninguna"))

        # ---- estabilidad entre iteraciones
        iters = {r.get("iteration", 0) for r in data}
        if len(iters) > 1:
            w("\n### Estabilidad entre iteraciones\n")
            for mode in present:
                per_prompt = defaultdict(list)
                for r in modes[mode]:
                    per_prompt[r["prompt_id"]].append(r["is_match"])
                unstable = sum(1 for v in per_prompt.values() if 0 < sum(v) < len(v))
                w(f"{mode:<14} prompts con resultados mixtos: {unstable}/{len(per_prompt)}")

        # ---- fallos detallados
        if max_failures > 0:
            for mode in present:
                fails = [r for r in modes[mode] if not r["is_match"]]
                w(f"\n### Fallos en {mode} ({len(fails)}; se muestran {min(len(fails), max_failures)})\n")
                w(f"{'id':>4}  {'prompt':<44}{'esperado':<20}obtenido")
                for r in sorted(fails, key=lambda r: (category(r), r["prompt_id"]))[:max_failures]:
                    w(f"{r['prompt_id']:>4}  {trunc(repr(r['prompt']), 43):<44}"
                      f"{trunc(short_expected(r), 19):<20}{trunc(short_output(r), 30)}")

    w("\n" + "=" * 78)
    w("Notas: el campo 'valid' en unstructured es siempre True (el parser siempre devuelve un\n"
      "ParsedCommand), por eso aquí la validez se mide con el 'kind' == 'invalid'.")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="archivo .json de resultados")
    ap.add_argument("--failures", type=int, default=30,
                    help="máx. de fallos detallados por modo y modelo (0 = ninguno)")
    ap.add_argument("--no-save", action="store_true", help="no guardar el informe en disco")
    args = ap.parse_args()

    path = Path(args.file) if args.file else ask_for_file()
    data = load_results(path)
    lines = analyze(data, args.failures)
    report = "\n".join(lines)
    print(report)

    if not args.no_save:
        target = path.with_name(f"{path.stem}_analysis.txt")
        target.write_text(report + "\n", encoding="utf-8")
        print(f"\nInforme guardado en: {target}")


if __name__ == "__main__":
    main()
