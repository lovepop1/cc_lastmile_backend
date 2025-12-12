# 1. Base Image: Lightweight Python
FROM python:3.9-slim

# 2. System Dependencies (Required for psycopg2 and system tools)
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 3. Work Directory
WORKDIR /app

# 4. Install Python Dependencies
# We copy this first to leverage Docker Cache (faster rebuilds)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the Application Code
# This copies everything (services, config, protos) into the container
COPY . .

# 6. Environment Setup
# Ensures Python can find modules starting from the /app directory
ENV PYTHONPATH=/app

# 7. Default Command
# We leave this generic. We will override this in Kubernetes
# to run specific services (e.g., "python services/user/server.py")
CMD ["python", "--version"]