# Windows setup

Use Windows PowerShell or PowerShell 7, Node 22 with npm and Python 3.11 or newer. Development used Python 3.12.10 and Node 22.17.0. Use the interpreter path printed by the first command if several Python installations exist.

~~~powershell
Set-Location -LiteralPath 'D:\hackhyderabad\RivalMind\RivalMind'
python --version
node --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
npm.cmd --prefix frontend ci
~~~

## Start

After installation, the single command below starts the API and Vite in the same terminal. It works without activating a virtual environment or changing PowerShell execution policy.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.start
~~~

Open [the app](http://127.0.0.1:5173) and [the API docs](http://127.0.0.1:8000/docs). Press Ctrl+C in the startup terminal to stop the servers. If an address is already in use, check whether these URLs already work. The [README](README.md) has separate commands for both processes.

## Configure providers privately

~~~powershell
if (!(Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
~~~

Edit .env with your editor. Keep DEMO_MODE=true to rehearse. For a live run set it to false and fill only the provider values you intend to use. Restart the server. Confirm the mode in the header and check Settings → Integrations before sending business data. Never add secrets to VITE_ variables. Shell variables take precedence over .env.

## Browser tests

The test runner uses a dedicated temporary database. It expects the Chrome path below or a Playwright-compatible browser. Override the path when needed.

~~~powershell
$env:CHROME_PATH = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
.\.venv\Scripts\python.exe scripts\browser_tests.py
.\.venv\Scripts\python.exe test_replay.py
~~~

Without Chrome, remove CHROME_PATH and install each runner's browser with the commands below. The legacy script uses Python Playwright and the new app uses Node Playwright.

~~~powershell
Remove-Item Env:CHROME_PATH -ErrorAction SilentlyContinue
.\frontend\node_modules\.bin\playwright.cmd install chromium
.\.venv\Scripts\python.exe -m playwright install chromium
~~~

Run the remaining checks in the [README](README.md). A failed or restricted source is visible in research or coverage. Supply an authorized URL and excerpt via Intelligence Timeline → Add evidence. Studio profiles, reports and schedules are saved in rivalmind.db by default. Back it up with the app stopped.
