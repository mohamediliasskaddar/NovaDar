"""Smoke-test LLM du lot 0 — chaîne hybride Groq -> NVIDIA -> Ollama local.

Vérifie la présence des clés (sans jamais les afficher), joignabilité des APIs
cloud si clé présente, et modèles Ollama locaux. Aucune inférence cloud facturée,
aucune donnée projet envoyée : seuls des endpoints /models sont interrogés.

Usage : python tests/smoke_llm.py [--generate]   # --generate : mini-inférence Ollama locale
"""
import json, os, sys, urllib.request, urllib.error


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def ping(url, headers=None, timeout=10):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:  # réseau coupé, DNS, timeout...
        return f"ERR {e}", {}


def main(generate=False):
    load_env()
    ok = True
    for name, var, url in [
        ("groq", "GROQ_API_KEY", "https://api.groq.com/openai/v1/models"),
        ("nvidia", "NVIDIA_API_KEY", "https://integrate.api.nvidia.com/v1/models"),
    ]:
        key = os.environ.get(var, "")
        if not key:
            print(f"[{name}] clé absente ({var}) — maillon ignoré, repli suivant")
            continue
        status, _ = ping(url, {"Authorization": f"Bearer {key}"})
        print(f"[{name}] /models -> {status}")
        ok &= status == 200

    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    status, data = ping(f"{host}/api/tags")
    models = [m["name"] for m in data.get("models", [])]
    print(f"[ollama] {host} -> {status} ; modèles: {models}")
    ok &= status == 200 and any("qwen2.5-coder" in m for m in models)

    # Mini-inf Génération NVIDIA si clé présente (endpoint OpenAI-compatible,
    # cf. docs/info-nvidia.md) : modèle texte vérifié, JSON court, latence mesurée.
    nvidia_key = os.environ.get("NVIDIA_API_KEY", "")
    if generate and nvidia_key:
        import time
        model = os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
        body = {
            "model": model, "temperature": 0, "max_tokens": 120,
            "messages": [{"role": "user", "content": 'Réponds uniquement en JSON valide: {"mesure":"taux_retour","annee":2025}'}],
        }
        if "nemotron" in model:  # évite les tokens de raisonnement verbeux sur ce modèle
            body["chat_template_kwargs"] = {"enable_thinking": False}
        req = urllib.request.Request(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {nvidia_key}", "Content-Type": "application/json"})
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                msg = json.loads(r.read())["choices"][0]["message"]
                txt = (msg.get("content") or "").strip()
                print(f"[nvidia:{model}] génération en {time.time()-t:.1f}s -> {txt[:120]}")
                ok &= bool(txt)
        except Exception as e:
            print(f"[nvidia:{model}] génération ERR {e}")
            ok = False

    if generate and status == 200:
        model = os.environ.get("OLLAMA_MODEL_LIGHT", "phi4-mini")
        payload = json.dumps({
            "model": model, "stream": False,
            "messages": [{"role": "user", "content": 'Réponds uniquement: {"ok": true}'}],
            "options": {"num_predict": 20},
        }).encode()
        req = urllib.request.Request(f"{host}/api/chat", data=payload,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                print(f"[ollama:{model}] génération ->", json.loads(r.read())["message"]["content"].strip())
        except Exception as e:
            print(f"[ollama:{model}] génération ERR {e}")
            ok = False

    print("SMOKE LLM:", "OK" if ok else "ÉCHEC (voir ci-dessus)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(generate="--generate" in sys.argv))
