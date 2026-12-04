# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "fastapi>=0.143.0",
#     "opentelemetry-exporter-otlp-proto-http",
#     "uvicorn",
# ]
# ///
import os

from fastapi import FastAPI
from pydantic import BaseModel

os.environ.setdefault("FASTAPI_OTEL_AUTO_CONFIGURE", "true")
os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
os.environ.setdefault("OTEL_SERVICE_NAME", "fastapi-playground")


class Item(BaseModel):
    name: str
    price: float


app = FastAPI()


@app.get("/")
async def hello():
    return {"message": "Hello World"}


@app.post("/items/")
async def create_item(item: Item):
    return item


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
