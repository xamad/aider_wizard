# Aider Wizard

Web UI for launching [Aider](https://aider.chat) with any LLM provider.

## Features

- **10 LLM Providers**: Groq, Cerebras, SambaNova, HuggingFace (free) + Anthropic, OpenAI, Google, OpenRouter, Perplexity, DeepSeek (paid)
- **47+ Models**: Code, Reasoning, Fast, Vision categories
- **API Key Management**: Save, test, validate keys with rate limit check
- **Credit/Quota Detection**: Warns when provider quota is exhausted
- **Editor Model**: Use a cheap model for edits, expensive for reasoning
- **Flags Builder**: Checkboxes for common aider flags
- **Git Auto-Init**: Detects missing git repo, offers one-click init
- **Sessions Log**: History of past launches with re-launch button
- **Provider Status**: Ping all providers, see latency and rate limits
- **Recent Projects**: Quick-launch from recent directories

## Quick Start

### Windows (PowerShell)

```powershell
# Run the installer
.\install.ps1
```

### Manual Install

```bash
cd aider-wizard
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5001` in your browser.

## Requirements

- Python 3.10+
- pip
- aider-chat (`pip install aider-chat`)
- At least one LLM API key

## Free LLM Providers (no credit card)

| Provider | Models | Signup |
|----------|--------|--------|
| **Groq** | Llama 3.3 70B, DeepSeek R1, Vision | [console.groq.com](https://console.groq.com/keys) |
| **Cerebras** | Llama 3.3 70B, DeepSeek R1 | [cloud.cerebras.ai](https://cloud.cerebras.ai/) |
| **SambaNova** | Llama 3.3 70B, DeepSeek R1, Vision | [cloud.sambanova.ai](https://cloud.sambanova.ai/) |
| **HuggingFace** | Qwen Coder 32B, Vision | [huggingface.co](https://huggingface.co/settings/tokens) |

## Files

```
aider-wizard/
  app.py              # Flask app (single file)
  requirements.txt    # Python dependencies
  install.ps1         # Windows installer (PowerShell)
  install.sh          # Linux/Mac installer
  .env                # API keys (auto-created, gitignored)
  recent_projects.json # Recent project dirs
  sessions.json       # Launch history
  prefs.json          # User preferences
```

## License

MIT
