#!/bin/bash

# Carrega função start_stack da biblioteca
source ../lib_docker_exercicios.sh

# Para qualquer outro exercício em execução
start_stack "24_oficina_motos_langgraph_com_ecra" "docker-compose.yml"

echo "Reconstruindo e iniciando os serviços Docker..."
docker compose up --build -d

echo "Aguardando Streamlit iniciar..."
sleep 5
echo "Streamlit acessível em http://localhost:8501"
