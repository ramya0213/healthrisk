@echo off
echo ==============================================
echo   🚀 Starting Health Prediction System...
echo ==============================================

echo [1/4] Starting Cardiovascular python service on port 5001...
start "Cardiovascular Service" cmd /k "cd cardivascular && python app.py"

echo [2/4] Starting Diabetic python service on port 5002...
start "Diabetic Service" cmd /k "cd Diabetic && python app.py"

echo [3/4] Starting Express Backend Server on port 5003...
start "Express Backend" cmd /k "cd server && npm start"

echo [4/4] Starting React Frontend on port 3000...
start "React Frontend" cmd /k "npm start"

echo ==============================================
echo   ✅ All services triggered in separate windows!
echo   Close their respective windows to stop them.
echo ==============================================
pause
