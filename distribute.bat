@echo off
echo Packaging Voice Assistant...

REM Create distribution folder
if not exist "dist\VoiceAssistant" mkdir "dist\VoiceAssistant"

REM Copy necessary files
xcopy "dist\VoiceAssistant.exe" "dist\VoiceAssistant\" /Y
xcopy "templates" "dist\VoiceAssistant\templates\" /E /I /Y
xcopy "README.md" "dist\VoiceAssistant\" /Y

REM Create README if it doesn't exist
echo Voice Assistant > "dist\VoiceAssistant\README.md"
echo. >> "dist\VoiceAssistant\README.md"
echo 1. Make sure Tesseract-OCR is installed >> "dist\VoiceAssistant\README.md"
echo 2. Run VoiceAssistant.exe >> "dist\VoiceAssistant\README.md"
echo 3. Say "Jarvis" to activate >> "dist\VoiceAssistant\README.md"

REM Create ZIP file
cd dist
powershell Compress-Archive -Path VoiceAssistant -DestinationPath VoiceAssistant.zip -Force
cd ..

echo Distribution package created!
pause 