import os
import sys
from langchain_core.messages import AIMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv('../../.env')

key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
if not key:
    raise RuntimeError("Defina GOOGLE_API_KEY (`.env` na raiz ou variáveis do Docker).")
os.environ.setdefault("GOOGLE_API_KEY", key)

modelo = "gemini-2.5-flash"

print(f"Modelo: {modelo}", flush=True)

try:
    llm = ChatGoogleGenerativeAI(model=modelo, temperature=0.2)
    
    mensagens = [HumanMessage(content="Explica numa frase o que é o LangChain.")]
    r = llm.invoke(mensagens)
    resposta = r.content if isinstance(r.content, str) else str(r.content)
    print("Assistente:", resposta, flush=True)
    
    mensagens.append(AIMessage(content=resposta))
    mensagens.append(HumanMessage(content="Agora resume isso numa só palavra em português."))
    r2 = llm.invoke(mensagens)
    resposta2 = r2.content if isinstance(r2.content, str) else str(r2.content)
    print("Assistente:", resposta2, flush=True)
except Exception as e:
    print(f"Erro: {e}")
