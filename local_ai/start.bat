@echo off
rem Starts the local AI. Keep this window open while using the website.
if not defined LOCAL_AI_HOME set "LOCAL_AI_HOME=%~dp0..\..\local-ai"
"%LOCAL_AI_HOME%\.venv\Scripts\python.exe" "%~dp0server.py"
pause
