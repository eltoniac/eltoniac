import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage
from agent import app_graph
import uuid

st.set_page_config(page_title="Oficina de Motos", page_icon="🏍️", layout="wide")

st.title("🏍️ Oficina de Motos Inteligente")
st.markdown("Bem-vindo ao sistema de atendimento da nossa Oficina! Fale com nosso time de especialistas.")

if "messages" not in st.session_state:
    st.session_state.messages = []

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

# Exibe o histórico
for msg in st.session_state.messages:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.write(msg.content)
    elif isinstance(msg, AIMessage):
        # Diferencia visualmente baseado no nome do agente, se existir
        nome_agente = getattr(msg, "name", "Assistente")
        with st.chat_message("assistant"):
            st.write(f"**{nome_agente}**: {msg.content}")

user_input = st.chat_input("Como posso ajudar?")

if user_input:
    # 1. Mostra a mensagem do usuário
    with st.chat_message("user"):
        st.write(user_input)
    st.session_state.messages.append(HumanMessage(content=user_input))
    
    # 2. Chama o grafo do LangGraph
    with st.status("Processando sua solicitação...", expanded=True) as status:
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        
        # Envia apenas o histórico para o grafo
        inputs = {"messages": st.session_state.messages}
        
        last_message = None
        for update in app_graph.stream(inputs, config=config, stream_mode="updates"):
            for node_name, state_update in update.items():
                if "messages" in state_update and len(state_update["messages"]) > 0:
                    last_message = state_update["messages"][-1]
                    st.write(f"**{node_name}** executou uma ação.")
                
        status.update(label="Concluído!", state="complete", expanded=False)
        
    # 3. Exibe a resposta final do agente especialista que agiu
    if last_message and isinstance(last_message, AIMessage):
        nome_agente = getattr(last_message, "name", "Assistente")
        st.session_state.messages.append(last_message)
        with st.chat_message("assistant"):
            st.write(f"**{nome_agente}**: {last_message.content}")

st.sidebar.markdown("### Membros da Equipe")
st.sidebar.markdown("- 👨‍💼 **Atendente**: Dúvidas Gerais")
st.sidebar.markdown("- 📅 **Agendador**: Marcação de Serviços")
st.sidebar.markdown("- 📝 **Orçamentista**: Orçamentos de Serviços")
st.sidebar.markdown("- 💰 **Financeiro**: Cobranças e Pagamentos")
st.sidebar.markdown("- 👔 **Gerente**: Relatórios")
