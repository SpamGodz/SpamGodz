from fastapi import FastAPI

from app.operations import router as operations_router

app = FastAPI(title="SpamGodz")
app.include_router(operations_router)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
