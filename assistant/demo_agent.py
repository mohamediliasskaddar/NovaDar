"""Lot 7 — Démonstration de l'agent : 2 questions de référence, trace complète journalisée.

Usage : python -m assistant.demo_agent [> captures/agent_trace.txt]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from assistant.agent import executer  # noqa: E402

QUESTIONS = [
    ("Pourquoi le taux de retour a-t-il augmenté en 2025 ?", "direction_generale"),
    ("Montre-moi la livraison à temps par transporteur dans le Sud depuis 2025", "resp_logistique"),
]


def main():
    traces = []
    for question, role in QUESTIONS:
        ex = executer(question, role=role)
        traces.append(ex)
        print(f"\n=== [{role}] {question}")
        print("statut:", ex["statut"], "| interprétation:", ex.get("provider_interpretation"),
              "| synthèse:", ex.get("provider_synthese"))
        print("graphique:", ex.get("graphique", {}).get("type"), "-", ex.get("graphique", {}).get("titre"))
        print("contrôle:", ex.get("controle"))
        print(ex.get("synthese", "")[:1800])
    os.makedirs("captures", exist_ok=True)
    with open("captures/agent_trace.json", "w", encoding="utf-8") as f:
        json.dump(traces, f, indent=2, ensure_ascii=False, default=str)
    print("\nTraces complètes : captures/agent_trace.json (+ audit.journal_agent en base)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
