FROM python:3.10-slim

# Prevent Python from writing bytecode and buffer outputs
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Install essential system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user and group for container runtime security
RUN groupadd -g 1000 atlas && \
    useradd -u 1000 -g atlas -m -s /bin/bash atlas

WORKDIR /atlas

# Install Python dependencies
COPY requirements.txt /atlas/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY ./api /atlas

# Ensure ownership by non-root user
RUN chown -R atlas:atlas /atlas

# Switch to non-root user account
USER atlas

# Default PATH
ENV PATH="/home/atlas/.local/bin:${PATH}"

CMD ["python3", "api/app.py"]
