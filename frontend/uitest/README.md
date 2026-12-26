# Phase 9 UI system tests

These tests open the real React app in a simulated browser (jsdom), start their own FastAPI backend with a
throw-away database, and execute test cases TC-01 to TC-20 through the screens. They do NOT touch plansmart.db.

One-time setup (in `frontend`):

    npm install -D vitest jsdom @testing-library/react @testing-library/user-event @testing-library/dom

Run (PowerShell, from `frontend`; adjust the two paths):

    $env:P9_PYTHON = "..\backend\venv\Scripts\python.exe"
    $env:P9_BACKEND = (Resolve-Path "..\backend").Path
    npx vitest run uitest/phase9.test.jsx

Results are appended to `p9_ui.jsonl` in your temp folder. Port 8000 must be free (stop your own backend first).
Limits: jsdom has no real screen, so layout, colours, responsive behaviour and chart drawing must be checked by hand.
