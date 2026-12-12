FROM python:3.12-slim
WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY tests/ ./tests/
CMD ["pytest", "-q", "--junitxml=/results/selenium-results.xml", "tests"]
