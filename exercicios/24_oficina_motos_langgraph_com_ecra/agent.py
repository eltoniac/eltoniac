import os
import json
import operator
from typing import Annotated, Literal, TypedDict, Sequence
from datetime import datetime
from dotenv import load_dotenv

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent
from langchain_google_genai import ChatGoogleGenerativeAI

from pydantic import BaseModel, Field
import chromadb
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import das tabelas
from setup_db import Cliente, Servico, Orcamento, Cobranca

load_dotenv()

# Configuração do Banco de Dados
engine = create_engine('postgresql://oficina_user:oficina_password@db:5432/oficina_motos')
SessionLocal = sessionmaker(bind=engine)

# Configuração do ChromaDB
db_path = os.path.join(os.path.dirname(__file__), "chroma_db")
chroma_client = chromadb.PersistentClient(path=db_path)
faq_collection = chroma_client.get_or_create_collection("faq_oficina")

# Configuração do LLM
llm = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    temperature=0
)

# ==========================================
# Ferramentas (Tools)
# ==========================================

# -- Atendente --
def buscar_faq(pergunta: str) -> str:
    """Busca respostas para dúvidas frequentes da oficina (horários, preços base, políticas)."""
    resultados = faq_collection.query(
        query_texts=[pergunta],
        n_results=2
    )
    if resultados and resultados['documents'] and len(resultados['documents'][0]) > 0:
        return "Informações encontradas: " + " | ".join(resultados['documents'][0])
    return "Não encontrei informações específicas sobre isso na base de conhecimento."

# -- Agendador --
def buscar_cliente_por_nome(nome: str) -> str:
    """Busca clientes cadastrados na oficina pelo nome. Retorna o ID do cliente, nome, moto e placa."""
    session = SessionLocal()
    try:
        clientes = session.query(Cliente).filter(Cliente.nome.ilike(f"%{nome}%")).all()
        if not clientes:
            return f"Nenhum cliente encontrado com o nome '{nome}'."
        resultado = [f"ID: {c.id}, Nome: {c.nome}, Moto: {c.modelo_moto}, Placa: {c.placa}" for c in clientes]
        return "\n".join(resultado)
    finally:
        session.close()

def agendar_servico(cliente_id: int, descricao: str, data: str) -> str:
    """Agenda um serviço para um cliente existente. A data deve ser no formato YYYY-MM-DD HH:MM."""
    session = SessionLocal()
    try:
        cliente = session.query(Cliente).get(cliente_id)
        if not cliente:
            return "Erro: Cliente não encontrado."
        novo_servico = Servico(cliente_id=cliente_id, descricao=descricao, data_agendamento=data, status="agendado")
        session.add(novo_servico)
        session.commit()
        return f"Serviço '{descricao}' agendado com sucesso para {cliente.nome} no dia {data}. ID do serviço: {novo_servico.id}."
    except Exception as e:
        session.rollback()
        return f"Erro ao agendar serviço: {str(e)}"
    finally:
        session.close()

# -- Orçamentista --
def listar_servicos_agendados() -> str:
    """Lista todos os serviços que estão apenas 'agendados' e precisam de orçamento."""
    session = SessionLocal()
    try:
        servicos = session.query(Servico).filter(Servico.status == 'agendado').all()
        if not servicos:
            return "Nenhum serviço pendente de orçamento."
        resultado = []
        for s in servicos:
            cliente = session.query(Cliente).get(s.cliente_id)
            resultado.append(f"Serviço ID: {s.id} | Cliente: {cliente.nome} ({cliente.modelo_moto}) | Descrição: {s.descricao} | Data: {s.data_agendamento}")
        return "\n".join(resultado)
    finally:
        session.close()

def criar_orcamento(servico_id: int, valor_pecas: float, valor_mao_obra: float) -> str:
    """Cria um orçamento para um serviço agendado."""
    session = SessionLocal()
    try:
        servico = session.query(Servico).get(servico_id)
        if not servico:
            return "Erro: Serviço não encontrado."
        if servico.status != 'agendado':
            return f"Erro: Serviço está com status '{servico.status}', não pode receber orçamento agora."
        
        total = valor_pecas + valor_mao_obra
        orcamento = Orcamento(servico_id=servico_id, valor_pecas=valor_pecas, valor_mao_obra=valor_mao_obra, total=total)
        servico.status = "em_orcamento"
        
        session.add(orcamento)
        session.commit()
        return f"Orçamento criado com sucesso. ID Orçamento: {orcamento.id} | Total: R$ {total:.2f}. Aguardando aprovação."
    except Exception as e:
        session.rollback()
        return f"Erro ao criar orçamento: {str(e)}"
    finally:
        session.close()

