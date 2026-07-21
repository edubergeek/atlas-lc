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
RUN groupadd -g 1000 atlasuser && \
    useradd -u 1000 -g atlasuser -m -s /bin/bash atlasuser

WORKDIR /scratch/atlas-lc

# Install Python dependencies
COPY requirements.txt /scratch/atlas-lc/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . /scratch/atlas-lc

# Ensure ownership by non-root user
RUN chown -R atlasuser:atlasuser /scratch/atlas-lc

# Switch to non-root user account
USER atlasuser

# Default PATH
ENV PATH="/home/atlasuser/.local/bin:${PATH}"

CMD ["python3", "api/app.py"]
