FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir streamlit plotly pandas psycopg2-binary pydantic python-dotenv
COPY bi ./bi
COPY assistant ./assistant
COPY ingestion ./ingestion
EXPOSE 8501
CMD ["streamlit", "run", "bi/app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
