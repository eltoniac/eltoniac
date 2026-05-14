from __future__ import annotations
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough, RunnableLambda, RunnableBranch
from operator import itemgetter

# Configurar caminhos
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
load_dotenv(ROOT / ".env", override=False)

EX_LIB = HERE.parent
if str(EX_LIB) not in sys.path:
    sys.path.insert(0, str(EX_LIB))

from lib_llm_fallback import gemini_model_candidates, make_gemini_chat_with_runtime_fallback

def main():
    if not (os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")):
        raise RuntimeError("Defina GOOGLE_API_KEY no .env na raiz.")

    _prim = (
        os.environ.get("GEMINI_MODEL_EX08")
        or os.environ.get("GEMINI_MODEL")
        or "gemini-2.0-flash"
    ).strip()
    
    candidatos = gemini_model_candidates(primary=_prim)
    llm = make_gemini_chat_with_runtime_fallback(candidatos, temperature=0.25)
    print(f"Modelos (ordem): {' -> '.join(candidatos)}")

    # 1. RunnableParallel
    print("\n--- 1. RunnableParallel ---")
    p_def = ChatPromptTemplate.from_template("Define «{topico}» numa frase, em português europeu.")
    p_pros = ChatPromptTemplate.from_template("Lista **duas** vantagens práticas de «{topico}» em bullets muito curtos.")
    p_cons = ChatPromptTemplate.from_template("Lista **um** risco ou limitação de «{topico}» numa única frase.")

    parallel_tres_vias = RunnableParallel(
        definicao=(RunnablePassthrough() | p_def | llm | StrOutputParser()),
        vantagens=(RunnablePassthrough() | p_pros | llm | StrOutputParser()),
        limitacao=(RunnablePassthrough() | p_cons | llm | StrOutputParser()),
    )

    out = parallel_tres_vias.invoke({"topico": "RunnableParallel no LangChain"})
    for k, v in out.items():
        print(f"--- {k} ---")
        print(v[:400])

    # 2. RunnablePassthrough.assign
    print("\n--- 2. RunnablePassthrough.assign ---")
    def _flatten_para_sintese(d: dict) -> dict:
        p = d.get("paralelo") or {}
        return {
            "topico": d.get("topico", ""),
            "definicao": p.get("definicao", ""),
            "vantagens": p.get("vantagens", ""),
            "limitacao": p.get("limitacao", ""),
        }

    cadeia_enriquecida = (
        RunnablePassthrough.assign(topico=lambda x: (x.get("topico") or "").strip())
        | RunnablePassthrough.assign(paralelo=parallel_tres_vias)
        | RunnableLambda(_flatten_para_sintese)
        | RunnablePassthrough.assign(
            sintese=(
                ChatPromptTemplate.from_template(
                    "Tema: {topico}. Junta numa síntese curta (3 bullets) usando:\n"
                    "- Definição:\n{definicao}\n\n- Vantagens:\n{vantagens}\n\n- Limitação:\n{limitacao}"
                )
                | llm
                | StrOutputParser()
            )
        )
    )

    final = cadeia_enriquecida.invoke({"topico": "orquestração de agentes com LangGraph"})
    print(f"Chaves: {list(final.keys())}")
    print("\n--- síntese ---\n", final.get("sintese", ""))

    # 3. itemgetter
    print("\n--- 3. itemgetter ---")
    prompt_ctx = ChatPromptTemplate.from_messages([
        ("system", "És conciso, em português europeu."),
        ("human", "Contexto: {contexto}\nPergunta: {pergunta}"),
    ])
    chain_itemgetter = (
        {"contexto": itemgetter("contexto"), "pergunta": itemgetter("pergunta")}
        | prompt_ctx | llm | StrOutputParser()
    )
    print(chain_itemgetter.invoke({
        "contexto": "LCEL usa o operador | para compor runnables.",
        "pergunta": "Porque é que o resultado de A | B depende da ordem dos passos?"
    }))

    # 4. RunnableBranch
    print("\n--- 4. RunnableBranch ---")
    p_longo = ChatPromptTemplate.from_template("O texto do utilizador é longo. Resume-o em 2 bullets: {texto}")
    p_curto = ChatPromptTemplate.from_template("O texto é curto. Reformula com uma pergunta de seguimento: {texto}")
    branch_texto = RunnableBranch(
        (RunnableLambda(lambda d: len((d.get("texto") or "")) > 120), p_longo | llm | StrOutputParser()),
        p_curto | llm | StrOutputParser(),
    )
    print("--- curto ---")
    print(branch_texto.invoke({"texto": "LangChain é uma biblioteca Python."}))
    print("--- longo ---")
    print(branch_texto.invoke({"texto": "O LCEL permite compor chains com paralelismo e ramos. " * 5})[:500])

if __name__ == "__main__":
    main()
