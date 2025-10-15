# ================================
# Content Bot - Dockerfile
# ================================

# Use an official Python runtime
FROM python:3.11-slim

# Set environment variables to optimize Python behavior
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=3000

# Set working directory
WORKDIR /app

# Install system dependencies (for reportlab, BeautifulSoup, etc.)
RUN apt-get update && apt-get install -y \
    build-essential \
    libffi-dev \
    libjpeg-dev \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . /app

# Install dependencies
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Expose the port for Render
EXPOSE 3000

# Start your Slack bot
CMD ["python", "bot.py"]
