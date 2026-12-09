# Painel ANP (Streamlit) + pipeline ETL na mesma imagem.
#   docker build -t anp-painel .
#   docker run -p 8501:8501 anp-painel
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Usuário sem privilégios (uid 1000 = usuário padrão na maioria dos hosts Linux,
# evita problema de permissão no volume ./database)
RUN useradd --create-home --uid 1000 app

# Dependências primeiro: a camada fica em cache enquanto requirements.txt não mudar
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app:app .streamlit/ .streamlit/
COPY --chown=app:app pipeline/ pipeline/
COPY --chown=app:app dashboard/ dashboard/
COPY --chown=app:app app.py .
# Camada analítica já processada (poucos KB): o painel abre sem precisar dos 1,4 GB de CSV
COPY --chown=app:app database/processed/ database/processed/

USER app
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
