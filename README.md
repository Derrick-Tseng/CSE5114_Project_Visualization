# CSE5114 Project Visualization

Minimal instructions for starting the two services.

## Start with Docker

```bash
docker compose up --build
```

Frontend: `http://localhost:5173`, Backend: `http://localhost:8000`.

## Start manually (dev mode)

```bash
# frontend
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173

# backend (new shell)
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
