#!/bin/bash
#
# NewsAggregator Development Server Startup Script
# This script starts both the FastAPI backend and the Vite frontend dev server.
#
# Usage:
#   ./start-dev.sh           # Start both servers
#   ./start-dev.sh backend   # Start only the backend
#   ./start-dev.sh frontend  # Start only the frontend
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Configuration
BACKEND_PORT=8000
FRONTEND_PORT=3001
VENV_DIR="$SCRIPT_DIR/venv"

echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║     NewsAggregator Development Server      ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}⚠️  Virtual environment not found. Creating one...${NC}"
    python3 -m venv "$VENV_DIR"
    source "$VENV_DIR/bin/activate"
    pip install -r "$SCRIPT_DIR/requirements.txt"
else
    source "$VENV_DIR/bin/activate"
fi

# Check for OPENAI_API_KEY
if [ -z "$OPENAI_API_KEY" ]; then
    echo -e "${YELLOW}⚠️  Warning: OPENAI_API_KEY environment variable is not set.${NC}"
    echo -e "${YELLOW}   The agent workflow will fail without it.${NC}"
    echo -e "${YELLOW}   Set it with: export OPENAI_API_KEY='your-key'${NC}"
    echo ""
fi

# Function to start the backend
start_backend() {
    echo -e "${GREEN}🚀 Starting FastAPI backend on port $BACKEND_PORT...${NC}"
    cd "$SCRIPT_DIR/src"
    uvicorn api:app --reload --host 0.0.0.0 --port $BACKEND_PORT
}

# Function to start the frontend
start_frontend() {
    echo -e "${GREEN}🚀 Starting Vite frontend on port $FRONTEND_PORT...${NC}"
    cd "$SCRIPT_DIR/ui"
    
    # Check if node_modules exists
    if [ ! -d "node_modules" ]; then
        echo -e "${YELLOW}📦 Installing frontend dependencies...${NC}"
        npm install
    fi
    
    npm run dev
}

# Function to start both
start_both() {
    echo -e "${GREEN}🚀 Starting both backend and frontend...${NC}"
    echo -e "${BLUE}   Backend: http://localhost:$BACKEND_PORT${NC}"
    echo -e "${BLUE}   Frontend: http://localhost:$FRONTEND_PORT${NC}"
    echo ""
    
    # Start backend in background
    cd "$SCRIPT_DIR/src"
    uvicorn api:app --reload --host 0.0.0.0 --port $BACKEND_PORT &
    BACKEND_PID=$!
    
    # Give backend time to start
    sleep 2
    
    # Start frontend
    cd "$SCRIPT_DIR/ui"
    if [ ! -d "node_modules" ]; then
        echo -e "${YELLOW}📦 Installing frontend dependencies...${NC}"
        npm install
    fi
    
    npm run dev &
    FRONTEND_PID=$!
    
    echo ""
    echo -e "${GREEN}✅ Both servers are running!${NC}"
    echo -e "${BLUE}   Open http://localhost:$FRONTEND_PORT in your browser${NC}"
    echo ""
    echo -e "${YELLOW}Press Ctrl+C to stop both servers${NC}"
    
    # Handle Ctrl+C to kill both processes
    trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
    
    # Wait for both processes
    wait
}

# Parse command line arguments
case "${1:-both}" in
    backend)
        start_backend
        ;;
    frontend)
        start_frontend
        ;;
    both)
        start_both
        ;;
    *)
        echo "Usage: $0 {backend|frontend|both}"
        exit 1
        ;;
esac
