# Carrega função Start-Stack da biblioteca
. ..\lib_docker_exercicios.ps1

# Para qualquer outro exercício em execução
Start-Stack "24_oficina_motos_langgraph_com_ecra" "docker-compose.yml"

Write-Host "Reconstruindo e iniciando os serviços Docker..."
docker compose up --build -d

Write-Host "Aguardando Streamlit iniciar..."
Start-Sleep -Seconds 5
Write-Host "Streamlit acessível em http://localhost:8501"
