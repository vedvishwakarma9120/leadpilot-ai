# Rebuild the LeadPilot walkthrough

Run these commands from the repository root in Windows PowerShell after the main README setup. The renderer uses the Microsoft Zira Desktop voice and Segoe UI. Leave port 3198 free.

```powershell
.\.venv\Scripts\python.exe -m pip install imageio-ffmpeg
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tools\demo\capture.py
.\tools\demo\render.ps1
.\.venv\Scripts\python.exe tools\demo\assemble.py
```

Run each step only after the previous one succeeds. Capture sends synthetic enquiries to Groq using the configured key and writes to a separate SQLite database. Check the captured scores against the narration before publishing, since live responses can vary.

Rendering and encoding replace generated files in `.demo-build/`. The finished video is `.demo-build/LeadPilot.mp4`. Publishing to GitHub Releases is separate.
