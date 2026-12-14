"""Model client over plain HTTPS, with a disk cache and usage accounting.

Providers (KESTREL_LLM):
  gemini     Google Gemini API, key from GEMINI_API_KEY (default model gemini-3.8-flash)
  anthropic  Anthropic Messages API, key from ANTHROPIC_API_KEY (default model claude-sonnet-5-5)
  mock       offline stub replies, for testing the pipeline only
Keys are read from the environment and never written anywhere.
"""
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request

PROVIDER = os.environ.get("KESTREL_LLM", "gemini")
_DEFAULTS = {"gemini": ("gemini-3.8-flash", 1.5, 7.5), "anthropic": ("claude-sonnet-5-5", 3.0, 15.0),
             "openai": ("gpt-5.6-terra", 2.0, 12.0), "mock": ("mock", 0, 0)}
MODEL = os.environ.get("KESTREL_MODEL", _DEFAULTS[PROVIDER][0])
# USD per million tokens; override when your price differs (Gemini bills thinking tokens as output)
PRICE_IN = float(os.environ.get("KESTREL_PRICE_IN", _DEFAULTS[PROVIDER][1]))
PRICE_OUT = float(os.environ.get("KESTREL_PRICE_OUT", _DEFAULTS[PROVIDER][2]))
CACHE_DIR = os.environ.get("KESTREL_CACHE", ".kestrel_cache")
CACHE_VERSION = 2   # bump when request settings change, so stale replies are not reused


class Usage:
    """Per-question accounting, so each system's cost and latency can be reported."""

    def __init__(self):
        self.input_tokens = 0
        self.output_tokens = 0
        self.calls = 0
        self.cached_calls = 0
        self.seconds = 0.0

    def cost(self):
        return (self.input_tokens * PRICE_IN + self.output_tokens * PRICE_OUT) / 1e6

    def as_dict(self):
        return {"input_tokens": self.input_tokens, "output_tokens": self.output_tokens, "calls": self.calls,
                "cached_calls": self.cached_calls, "model_seconds": round(self.seconds, 2), "cost_usd": round(self.cost(), 5)}


_lock = threading.Lock()


def _cache_path(key):
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, key + ".json")


def complete(system, user, usage, role, max_tokens=1500, mock=None, provider=None, model=None):
    """One model call. `role` labels the step (planner, sql, answer, judge, grade) for the mock and the traces."""
    provider, model = provider or PROVIDER, model or (MODEL if not provider or provider == PROVIDER else _DEFAULTS[provider][0])
    if provider == "mock":
        usage.calls += 1
        return (mock or _default_mock)(role, user)
    run = os.environ.get("KESTREL_RUN", "1")   # replicate number; run 1 keeps its original cache keys
    parts = [CACHE_VERSION, provider, model, system, user, max_tokens] + ([run] if run != "1" else [])
    key = hashlib.sha256(json.dumps(parts).encode()).hexdigest()
    path = _cache_path(key)
    if os.path.exists(path):
        with open(path) as f:
            hit = json.load(f)
        # cached calls still count toward cost: the report should reflect a cold run
        usage.input_tokens += hit["usage"]["input_tokens"]
        usage.output_tokens += hit["usage"]["output_tokens"]
        usage.seconds += hit.get("seconds", 0)
        usage.calls += 1
        usage.cached_calls += 1
        return hit["text"]
    url, headers, body, read = _request(system, user, max_tokens, provider, model)
    for attempt in range(6):
        req = urllib.request.Request(url, data=body, headers=headers)
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                data = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < 5:
                time.sleep(2 ** attempt * 3)
                continue
            raise RuntimeError(f"API error {e.code}: {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError):
            if attempt < 5:
                time.sleep(2 ** attempt * 3)
                continue
            raise
    dt = time.time() - t0
    text, tin, tout = read(data)
    rec = {"text": text, "usage": {"input_tokens": tin, "output_tokens": tout}, "seconds": dt}
    with _lock:
        with open(path, "w") as f:
            json.dump(rec, f)
    usage.input_tokens += rec["usage"]["input_tokens"]
    usage.output_tokens += rec["usage"]["output_tokens"]
    usage.seconds += dt
    usage.calls += 1
    return text


def _request(system, user, max_tokens, provider=None, model=None):
    """Build the HTTP request for the configured provider and a reader for its reply."""
    provider, model = provider or PROVIDER, model or MODEL
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise SystemExit("OPENAI_API_KEY is not set. Add it to .env.")
        body = json.dumps({"model": model, "max_completion_tokens": max(4 * max_tokens, 8192),
                           "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()

        def read(data):
            u = data.get("usage", {})
            return data["choices"][0]["message"].get("content") or "", u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
        return "https://api.openai.com/v1/chat/completions", {"Authorization": f"Bearer {key}", "content-type": "application/json"}, body, read
    if provider == "gemini":
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise SystemExit("GEMINI_API_KEY is not set. Export it in your shell, or set KESTREL_LLM=mock for an offline test.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = json.dumps({"systemInstruction": {"parts": [{"text": system}]},
                           "contents": [{"role": "user", "parts": [{"text": user}]}],
                           # thinking models spend output budget before answering, so allow headroom
                           "generationConfig": {"temperature": 0, "maxOutputTokens": 32768}}).encode()

        def read(data):
            parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            if (data.get("candidates") or [{}])[0].get("finishReason") == "MAX_TOKENS":
                text += "\n[TRUNCATED: output limit reached]"
            u = data.get("usageMetadata", {})
            return text, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
        return url, {"x-goog-api-key": key, "content-type": "application/json"}, body, read
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY is not set. Export it in your shell, or set KESTREL_LLM=mock for an offline test.")
    body = json.dumps({"model": model, "max_tokens": max_tokens, "temperature": 0, "system": system,
                       "messages": [{"role": "user", "content": user}]}).encode()

    def read(data):
        u = data.get("usage", {})
        text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
        return text, u.get("input_tokens", 0), u.get("output_tokens", 0)
    return "https://api.anthropic.com/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01",
                                                     "content-type": "application/json"}, body, read


def parse_json(text):
    """Pull the first JSON object out of a model reply; tolerate code fences and surrounding prose."""
    t = text.strip()
    if "```" in t:
        parts = t.split("```")
        for p in parts[1::2]:
            p = p[4:] if p.startswith("json") else p
            try:
                return json.loads(p.strip())
            except json.JSONDecodeError:
                pass
    start = t.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(t)):
            if t[i] == "{":
                depth += 1
            elif t[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(t[start:i + 1])
                    except json.JSONDecodeError:
                        break
        start = t.find("{", start + 1)
    return None


def _default_mock(role, user):
    """Deterministic stub replies with the right shape for each step. Not a model: tests plumbing only."""
    if role == "planner":
        return json.dumps({"mappable": "subscription" not in user.lower() and "marketplace" not in user.lower(),
                           "classes": ["Order", "OrderLine"], "answer_kind": "number", "entities": []})
    if role == "sql":
        return "```sql\nSELECT COUNT(*) AS n FROM orders\n```"
    if role == "answer":
        return json.dumps({"answer_text": "stub answer", "value": 0, "items": [], "abstain": False, "citations": ["orders"]})
    if role == "judge":
        return json.dumps({"supported": True, "problems": []})
    if role == "grade":
        return json.dumps({"facts": [False] * 10, "cites_evidence": False})
    return "{}"
