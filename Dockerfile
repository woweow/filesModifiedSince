FROM python:3.11-slim

# Install git
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy application files
COPY . /app

# Expose port
EXPOSE 8080

# Default command to run the server
CMD ["python", "-m", "mcp_tool.server", "0.0.0.0", "8080"]