#!/bin/bash
# ============================================================================
# QUICK START SCRIPT
# AI Recruitment Interviewer SaaS - Deploy in 5 minutes
# ============================================================================

set -e

echo "🚀 AI Recruitment Interviewer SaaS - Quick Start"
echo "=================================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# ============================================================================
# STEP 1: Check Prerequisites
# ============================================================================

echo -e "${YELLOW}[1/6]${NC} Checking prerequisites..."

check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}✗${NC} $2 is not installed"
        exit 1
    fi
    echo -e "${GREEN}✓${NC} $2 found"
}

check_command "docker" "Docker"
check_command "docker-compose" "Docker Compose"
check_command "python3" "Python 3"
check_command "git" "Git"

# ============================================================================
# STEP 2: Setup Environment
# ============================================================================

echo ""
echo -e "${YELLOW}[2/6]${NC} Setting up environment..."

if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${GREEN}✓${NC} Created .env file (please edit with your API keys)"
    
    # Prompt for essential API key
    echo ""
    echo -e "${YELLOW}Enter your Anthropic API key (get from https://console.anthropic.com):${NC}"
    read -s ANTHROPIC_KEY
    
    if [ ! -z "$ANTHROPIC_KEY" ]; then
        sed -i "s/sk-ant-v1-XXXXXXXXXXXXXXXXXXXXX/$ANTHROPIC_KEY/" .env
        echo -e "${GREEN}✓${NC} API key configured"
    fi
else
    echo -e "${GREEN}✓${NC} .env file already exists"
fi

# ============================================================================
# STEP 3: Start Docker Containers
# ============================================================================

echo ""
echo -e "${YELLOW}[3/6]${NC} Starting Docker containers..."

docker-compose up -d

# Wait for services to be ready
echo -e "${YELLOW}Waiting for services to be healthy...${NC}"
sleep 10

# Check PostgreSQL
if docker exec ai_recruit_db pg_isready -U recruit_user -d ai_recruitment &>/dev/null; then
    echo -e "${GREEN}✓${NC} PostgreSQL is ready"
else
    echo -e "${RED}✗${NC} PostgreSQL failed to start"
    echo "Check logs with: docker logs ai_recruit_db"
    exit 1
fi

# ============================================================================
# STEP 4: Initialize Database
# ============================================================================

echo ""
echo -e "${YELLOW}[4/6]${NC} Initializing database..."

# Copy schema file to container and execute
docker cp database_schema.sql ai_recruit_db:/tmp/schema.sql

docker exec ai_recruit_db psql \
    -U recruit_user \
    -d ai_recruitment \
    -f /tmp/schema.sql

echo -e "${GREEN}✓${NC} Database schema initialized"

# ============================================================================
# STEP 5: Verify Services
# ============================================================================

echo ""
echo -e "${YELLOW}[5/6]${NC} Verifying services..."

# Check backend
if curl -s http://localhost:8000/health &>/dev/null; then
    echo -e "${GREEN}✓${NC} Backend is running (http://localhost:8000)"
else
    echo -e "${YELLOW}⚠${NC} Backend is starting, wait a moment..."
    sleep 5
    if curl -s http://localhost:8000/health &>/dev/null; then
        echo -e "${GREEN}✓${NC} Backend is running (http://localhost:8000)"
    else
        echo -e "${RED}✗${NC} Backend failed to start"
        echo "Check logs with: docker logs ai_recruit_backend"
    fi
fi

# ============================================================================
# STEP 6: Display Information
# ============================================================================

echo ""
echo -e "${YELLOW}[6/6]${NC} Deployment complete!"
echo ""

echo -e "${GREEN}🎉 SUCCESS!${NC}"
echo ""
echo "Your AI Recruitment SaaS is ready:"
echo ""
echo -e "  ${GREEN}Backend API:${NC} http://localhost:8000"
echo -e "  ${GREEN}API Docs:${NC}    http://localhost:8000/api/docs"
echo -e "  ${GREEN}Frontend:${NC}     http://localhost:3000 (when running)"
echo ""
echo "Essential endpoints:"
echo "  POST   /api/jobs              - Create job"
echo "  GET    /api/jobs              - List jobs"
echo "  GET    /health                - Health check"
echo ""
echo "Database:"
echo -e "  ${GREEN}Host:${NC}       localhost"
echo -e "  ${GREEN}Port:${NC}       5432"
echo -e "  ${GREEN}User:${NC}       recruit_user"
echo -e "  ${GREEN}Database:${NC}   ai_recruitment"
echo ""
echo "Useful Docker commands:"
echo "  docker logs ai_recruit_backend     - Backend logs"
echo "  docker logs ai_recruit_db          - Database logs"
echo "  docker-compose down                 - Stop all services"
echo "  docker-compose up -d                - Start all services"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your API keys if you didn't enter them above"
echo "  2. Check http://localhost:8000/api/docs for API documentation"
echo "  3. Read README.md for detailed setup instructions"
echo "  4. Start the frontend: cd frontend && npm run dev"
echo ""
echo -e "${YELLOW}Database migrations:${NC}"
echo "  docker exec ai_recruit_backend python -c \"from sqlalchemy import create_engine; engine = create_engine(os.getenv('DATABASE_URL')); engine.echo = True\""
echo ""

# ============================================================================
# OPTIONAL: Menu
# ============================================================================

echo ""
echo "What would you like to do next?"
echo "  1) View backend logs"
echo "  2) View database logs"
echo "  3) Open API documentation"
echo "  4) Check database"
echo "  5) Exit"
echo ""
read -p "Choose (1-5): " choice

case $choice in
    1)
        docker logs -f ai_recruit_backend
        ;;
    2)
        docker logs -f ai_recruit_db
        ;;
    3)
        if command -v open &> /dev/null; then
            open http://localhost:8000/api/docs
        elif command -v xdg-open &> /dev/null; then
            xdg-open http://localhost:8000/api/docs
        else
            echo "Open manually: http://localhost:8000/api/docs"
        fi
        ;;
    4)
        docker exec -it ai_recruit_db psql -U recruit_user -d ai_recruitment
        ;;
    5)
        echo "All set! Your services are running in the background."
        ;;
    *)
        echo "Invalid choice"
        ;;
esac

echo ""
echo -e "${GREEN}Happy recruiting! 🚀${NC}"
