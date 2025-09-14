@echo off
REM EXPENSO Backend Startup Script for Windows

echo 🚀 Starting EXPENSO Backend...

REM Check if virtual environment exists
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📥 Installing dependencies...
pip install -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo ⚠️  Warning: .env file not found. Please create one from .env.example
    echo    Copy .env.example to .env and update the values
)

REM Generate Prisma client
echo 🔨 Generating Prisma client...
prisma generate

REM Run database migrations
echo 🗄️  Running database migrations...
prisma db push

REM Start the server
echo 🌟 Starting FastAPI server...
python main.py

pause

