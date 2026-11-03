from fastapi import FastAPI, HTTPException
from .analyzer import analyze_repository
from .schemas import AnalyzeRequest, AnalysisReport

app = FastAPI(
    title="REA — Reverse Engineering Agent",
    version="0.1.0",
    description="Phase 1: static repository inventory and metadata analysis. Target code is never executed.",
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "rea", "phase": 1}

@app.post("/analyze", response_model=AnalysisReport)
def analyze(request: AnalyzeRequest):
    try:
        return analyze_repository(request.path, max_file_mb=request.max_file_mb)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Repository path does not exist.")
    except PermissionError:
        raise HTTPException(status_code=403, detail="REA does not have permission to read this path.")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except OSError as exc:
        raise HTTPException(status_code=400, detail=f"Could not analyse repository: {exc}")
