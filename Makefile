.PHONY: dev build install test run-backend run-frontend

# One command to run both backend and frontend servers simultaneously
dev:
	@echo "Starting ForgeAI Monorepo (Backend on :8000, Frontend on :3000)..."
	@trap 'kill 0' EXIT; \
	(cd backend && .venv/bin/uvicorn server:app --reload --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

# Install dependencies for both backend and frontend
install:
	@echo "Installing backend dependencies..."
	@cd backend && python3 -m venv .venv && .venv/bin/pip install --upgrade pip && .venv/bin/pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	@cd frontend && npm install

# Run automated backend tests
test:
	@echo "Running backend unit tests..."
	@cd backend && .venv/bin/pytest tests/unit/ -v

# Build frontend production bundle
build:
	@echo "Building frontend production assets..."
	@cd frontend && npm run build
