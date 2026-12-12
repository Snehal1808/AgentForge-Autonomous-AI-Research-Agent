import os
from dotenv import load_dotenv

load_dotenv()

# Local-first defaults: no paid API keys.
LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'ollama').strip().lower()
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434').rstrip('/')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')
REQUEST_TIMEOUT = int(os.getenv('OLLAMA_TIMEOUT', '180'))
