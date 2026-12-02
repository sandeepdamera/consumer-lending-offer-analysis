# Contributing (local workflow in Cursor)

GitHub is the source of truth for this portfolio project. Use this folder for edits and verification; push changes through pull requests.

## Branch workflow

1. **Sync `main`**

   ```powershell
   Set-Location "c:\Users\damer\Downloads\Consumer_Lending_Offer_Analysis"
   git fetch origin
   git checkout main
   git pull origin main
   ```

2. **Create a feature branch**

   ```powershell
   git checkout -b feature/your-short-description
   ```

3. **Set up or refresh the environment** (after dependency changes)

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -c requirements-tested.txt -r requirements-app.txt -e .
   cd frontend
   npm install
   cd ..
   ```

4. **Make changes** in Cursor and run checks:

   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -s tests -v
   .\.venv\Scripts\python.exe -m lending_analysis validate
   cd frontend
   npm run build
   npm run test:e2e
   cd ..
   ```

5. **Commit and push**

   ```powershell
   git add -A
   git status
   git commit -m "Describe why the change matters"
   git push -u origin feature/your-short-description
   ```

6. **Open a pull request** on GitHub into `main`. Wait for CI (Python tests + frontend build) before merging.

## Local app smoke test

```powershell
.\scripts\Start-LendingAnalytics.ps1
```

Visit http://127.0.0.1:5173/ and stop with **Ctrl+C**.

## What not to commit

- `.venv/`, `node_modules/`, `frontend/dist/`, `outputs/`, `data/raw/`, `data/lending_analytics.db`, secrets (`.env`)