def aprovar_orcamento(orcamento_id: int) -> str:
    """Aprova um orçamento previamente criado."""
    session = SessionLocal()
    try:
        orcamento = session.query(Orcamento).get(orcamento_id)
        if not orcamento:
            return "Erro: Orçamento não encontrado."
        
        servico = session.query(Servico).get(orcamento.servico_id)
        
        orcamento.aprovado = True
        servico.status = "aprovado"
        session.commit()
        return f"Orçamento {orcamento_id} aprovado com sucesso! O serviço {servico.id} agora está pronto para execução/cobrança."
    except Exception as e:
        session.rollback()
        return f"Erro ao aprovar orçamento: {str(e)}"
    finally:
        session.close()

# -- Financeiro --
def gerar_cobranca(servico_id: int) -> str:
    """Gera uma cobrança para um serviço aprovado."""
    session = SessionLocal()
    try:
        servico = session.query(Servico).get(servico_id)
        if not servico or servico.status != 'aprovado':
            return "Erro: Serviço não encontrado ou não aprovado."
        
        orcamento = session.query(Orcamento).filter(Orcamento.servico_id == servico_id, Orcamento.aprovado == True).first()
        if not orcamento:
            return "Erro: Nenhum orçamento aprovado encontrado para este serviço."
            
        cobranca = Cobranca(servico_id=servico_id, valor=orcamento.total, status_pagamento="pendente")
        session.add(cobranca)
        session.commit()
        return f"Cobrança gerada. ID Cobrança: {cobranca.id} | Valor: R$ {cobranca.valor:.2f} | Status: {cobranca.status_pagamento}"
    except Exception as e:
        session.rollback()
        return f"Erro ao gerar cobrança: {str(e)}"
    finally:
        session.close()

def pagar_cobranca(cobranca_id: int) -> str:
    """Registra o pagamento de uma cobrança pendente e conclui o serviço."""
    session = SessionLocal()
    try:
        cobranca = session.query(Cobranca).get(cobranca_id)
        if not cobranca:
            return "Erro: Cobrança não encontrada."
        
        cobranca.status_pagamento = "pago"
        servico = session.query(Servico).get(cobranca.servico_id)
        if servico:
            servico.status = "concluido"
            
        session.commit()
        return f"Cobrança {cobranca_id} paga com sucesso! Serviço {servico.id if servico else ''} concluído."
    except Exception as e:
        session.rollback()
        return f"Erro ao pagar cobrança: {str(e)}"
    finally:
        session.close()

# -- Gerente --
def relatorio_gerencial() -> str:
    """Gera um relatório consolidado com a quantidade de serviços e totais financeiros."""
    session = SessionLocal()
    try:
        total_clientes = session.query(Cliente).count()
        total_servicos = session.query(Servico).count()
        servicos_pendentes = session.query(Servico).filter(Servico.status != 'concluido').count()
        
        cobrancas = session.query(Cobranca).all()
        faturamento_pendente = sum(c.valor for c in cobrancas if c.status_pagamento == 'pendente')
        faturamento_pago = sum(c.valor for c in cobrancas if c.status_pagamento == 'pago')
        
        relatorio = (
            f"=== Relatório Gerencial ===\n"
            f"Total de Clientes: {total_clientes}\n"
            f"Total de Serviços Cadastrados: {total_servicos}\n"
            f"Serviços em Andamento: {servicos_pendentes}\n"
            f"Faturamento Pendente (a receber): R$ {faturamento_pendente:.2f}\n"
            f"Faturamento Realizado (pago): R$ {faturamento_pago:.2f}\n"
        )
        return relatorio
    finally:
        session.close()

# ==========================================
# Definição dos Agentes Especialistas
# ==========================================

