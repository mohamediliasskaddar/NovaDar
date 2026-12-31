FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir fastapi uvicorn "scikit-learn" joblib "numpy" "pandas"
COPY api ./api
COPY ml/model.pkl ./ml/model.pkl
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
