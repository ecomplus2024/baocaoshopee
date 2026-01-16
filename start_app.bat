@echo off
echo Starting Backend...
start "Backend" cmd /k "cd backend && venv\Scripts\uvicorn main:app --port 8090 --reload"

echo Starting Frontend...
start "Frontend" cmd /k "cd frontend && npm run dev"

echo Shopee Reporter is starting...
echo Frontend: http://localhost:5173
echo Backend: http://localhost:8090/docs