atendente_agent = create_react_agent(llm, tools=[buscar_faq], prompt="Você é o Atendente da oficina de motos. Responda educadamente dúvidas sobre horários, preços base e políticas usando as informações da base de conhecimento (faq).")
agendador_agent = create_react_agent(llm, tools=[buscar_cliente_por_nome, agendar_servico], prompt="Você é o Agendador. Seu objetivo é ajudar a encontrar clientes pelo nome e agendar serviços. Peça a data e a descrição caso faltem.")
orcamentista_agent = create_react_agent(llm, tools=[listar_servicos_agendados, criar_orcamento, aprovar_orcamento], prompt="Você é o Orçamentista. Seu papel é listar serviços agendados, criar orçamentos detalhados (peças e mão de obra) e aprovar orçamentos mediante confirmação do usuário.")
financeiro_agent = create_react_agent(llm, tools=[gerar_cobranca, pagar_cobranca], prompt="Você é o Financeiro. Seu papel é gerar cobranças para serviços aprovados e dar baixa (pagar) cobranças pendentes.")
gerente_agent = create_react_agent(llm, tools=[relatorio_gerencial], prompt="Você é o Gerente. Seu papel é apresentar relatórios de faturamento e andamento dos serviços.")

# ==========================================
# Agente de Orquestração (Supervisor)
# ==========================================

membros = ["Atendente", "Agendador", "Orcamentista", "Financeiro", "Gerente"]

system_prompt = (
    "Você é o Supervisor e Agente de Orquestração da Oficina de Motos. "
    "Sua função é gerenciar a conversa entre o usuário e os seguintes especialistas:\n"
    f"{', '.join(membros)}.\n"
    "Com base na requisição do usuário, determine qual especialista deve agir a seguir.\n"
    "Se o pedido puder ser respondido com um simples 'olá' ou se a tarefa já estiver concluída e não for necessária ação de nenhum especialista, responda 'FINISH'."
)

class Route(BaseModel):
    next: Literal["Atendente", "Agendador", "Orcamentista", "Financeiro", "Gerente", "FINISH"] = Field(
        description="O próximo agente a agir ou FINISH para encerrar o fluxo."
    )

prompt_router = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    MessagesPlaceholder(variable_name="messages"),
    ("system", "Dada a conversa acima, quem deve agir a seguir? Escolha um dos membros ou FINISH.")
])

supervisor_chain = prompt_router | llm.with_structured_output(Route)

# ==========================================
# Definição do Grafo LangGraph
# ==========================================

class State(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    next: str

def supervisor_node(state: State) -> dict:
    rota = supervisor_chain.invoke({"messages": state["messages"]})
    return {"next": rota.next}

def agent_node(state, agent, name):
    result = agent.invoke({"messages": state["messages"]})
    # Extrai a última mensagem (a resposta do agente) e dizemos quem enviou
    msg = result["messages"][-1]
    return {"messages": [AIMessage(content=msg.content, name=name)]}

def node_atendente(state: State): return agent_node(state, atendente_agent, "Atendente")
def node_agendador(state: State): return agent_node(state, agendador_agent, "Agendador")
def node_orcamentista(state: State): return agent_node(state, orcamentista_agent, "Orcamentista")
def node_financeiro(state: State): return agent_node(state, financeiro_agent, "Financeiro")
def node_gerente(state: State): return agent_node(state, gerente_agent, "Gerente")

workflow = StateGraph(State)

workflow.add_node("Supervisor", supervisor_node)
workflow.add_node("Atendente", node_atendente)
workflow.add_node("Agendador", node_agendador)
workflow.add_node("Orcamentista", node_orcamentista)
workflow.add_node("Financeiro", node_financeiro)
workflow.add_node("Gerente", node_gerente)

workflow.add_edge(START, "Supervisor")

for membro in membros:
    workflow.add_edge(membro, "Supervisor")

workflow.add_conditional_edges(
    "Supervisor",
    lambda state: state["next"],
    {
        "Atendente": "Atendente",
        "Agendador": "Agendador",
        "Orcamentista": "Orcamentista",
        "Financeiro": "Financeiro",
        "Gerente": "Gerente",
        "FINISH": END
    }
)

app_graph = workflow.compile()
