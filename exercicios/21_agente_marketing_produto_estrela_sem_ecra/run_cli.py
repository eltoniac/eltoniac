from __future__ import annotations
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Configurar caminhos
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
load_dotenv(ROOT / ".env", override=False)

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from agente_marketing_estrela import criar_grafo_agente_marketing, config_marketing, ultima_resposta_assistente

def main():
    print("--- Iniciando Exercício 21: Agente de Marketing ---")
    
    try:
        agente = criar_grafo_agente_marketing()
        config = config_marketing("cli-ex21")
        
        pergunta = "Desenha uma campanha de marketing completa para o produto estrela do período (o mais vendido em unidades)."
        print(f"\nPergunta: {pergunta}")
        print("Aguardando resposta do agente (isso pode envolver várias chamadas de ferramentas)...\n")
        
        resultado = agente.invoke({"messages": [("user", pergunta)]}, config)
        resposta = ultima_resposta_assistente(resultado)
        
        print("=== RESPOSTA DO AGENTE ===\n")
        print(resposta)
        
    except Exception as e:
        print(f"\nErro ao executar o agente: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
