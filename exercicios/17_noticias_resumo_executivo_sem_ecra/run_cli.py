from __future__ import annotations
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd

# Configurar caminhos para importar noticias_agentes
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
load_dotenv(ROOT / ".env", override=False)

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from noticias_agentes import executar_pipeline_noticias

def main():
    CONSULTA = os.environ.get("EX17_CONSULTA", "notícias de hoje Portugal economia política sociedade")
    print(f"--- Iniciando Exercício 17 ---")
    print(f"Consulta: {CONSULTA}")
    
    try:
        resultado = executar_pipeline_noticias(CONSULTA)
        
        print("\n=== Boletim (Pydantic -> JSON) ===")
        print(resultado["boletim"].model_dump_json(indent=2))
        
        print("\n=== Indicadores ===")
        ind = resultado["indicadores"]
        print(pd.DataFrame([ind.model_dump()]).to_string(index=False))
        
        print("\n=== Resumo executivo (Pydantic) ===")
        print(resultado["resumo_executivo_estruturado"].model_dump_json(indent=2))
        
        print("\n=== Resumo executivo (Markdown) ===")
        print(resultado["resumo_executivo_markdown"])
        
    except Exception as e:
        print(f"\nErro ao executar o pipeline: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
