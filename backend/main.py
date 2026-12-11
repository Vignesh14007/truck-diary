from fastapi import FastAPI

app = FastAPI(title="TruckDiary API")


@app.get("/health")
def health():
    return {"status": "ok"}
