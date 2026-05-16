FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Instalação do compilador C para dependências que exigem compilação
RUN apt-get update && apt-get install -y gcc libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
  && pip install --no-cache-dir -r requirements.txt

COPY setup_db.py agent.py streamlit_app.py ./

EXPOSE 8501

# Cria o setup_db se não existir e depois inicia o streamlit
CMD ["sh", "-c", "python setup_db.py && streamlit run streamlit_app.py --server.address=0.0.0.0 --server.port=8501"]
