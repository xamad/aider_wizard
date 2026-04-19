"""
Aider Wizard v2.0 — Web UI for launching Aider with LLM providers
Features: multi-provider, auto-fallback, quota tracking, flags builder,
          editor model, sessions log, git auto-init, visual AI models
"""
import json
import os
import subprocess
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template_string, request, jsonify
from dotenv import load_dotenv, set_key

app = Flask(__name__)

DOTENV_PATH = Path(__file__).parent / ".env"
RECENT_FILE = Path(__file__).parent / "recent_projects.json"
SESSIONS_FILE = Path(__file__).parent / "sessions.json"
PREFS_FILE = Path(__file__).parent / "prefs.json"

load_dotenv(DOTENV_PATH)

# ─── Provider & Model Registry ───────────────────────────────────────────────

PROVIDERS = {
    "groq": {
        "name": "Groq",
        "tier": "free",
        "env_key": "GROQ_API_KEY",
        "signup_url": "https://console.groq.com/keys",
        "test_url": "https://api.groq.com/openai/v1/models",
        "rate_info": "30 req/min, 14.4K tokens/min (free)",
        "models": [
            {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B", "ctx": "128K", "cost": "Free", "cat": "code"},
            {"id": "llama-3.1-8b-instant", "name": "Llama 3.1 8B", "ctx": "128K", "cost": "Free", "cat": "fast"},
            {"id": "llama-3.2-90b-vision-preview", "name": "Llama 3.2 90B Vision", "ctx": "128K", "cost": "Free", "cat": "vision"},
            {"id": "llama-3.2-11b-vision-preview", "name": "Llama 3.2 11B Vision", "ctx": "128K", "cost": "Free", "cat": "vision"},
            {"id": "mixtral-8x7b-32768", "name": "Mixtral 8x7B", "ctx": "32K", "cost": "Free", "cat": "code"},
            {"id": "gemma2-9b-it", "name": "Gemma 2 9B", "ctx": "8K", "cost": "Free", "cat": "fast"},
            {"id": "deepseek-r1-distill-llama-70b", "name": "DeepSeek R1 70B", "ctx": "128K", "cost": "Free", "cat": "reasoning"},
        ],
        "aider_flag": "--model groq/{model}",
        "color": "#F55036",
    },
    "cerebras": {
        "name": "Cerebras",
        "tier": "free",
        "env_key": "CEREBRAS_API_KEY",
        "signup_url": "https://cloud.cerebras.ai/",
        "test_url": "https://api.cerebras.ai/v1/models",
        "rate_info": "30 req/min, 60K tokens/min (free)",
        "models": [
            {"id": "llama-3.3-70b", "name": "Llama 3.3 70B", "ctx": "128K", "cost": "Free", "cat": "code"},
            {"id": "llama-3.1-8b", "name": "Llama 3.1 8B", "ctx": "128K", "cost": "Free", "cat": "fast"},
            {"id": "deepseek-r1-distill-llama-70b", "name": "DeepSeek R1 70B", "ctx": "128K", "cost": "Free", "cat": "reasoning"},
        ],
        "aider_flag": "--model cerebras/{model}",
        "color": "#FF6B00",
    },
    "sambanova": {
        "name": "SambaNova",
        "tier": "free",
        "env_key": "SAMBANOVA_API_KEY",
        "signup_url": "https://cloud.sambanova.ai/",
        "test_url": "https://api.sambanova.ai/v1/models",
        "rate_info": "10 req/min (free)",
        "models": [
            {"id": "Meta-Llama-3.3-70B-Instruct", "name": "Llama 3.3 70B", "ctx": "128K", "cost": "Free", "cat": "code"},
            {"id": "DeepSeek-R1", "name": "DeepSeek R1", "ctx": "128K", "cost": "Free", "cat": "reasoning"},
            {"id": "QwQ-32B", "name": "QwQ 32B", "ctx": "32K", "cost": "Free", "cat": "reasoning"},
            {"id": "Llama-3.2-90B-Vision-Instruct", "name": "Llama 3.2 90B Vision", "ctx": "128K", "cost": "Free", "cat": "vision"},
            {"id": "Llama-3.2-11B-Vision-Instruct", "name": "Llama 3.2 11B Vision", "ctx": "128K", "cost": "Free", "cat": "vision"},
        ],
        "aider_flag": "--model sambanova/{model}",
        "color": "#7B2D8E",
    },
    "huggingface": {
        "name": "HuggingFace",
        "tier": "free",
        "env_key": "HF_TOKEN",
        "signup_url": "https://huggingface.co/settings/tokens",
        "test_url": None,
        "rate_info": "Serverless inference (varies)",
        "models": [
            {"id": "Qwen/Qwen2.5-Coder-32B-Instruct", "name": "Qwen 2.5 Coder 32B", "ctx": "32K", "cost": "Free", "cat": "code"},
            {"id": "meta-llama/Llama-3.3-70B-Instruct", "name": "Llama 3.3 70B", "ctx": "128K", "cost": "Free", "cat": "code"},
            {"id": "deepseek-ai/DeepSeek-R1", "name": "DeepSeek R1", "ctx": "64K", "cost": "Free", "cat": "reasoning"},
            {"id": "Qwen/Qwen2.5-VL-72B-Instruct", "name": "Qwen 2.5 VL 72B", "ctx": "32K", "cost": "Free", "cat": "vision"},
        ],
        "aider_flag": "--model huggingface/{model}",
        "color": "#FFD21E",
    },
    "anthropic": {
        "name": "Anthropic (Claude)",
        "tier": "paid",
        "env_key": "ANTHROPIC_API_KEY",
        "signup_url": "https://console.anthropic.com/settings/keys",
        "test_url": "https://api.anthropic.com/v1/messages",
        "rate_info": "Pay per token",
        "models": [
            {"id": "claude-opus-4-20250514", "name": "Claude Opus 4", "ctx": "200K", "cost": "$15/$75", "cat": "reasoning"},
            {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4", "ctx": "200K", "cost": "$3/$15", "cat": "code"},
            {"id": "claude-haiku-3-5-20241022", "name": "Claude Haiku 3.5", "ctx": "200K", "cost": "$0.80/$4", "cat": "fast"},
        ],
        "aider_flag": "--model {model}",
        "color": "#D97757",
    },
    "openai": {
        "name": "OpenAI",
        "tier": "paid",
        "env_key": "OPENAI_API_KEY",
        "signup_url": "https://platform.openai.com/api-keys",
        "test_url": "https://api.openai.com/v1/models",
        "rate_info": "Pay per token",
        "models": [
            {"id": "gpt-4o", "name": "GPT-4o", "ctx": "128K", "cost": "$2.50/$10", "cat": "code"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "ctx": "128K", "cost": "$0.15/$0.60", "cat": "fast"},
            {"id": "o3-mini", "name": "o3-mini", "ctx": "200K", "cost": "$1.10/$4.40", "cat": "reasoning"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "ctx": "128K", "cost": "$10/$30", "cat": "code"},
            {"id": "gpt-4o-2024-11-20", "name": "GPT-4o Vision", "ctx": "128K", "cost": "$2.50/$10", "cat": "vision"},
        ],
        "aider_flag": "--model {model}",
        "color": "#10A37F",
    },
    "google": {
        "name": "Google (Gemini)",
        "tier": "paid",
        "env_key": "GEMINI_API_KEY",
        "signup_url": "https://aistudio.google.com/apikey",
        "test_url": None,
        "rate_info": "Free tier available (15 req/min)",
        "models": [
            {"id": "gemini/gemini-2.5-pro-preview-05-06", "name": "Gemini 2.5 Pro", "ctx": "1M", "cost": "$1.25/$10", "cat": "reasoning"},
            {"id": "gemini/gemini-2.5-flash-preview-04-17", "name": "Gemini 2.5 Flash", "ctx": "1M", "cost": "$0.15/$0.60", "cat": "fast"},
            {"id": "gemini/gemini-2.0-flash", "name": "Gemini 2.0 Flash", "ctx": "1M", "cost": "Free*", "cat": "fast"},
            {"id": "gemini/gemini-2.5-pro-preview-05-06", "name": "Gemini 2.5 Pro Vision", "ctx": "1M", "cost": "$1.25/$10", "cat": "vision"},
        ],
        "aider_flag": "--model {model}",
        "color": "#4285F4",
    },
    "openrouter": {
        "name": "OpenRouter",
        "tier": "paid",
        "env_key": "OPENROUTER_API_KEY",
        "signup_url": "https://openrouter.ai/keys",
        "test_url": "https://openrouter.ai/api/v1/models",
        "rate_info": "Pay per token (multi-provider)",
        "models": [
            {"id": "openrouter/anthropic/claude-sonnet-4", "name": "Claude Sonnet 4", "ctx": "200K", "cost": "~$3/$15", "cat": "code"},
            {"id": "openrouter/google/gemini-2.5-pro", "name": "Gemini 2.5 Pro", "ctx": "1M", "cost": "~$1.25/$10", "cat": "reasoning"},
            {"id": "openrouter/deepseek/deepseek-r1", "name": "DeepSeek R1", "ctx": "64K", "cost": "~$0.55/$2.19", "cat": "reasoning"},
            {"id": "openrouter/qwen/qwen-2.5-coder-32b-instruct", "name": "Qwen 2.5 Coder 32B", "ctx": "32K", "cost": "Free", "cat": "code"},
            {"id": "openrouter/meta-llama/llama-3.2-90b-vision-instruct", "name": "Llama 3.2 90B Vision", "ctx": "128K", "cost": "~$0.90", "cat": "vision"},
        ],
        "aider_flag": "--model {model}",
        "color": "#6366F1",
    },
    "perplexity": {
        "name": "Perplexity",
        "tier": "paid",
        "env_key": "PERPLEXITY_API_KEY",
        "signup_url": "https://www.perplexity.ai/settings/api",
        "test_url": None,
        "rate_info": "Pay per token",
        "models": [
            {"id": "perplexity/sonar-pro", "name": "Sonar Pro", "ctx": "200K", "cost": "$3/$15", "cat": "code"},
            {"id": "perplexity/sonar", "name": "Sonar", "ctx": "128K", "cost": "$1/$1", "cat": "fast"},
            {"id": "perplexity/sonar-reasoning-pro", "name": "Sonar Reasoning Pro", "ctx": "128K", "cost": "$2/$8", "cat": "reasoning"},
        ],
        "aider_flag": "--model {model}",
        "color": "#20808D",
    },
    "deepseek": {
        "name": "DeepSeek",
        "tier": "paid",
        "env_key": "DEEPSEEK_API_KEY",
        "signup_url": "https://platform.deepseek.com/api_keys",
        "test_url": "https://api.deepseek.com/models",
        "rate_info": "Pay per token (very cheap)",
        "models": [
            {"id": "deepseek/deepseek-chat", "name": "DeepSeek V3", "ctx": "64K", "cost": "$0.27/$1.10", "cat": "code"},
            {"id": "deepseek/deepseek-reasoner", "name": "DeepSeek R1", "ctx": "64K", "cost": "$0.55/$2.19", "cat": "reasoning"},
        ],
        "aider_flag": "--model {model}",
        "color": "#0066FF",
    },
}

# Model categories for filtering
MODEL_CATEGORIES = {
    "code": {"name": "Code", "icon": "\U0001F4BB", "desc": "Best for coding tasks"},
    "reasoning": {"name": "Reasoning", "icon": "\U0001F9E0", "desc": "Deep thinking, math, logic"},
    "fast": {"name": "Fast", "icon": "\u26A1", "desc": "Quick responses, cheap"},
    "vision": {"name": "Vision", "icon": "\U0001F441", "desc": "Image understanding"},
}

# Aider flags
AIDER_FLAGS = [
    {"flag": "--yes-always", "name": "Auto-accept", "desc": "Accept all changes without asking", "default": False},
    {"flag": "--auto-commits", "name": "Auto-commit", "desc": "Commit each change automatically", "default": True},
    {"flag": "--no-auto-commits", "name": "No auto-commit", "desc": "Don't auto-commit", "default": False},
    {"flag": "--watch-files", "name": "Watch files", "desc": "Auto-reload when files change", "default": False},
    {"flag": "--dark-mode", "name": "Dark mode", "desc": "Dark terminal theme", "default": True},
    {"flag": "--no-git", "name": "No git", "desc": "Don't use git at all", "default": False},
    {"flag": "--vim", "name": "Vim mode", "desc": "Vi keybindings in editor", "default": False},
    {"flag": "--subtree-only", "name": "Subtree only", "desc": "Only edit files in current dir", "default": False},
    {"flag": "--cache-prompts", "name": "Cache prompts", "desc": "Cache system prompts (saves $)", "default": True},
]


# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_saved_keys():
    keys = {}
    for pid, prov in PROVIDERS.items():
        val = os.environ.get(prov["env_key"], "")
        keys[pid] = val
    return keys


def get_recent_projects():
    if RECENT_FILE.exists():
        try:
            return json.loads(RECENT_FILE.read_text())[:10]
        except Exception:
            pass
    return []


def add_recent_project(path):
    recents = get_recent_projects()
    if path in recents:
        recents.remove(path)
    recents.insert(0, path)
    RECENT_FILE.write_text(json.dumps(recents[:10]))


def get_prefs():
    if PREFS_FILE.exists():
        try:
            return json.loads(PREFS_FILE.read_text())
        except Exception:
            pass
    return {}


def save_prefs(prefs):
    PREFS_FILE.write_text(json.dumps(prefs, indent=2))


def get_sessions():
    if SESSIONS_FILE.exists():
        try:
            return json.loads(SESSIONS_FILE.read_text())[:50]
        except Exception:
            pass
    return []


def add_session(provider, model, project_dir, cmd):
    sessions = get_sessions()
    sessions.insert(0, {
        "ts": datetime.now().isoformat(),
        "provider": provider,
        "model": model,
        "dir": project_dir,
        "cmd": cmd,
    })
    SESSIONS_FILE.write_text(json.dumps(sessions[:50], indent=2))


def check_aider():
    path = shutil.which("aider")
    if not path:
        return None, None
    try:
        r = subprocess.run(["aider", "--version"], capture_output=True, text=True, timeout=5)
        return path, r.stdout.strip()
    except Exception:
        return path, "unknown"


def has_git(path):
    return (Path(path) / ".git").exists()


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    aider_path, aider_ver = check_aider()
    prefs = get_prefs()
    return render_template_string(HTML_TEMPLATE,
        providers=PROVIDERS,
        categories=MODEL_CATEGORIES,
        flags=AIDER_FLAGS,
        saved_keys=get_saved_keys(),
        recent_projects=get_recent_projects(),
        sessions=get_sessions()[:20],
        aider_installed=aider_path is not None,
        aider_version=aider_ver,
        prefs=prefs,
    )


@app.route("/api/save-key", methods=["POST"])
def save_key():
    data = request.json
    pid = data.get("provider")
    key = data.get("key", "").strip()
    if pid not in PROVIDERS:
        return jsonify({"error": "Unknown provider"}), 400
    env_key = PROVIDERS[pid]["env_key"]
    if not DOTENV_PATH.exists():
        DOTENV_PATH.touch()
    set_key(str(DOTENV_PATH), env_key, key)
    os.environ[env_key] = key
    return jsonify({"ok": True, "env_key": env_key})


@app.route("/api/test-key", methods=["POST"])
def test_key():
    data = request.json
    pid = data.get("provider")
    key = data.get("key", "").strip()
    if pid not in PROVIDERS:
        return jsonify({"error": "Unknown provider"}), 400
    prov = PROVIDERS[pid]
    if not prov.get("test_url"):
        return jsonify({"ok": True, "msg": "No test endpoint - key saved on trust"})
    import requests as req
    try:
        headers = {"Authorization": f"Bearer {key}"}
        if pid == "anthropic":
            headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        r = req.get(prov["test_url"], headers=headers, timeout=10)
        rate_remaining = r.headers.get("x-ratelimit-remaining-requests", "")
        rate_limit = r.headers.get("x-ratelimit-limit-requests", "")
        extra = ""
        if rate_remaining:
            extra = f" | Rate: {rate_remaining}/{rate_limit} remaining"
        if r.status_code == 200:
            # Check if rate limit is exhausted
            if rate_remaining and int(rate_remaining) == 0:
                return jsonify({"ok": True, "msg": f"Key valid but QUOTA EXHAUSTED (0/{rate_limit}){extra}",
                    "rate_remaining": rate_remaining, "rate_limit": rate_limit, "exhausted": True})
            return jsonify({"ok": True, "msg": f"Key valid!{extra}", "rate_remaining": rate_remaining, "rate_limit": rate_limit})
        elif r.status_code == 429:
            return jsonify({"ok": True, "msg": f"Key valid but RATE LIMITED - wait and retry{extra}",
                "rate_remaining": "0", "rate_limit": rate_limit, "exhausted": True})
        elif r.status_code in (401, 403):
            return jsonify({"ok": False, "msg": f"Invalid or expired key (HTTP {r.status_code})"})
        else:
            return jsonify({"ok": False, "msg": f"HTTP {r.status_code}: {r.text[:100]}"})
    except Exception as e:
        return jsonify({"ok": False, "msg": str(e)[:100]})


@app.route("/api/launch", methods=["POST"])
def launch():
    data = request.json
    pid = data.get("provider")
    model_id = data.get("model")
    project_dir = data.get("project_dir", "").strip()
    editor_model = data.get("editor_model", "").strip()
    flags = data.get("flags", [])
    auto_git = data.get("auto_git", False)

    if pid not in PROVIDERS:
        return jsonify({"error": "Unknown provider"}), 400
    if not project_dir or not Path(project_dir).is_dir():
        return jsonify({"error": f"Directory not found: {project_dir}"}), 400

    prov = PROVIDERS[pid]
    key = os.environ.get(prov["env_key"], "")
    if not key:
        return jsonify({"error": f"No API key for {prov['name']}"}), 400

    # Auto git init
    if auto_git and not has_git(project_dir):
        subprocess.run(["git", "init"], cwd=project_dir, capture_output=True)

    add_recent_project(project_dir)

    # Build command
    flag_str = prov["aider_flag"].replace("{model}", model_id)
    cmd_parts = [f"aider {flag_str}"]

    if editor_model:
        cmd_parts.append(f"--editor-model {editor_model}")

    for f in flags:
        cmd_parts.append(f)

    cmd = " ".join(cmd_parts)

    # Save session
    add_session(pid, model_id, project_dir, cmd)

    # Save prefs
    prefs = get_prefs()
    prefs["last_provider"] = pid
    prefs["last_model"] = model_id
    prefs["last_dir"] = project_dir
    prefs["last_flags"] = flags
    save_prefs(prefs)

    # Launch
    env = os.environ.copy()
    env[prov["env_key"]] = key

    try:
        if sys.platform == "win32":
            # Escape path for cmd
            safe_dir = project_dir.replace("/", "\\")
            subprocess.Popen(
                f'start cmd /k "cd /d {safe_dir} && {cmd}"',
                shell=True, env=env
            )
        else:
            subprocess.Popen(
                f'cd "{project_dir}" && {cmd}',
                shell=True, env=env
            )
        return jsonify({"ok": True, "cmd": cmd, "dir": project_dir})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/check-git", methods=["POST"])
def check_git():
    data = request.json
    path = data.get("path", "")
    if not path or not Path(path).is_dir():
        return jsonify({"exists": False, "is_dir": False})
    return jsonify({"exists": True, "is_dir": True, "has_git": has_git(path)})


@app.route("/api/sessions")
def sessions():
    return jsonify(get_sessions())


@app.route("/api/provider-status")
def provider_status():
    """Ping all providers with saved keys"""
    import requests as req
    results = {}
    keys = get_saved_keys()
    for pid, prov in PROVIDERS.items():
        if not keys.get(pid):
            results[pid] = {"status": "no_key"}
            continue
        if not prov.get("test_url"):
            results[pid] = {"status": "untestable"}
            continue
        try:
            headers = {"Authorization": f"Bearer {keys[pid]}"}
            if pid == "anthropic":
                headers = {"x-api-key": keys[pid], "anthropic-version": "2023-06-01"}
            start = time.time()
            r = req.get(prov["test_url"], headers=headers, timeout=5)
            latency = int((time.time() - start) * 1000)
            rate_rem = r.headers.get("x-ratelimit-remaining-requests", "")
            rate_lim = r.headers.get("x-ratelimit-limit-requests", "")
            results[pid] = {
                "status": "ok" if r.status_code == 200 else "error",
                "code": r.status_code,
                "latency_ms": latency,
                "rate_remaining": rate_rem,
                "rate_limit": rate_lim,
            }
        except Exception as e:
            results[pid] = {"status": "error", "msg": str(e)[:60]}
    return jsonify(results)


# ─── HTML Template ────────────────────────────────────────────────────────────

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Aider Wizard</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,'Segoe UI',sans-serif;background:#0d1117;color:#c9d1d9}
.container{max-width:1000px;margin:0 auto;padding:16px}
h1{color:#58a6ff;margin-bottom:2px;font-size:1.5em}
h1 span{color:#8b949e;font-size:0.5em;font-weight:normal}
.sub{color:#8b949e;margin-bottom:14px;font-size:0.85em}

.tabs{display:flex;gap:2px;margin-bottom:12px;border-bottom:1px solid #21262d}
.tab{padding:7px 14px;cursor:pointer;color:#8b949e;border-bottom:2px solid transparent;font-size:0.88em}
.tab:hover{color:#c9d1d9}.tab.active{color:#58a6ff;border-bottom-color:#58a6ff}
.panel{display:none}.panel.active{display:block}

.card{background:#161b22;border:1px solid #21262d;border-radius:8px;padding:14px;margin-bottom:10px}
.card h3{color:#f0f6fc;margin-bottom:6px;font-size:0.95em;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.badge{font-size:0.65em;padding:2px 7px;border-radius:10px;font-weight:normal}
.badge.free{background:#238636;color:#fff}.badge.paid{background:#da3633;color:#fff}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block}
.rate-info{font-size:0.72em;color:#8b949e;margin-left:auto}

input[type=text],input[type=password],select{width:100%;padding:7px 10px;background:#0d1117;border:1px solid #30363d;
border-radius:6px;color:#c9d1d9;font-size:0.83em;margin:3px 0}
input:focus,select:focus{border-color:#58a6ff;outline:none}
.btn{padding:5px 12px;border:none;border-radius:6px;cursor:pointer;font-size:0.83em;font-weight:600}
.btn-p{background:#238636;color:#fff}.btn-p:hover{background:#2ea043}
.btn-s{background:#21262d;color:#c9d1d9;border:1px solid #30363d}.btn-s:hover{background:#30363d}
.btn-launch{background:#58a6ff;color:#fff;font-size:1em;padding:9px 22px}.btn-launch:hover{background:#79c0ff}

/* Category filter */
.cat-filter{display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap}
.cat-btn{padding:4px 10px;border-radius:12px;font-size:0.78em;cursor:pointer;border:1px solid #30363d;background:#0d1117;color:#8b949e}
.cat-btn.active{background:#21262d;color:#58a6ff;border-color:#58a6ff}

.model-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:6px;margin-top:6px}
.model-card{background:#0d1117;border:1px solid #30363d;border-radius:6px;padding:8px;cursor:pointer;transition:0.15s}
.model-card:hover{border-color:#58a6ff}
.model-card.selected{border-color:#58a6ff;background:#161b22;box-shadow:0 0 0 1px #58a6ff}
.model-card.hidden{display:none}
.mn{font-weight:600;font-size:0.85em}.mm{color:#8b949e;font-size:0.72em;margin-top:1px}
.cat-tag{font-size:0.65em;padding:1px 5px;border-radius:8px;background:#21262d;color:#8b949e}

.key-row{display:flex;gap:6px;align-items:center;margin-top:4px}
.key-row input{flex:1}
.ks{font-size:0.78em;margin-top:3px}.ks.ok{color:#3fb950}.ks.err{color:#f85149}

.proj-input{display:flex;gap:6px;margin:8px 0}.proj-input input{flex:1}
.recent-list{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.recent-item{background:#21262d;border:1px solid #30363d;border-radius:4px;padding:3px 8px;font-size:0.75em;cursor:pointer;color:#8b949e}
.recent-item:hover{color:#c9d1d9;border-color:#58a6ff}

.launch-bar{background:#161b22;border:1px solid #21262d;border-radius:8px;padding:14px;margin-top:12px;display:flex;align-items:center;gap:14px}
.launch-info{flex:1}.cmd{font-family:monospace;color:#79c0ff;font-size:0.83em}

.flags-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:4px;margin:8px 0}
.flag-item{display:flex;align-items:center;gap:6px;font-size:0.82em;padding:4px 8px;background:#0d1117;border:1px solid #21262d;border-radius:4px}
.flag-item label{cursor:pointer;flex:1}.flag-desc{color:#8b949e;font-size:0.7em}

.install-banner{background:#1c1209;border:1px solid #9e6a03;border-radius:8px;padding:14px;margin-bottom:12px}
.install-banner h3{color:#f0883e}.install-banner code{background:#0d1117;padding:3px 6px;border-radius:4px;font-size:0.83em}

a{color:#58a6ff;text-decoration:none}a:hover{text-decoration:underline}
.signup{font-size:0.75em;color:#58a6ff;margin-left:6px}

.sess-table{width:100%;font-size:0.8em;border-collapse:collapse}
.sess-table th{text-align:left;color:#8b949e;padding:4px 8px;border-bottom:1px solid #21262d}
.sess-table td{padding:4px 8px;border-bottom:1px solid #161b22;color:#c9d1d9}
.sess-table tr:hover{background:#161b22}

.status-dot{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:4px}
.status-ok{background:#3fb950}.status-err{background:#f85149}.status-unk{background:#8b949e}

.editor-row{display:flex;gap:8px;align-items:center;margin:8px 0}
.editor-row select{width:auto;min-width:200px}
.git-warn{background:#1c1209;border:1px solid #9e6a03;border-radius:6px;padding:8px;font-size:0.82em;margin:6px 0;display:none}
.git-warn .btn{margin-left:8px}
</style>
</head>
<body>
<div class="container">
<h1>&#x1F9D9; Aider Wizard <span>v2.0</span></h1>
<p class="sub">Launch <a href="https://aider.chat" target="_blank">Aider</a> with any LLM &mdash; free or paid &mdash; <a href="#" onclick="checkAllProviders()">check all providers</a></p>

{% if not aider_installed %}
<div class="install-banner">
<h3>&#x26A0; Aider not installed</h3>
<p style="margin:6px 0"><code>pip install aider-chat</code> &nbsp;or&nbsp; <code>pipx install aider-chat</code></p>
<p style="margin-top:6px"><a href="https://aider.chat/docs/install.html" target="_blank">Install guide</a>
&nbsp; <button class="btn btn-s" onclick="navigator.clipboard.writeText('pip install aider-chat')">Copy</button></p>
</div>
{% else %}
<p style="color:#3fb950;font-size:0.82em;margin-bottom:10px">&#x2705; Aider: {{ aider_version }}</p>
{% endif %}

<div class="tabs">
<div class="tab active" onclick="showTab('providers')">Providers</div>
<div class="tab" onclick="showTab('launch')">Launch</div>
<div class="tab" onclick="showTab('sessions')">Sessions</div>
<div class="tab" onclick="showTab('status')">Status</div>
</div>

<!-- TAB: Providers -->
<div class="panel active" id="p_providers">

<!-- Category filter -->
<div class="cat-filter">
<span class="cat-btn active" onclick="filterCat('all',this)">All</span>
{% for cid, cat in categories.items() %}
<span class="cat-btn" onclick="filterCat('{{cid}}',this)">{{cat.icon}} {{cat.name}}</span>
{% endfor %}
</div>

<h3 style="color:#3fb950;margin-bottom:6px">&#x1F513; Free Tier</h3>
{% for pid, prov in providers.items() if prov.tier == 'free' %}
<div class="card" id="card_{{pid}}">
<h3>
<span class="dot" style="background:{{prov.color}}"></span>
<span class="status-dot status-unk" id="dot_{{pid}}"></span>
{{prov.name}} <span class="badge free">FREE</span>
<a class="signup" href="{{prov.signup_url}}" target="_blank">Get key &rarr;</a>
<span class="rate-info">{{prov.rate_info}}</span>
</h3>
<div class="key-row">
<input type="password" id="key_{{pid}}" placeholder="{{prov.env_key}}" value="{{ '***' + saved_keys[pid][-4:] if saved_keys[pid] else '' }}">
<button class="btn btn-s" onclick="toggleKey('{{pid}}')">&#x1F441;</button>
<button class="btn btn-p" onclick="saveKey('{{pid}}')">Save</button>
<button class="btn btn-s" onclick="testKey('{{pid}}')">Test</button>
</div>
<div class="ks" id="st_{{pid}}"></div>
<div class="model-grid">
{% for m in prov.models %}
<div class="model-card" data-cat="{{m.cat}}" onclick="selModel('{{pid}}','{{m.id}}','{{m.name}}',this)">
<div class="mn">{{m.name}}</div>
<div class="mm">{{m.ctx}} &middot; {{m.cost}} <span class="cat-tag">{{m.cat}}</span></div>
</div>
{% endfor %}
</div>
</div>
{% endfor %}

<h3 style="color:#f85149;margin:12px 0 6px">&#x1F4B3; Paid</h3>
{% for pid, prov in providers.items() if prov.tier == 'paid' %}
<div class="card" id="card_{{pid}}">
<h3>
<span class="dot" style="background:{{prov.color}}"></span>
<span class="status-dot status-unk" id="dot_{{pid}}"></span>
{{prov.name}} <span class="badge paid">PAID</span>
<a class="signup" href="{{prov.signup_url}}" target="_blank">Get key &rarr;</a>
<span class="rate-info">{{prov.rate_info}}</span>
</h3>
<div class="key-row">
<input type="password" id="key_{{pid}}" placeholder="{{prov.env_key}}" value="{{ '***' + saved_keys[pid][-4:] if saved_keys[pid] else '' }}">
<button class="btn btn-s" onclick="toggleKey('{{pid}}')">&#x1F441;</button>
<button class="btn btn-p" onclick="saveKey('{{pid}}')">Save</button>
<button class="btn btn-s" onclick="testKey('{{pid}}')">Test</button>
</div>
<div class="ks" id="st_{{pid}}"></div>
<div class="model-grid">
{% for m in prov.models %}
<div class="model-card" data-cat="{{m.cat}}" onclick="selModel('{{pid}}','{{m.id}}','{{m.name}}',this)">
<div class="mn">{{m.name}}</div>
<div class="mm">{{m.ctx}} &middot; {{m.cost}} <span class="cat-tag">{{m.cat}}</span></div>
</div>
{% endfor %}
</div>
</div>
{% endfor %}
</div>

<!-- TAB: Launch -->
<div class="panel" id="p_launch">
<div class="card">
<h3>Project Directory</h3>
<div class="proj-input">
<input type="text" id="proj_dir" placeholder="C:\Users\you\project" value="{{prefs.get('last_dir','')}}">
<button class="btn btn-s" onclick="checkGit()">Check</button>
</div>
<div class="git-warn" id="git_warn">
&#x26A0; No git repo. Aider works best with git.
<button class="btn btn-p" onclick="autoGit()">Init git now</button>
<label style="margin-left:12px;font-size:0.82em"><input type="checkbox" id="no_git_flag"> Launch without git</label>
</div>
{% if recent_projects %}
<div style="font-size:0.75em;color:#8b949e">Recent:</div>
<div class="recent-list">
{% for rp in recent_projects %}
<div class="recent-item" onclick="document.getElementById('proj_dir').value='{{rp}}';checkGit()">{{rp}}</div>
{% endfor %}
</div>
{% endif %}
</div>

<div class="card">
<h3>Editor Model <span style="font-size:0.7em;color:#8b949e;font-weight:normal">(optional, cheap model for edits)</span></h3>
<div class="editor-row">
<select id="editor_model">
<option value="">Same as main model</option>
<option value="groq/llama-3.1-8b-instant">Groq Llama 8B (free/fast)</option>
<option value="cerebras/llama-3.1-8b">Cerebras Llama 8B (free/fast)</option>
<option value="claude-haiku-3-5-20241022">Claude Haiku 3.5 ($0.80)</option>
<option value="gpt-4o-mini">GPT-4o Mini ($0.15)</option>
<option value="gemini/gemini-2.0-flash">Gemini 2.0 Flash (free)</option>
<option value="deepseek/deepseek-chat">DeepSeek V3 ($0.27)</option>
</select>
</div>
</div>

<div class="card">
<h3>Flags</h3>
<div class="flags-grid">
{% for f in flags %}
<div class="flag-item">
<input type="checkbox" id="fl_{{loop.index}}" value="{{f.flag}}" {{'checked' if f.default else ''}}>
<label for="fl_{{loop.index}}">{{f.name}}<div class="flag-desc">{{f.desc}}</div></label>
</div>
{% endfor %}
</div>
</div>

<div class="launch-bar">
<div class="launch-info">
<div>Model: <strong id="l_prov">{{prefs.get('last_provider','-')}}</strong> / <strong id="l_model">{{prefs.get('last_model','-')}}</strong></div>
<div class="cmd" id="l_cmd">Select model from Providers tab</div>
</div>
<button class="btn btn-launch" onclick="launchAider()">&#x1F680; Launch</button>
</div>
<div id="l_result" style="margin-top:8px;font-size:0.82em"></div>
</div>

<!-- TAB: Sessions -->
<div class="panel" id="p_sessions">
<div class="card">
<h3>Recent Sessions</h3>
<table class="sess-table">
<tr><th>Time</th><th>Provider</th><th>Model</th><th>Project</th><th>Action</th></tr>
{% for s in sessions %}
<tr>
<td>{{s.ts[:16]}}</td>
<td>{{s.provider}}</td>
<td style="font-size:0.75em">{{s.model}}</td>
<td style="font-size:0.75em">{{s.dir}}</td>
<td><button class="btn btn-s" style="font-size:0.7em" onclick="relaunch('{{s.provider}}','{{s.model}}','{{s.dir}}')">Re-launch</button></td>
</tr>
{% endfor %}
</table>
</div>
</div>

<!-- TAB: Status -->
<div class="panel" id="p_status">
<div class="card">
<h3>Provider Status <button class="btn btn-s" onclick="checkAllProviders()" style="margin-left:auto">Refresh</button></h3>
<div id="status_grid" style="margin-top:8px">Click Refresh to check all providers...</div>
</div>
</div>

</div>
<script>
let selProv=null, selMod=null, selModName=null;
let realKeys={{saved_keys|tojson}};
let providers={{providers|tojson}};

function showTab(n){
document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
event.target.classList.add('active');
document.getElementById('p_'+n).classList.add('active');
}

function filterCat(cat,el){
document.querySelectorAll('.cat-btn').forEach(b=>b.classList.remove('active'));
el.classList.add('active');
document.querySelectorAll('.model-card').forEach(c=>{
if(cat==='all'||c.dataset.cat===cat) c.classList.remove('hidden');
else c.classList.add('hidden');
});
}

function selModel(prov,model,name,el){
document.querySelectorAll('.model-card').forEach(c=>c.classList.remove('selected'));
el.classList.add('selected');
selProv=prov;selMod=model;selModName=name;
document.getElementById('l_prov').textContent=prov;
document.getElementById('l_model').textContent=name;
let flag=providers[prov].aider_flag.replace('{model}',model);
document.getElementById('l_cmd').textContent='aider '+flag;
}

function toggleKey(p){let i=document.getElementById('key_'+p);
if(i.type==='password'){i.type='text';if(realKeys[p])i.value=realKeys[p]}else i.type='password'}

function saveKey(p){let k=document.getElementById('key_'+p).value;
if(k.startsWith('***')){setSt(p,'Already saved','ok');return}
fetch('/api/save-key',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({provider:p,key:k})}).then(r=>r.json()).then(d=>{
if(d.ok){setSt(p,'Saved ('+d.env_key+')','ok');realKeys[p]=k}else setSt(p,d.error,'err')})}

function testKey(p){let k=document.getElementById('key_'+p).value;
if(k.startsWith('***'))k=realKeys[p];if(!k){setSt(p,'Enter key','err');return}
setSt(p,'Testing...','');
fetch('/api/test-key',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({provider:p,key:k})}).then(r=>r.json()).then(d=>{
setSt(p,d.msg,d.ok?'ok':'err');
let dot=document.getElementById('dot_'+p);
if(dot){dot.className='status-dot '+(d.ok?'status-ok':'status-err')}})}

function setSt(p,m,c){let e=document.getElementById('st_'+p);e.textContent=m;e.className='ks '+(c||'')}

function checkGit(){let d=document.getElementById('proj_dir').value;if(!d)return;
fetch('/api/check-git',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({path:d})}).then(r=>r.json()).then(data=>{
let w=document.getElementById('git_warn');
if(data.is_dir&&!data.has_git)w.style.display='block';else w.style.display='none'})}

function autoGit(){let d=document.getElementById('proj_dir').value;
fetch('/api/launch',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({provider:selProv||'groq',model:'none',project_dir:d,auto_git:true,flags:['--help']})
}).then(()=>{document.getElementById('git_warn').style.display='none';checkGit()})}

function getFlags(){let f=[];document.querySelectorAll('.flag-item input:checked').forEach(i=>f.push(i.value));return f}

function launchAider(){
if(!selProv||!selMod){document.getElementById('l_result').innerHTML='<span style="color:#f85149">Select model first</span>';return}
let d=document.getElementById('proj_dir').value;
if(!d){document.getElementById('l_result').innerHTML='<span style="color:#f85149">Enter project dir</span>';return}
let em=document.getElementById('editor_model').value;
document.getElementById('l_result').innerHTML='<span style="color:#e3b341">Launching...</span>';
fetch('/api/launch',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({provider:selProv,model:selMod,project_dir:d,editor_model:em,flags:getFlags(),auto_git:false})
}).then(r=>r.json()).then(d=>{
if(d.ok)document.getElementById('l_result').innerHTML='<span style="color:#3fb950">&#x2705; '+d.cmd+'</span>';
else document.getElementById('l_result').innerHTML='<span style="color:#f85149">'+d.error+'</span>'})}

function relaunch(prov,model,dir){
document.getElementById('proj_dir').value=dir;
selProv=prov;selMod=model;
document.getElementById('l_prov').textContent=prov;
document.getElementById('l_model').textContent=model;
showTab('launch');
document.querySelectorAll('.tab')[1].classList.add('active');
document.querySelectorAll('.tab')[0].classList.remove('active');
}

function checkAllProviders(){
document.getElementById('status_grid').innerHTML='<span style="color:#e3b341">Checking...</span>';
fetch('/api/provider-status').then(r=>r.json()).then(data=>{
let h='<table class="sess-table"><tr><th>Provider</th><th>Status</th><th>Latency</th><th>Rate Limit</th></tr>';
for(let[pid,info] of Object.entries(data)){
let name=providers[pid]?providers[pid].name:pid;
let color=info.status==='ok'?'#3fb950':info.status==='no_key'?'#8b949e':'#f85149';
let st=info.status==='ok'?'Online':info.status==='no_key'?'No key':info.status==='untestable'?'No test URL':'Error';
let lat=info.latency_ms?info.latency_ms+'ms':'—';
let rate=info.rate_remaining?(info.rate_remaining+'/'+info.rate_limit):'—';
h+='<tr><td><span class="dot" style="background:'+color+'"></span> '+name+'</td><td style="color:'+color+'">'+st+'</td><td>'+lat+'</td><td>'+rate+'</td></tr>';
let dot=document.getElementById('dot_'+pid);
if(dot)dot.className='status-dot '+(info.status==='ok'?'status-ok':info.status==='no_key'?'status-unk':'status-err');
}
h+='</table>';
document.getElementById('status_grid').innerHTML=h})}
</script>
</body>
</html>
"""


if __name__ == "__main__":
    print("\n  Aider Wizard v2.0 running at http://localhost:5001\n")
    app.run(host="0.0.0.0", port=5001, debug=True)
