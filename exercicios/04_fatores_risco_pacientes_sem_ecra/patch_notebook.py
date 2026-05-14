import json

notebook_path = 'exercicio_4_sem_ecra.ipynb'

with open(notebook_path, 'r', encoding='utf-8') as f:
    nb = json.load(f)

for cell in nb.get('cells', []):
    if cell.get('cell_type') == 'code':
        source = cell.get('source', [])
        for i, line in enumerate(source):
            line = line.replace('_DEFAULT = "deepseek-chat"', '_DEFAULT = "gemini-2.5-flash"')
            line = line.replace('_DEEPSEEK_USADO: str | None = None', '_GEMINI_USADO: str | None = None')
            line = line.replace('os.environ.get("DEEPSEEK_MODEL")', 'os.environ.get("GEMINI_MODEL")')
            line = line.replace('_DEEPSEEK_USADO if _DEEPSEEK_USADO else _modelo()', '_GEMINI_USADO if _GEMINI_USADO else _modelo()')
            line = line.replace('def _api_base() -> str:\\n",', '')
            line = line.replace('    return (os.environ.get("DEEPSEEK_API_BASE") or "https://api.deepseek.com").strip().rstrip("/")\\n",', '')
            line = line.replace('os.environ.get("DEEPSEEK_API_KEY")', 'os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")')
            line = line.replace('raise RuntimeError("Defina DEEPSEEK_API_KEY (`.env` na raiz ou Docker).")', 'raise RuntimeError("Defina GOOGLE_API_KEY ou GEMINI_API_KEY (`.env` na raiz ou Docker).")')
            line = line.replace('global _DEEPSEEK_USADO', 'global _GEMINI_USADO')
            line = line.replace('from lib_llm_fallback import deepseek_model_candidates, make_deepseek_chat_with_runtime_fallback', 'from lib_llm_fallback import gemini_model_candidates, make_gemini_chat_with_runtime_fallback')
            line = line.replace('nomes = deepseek_model_candidates(_modelo())', 'nomes = gemini_model_candidates(primary=_modelo())')
            line = line.replace('_DEEPSEEK_USADO = " → ".join(nomes)', '_GEMINI_USADO = " → ".join(nomes)')
            line = line.replace('return make_deepseek_chat_with_runtime_fallback(', 'return make_gemini_chat_with_runtime_fallback(')
            line = line.replace('api_key=key,', 'google_api_key=key,')
            line = line.replace('base_url=_api_base(),\\n",', '')
            line = line.replace('Modelo DeepSeek (env): {_modelo()} | após fallback: ver após build_graph() — {_DEEPSEEK_USADO', 'Modelo Gemini (env): {_modelo()} | após fallback: ver após build_graph() — {_GEMINI_USADO')
            source[i] = line
        
        # specific manual cleanup for lines that become empty from _api_base removal
        source = [line for line in source if line not in ('\\n",', '\n",') or not any('_api_base' in l for l in source)] 
        
        cell['source'] = source

with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)
