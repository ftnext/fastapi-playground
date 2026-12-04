# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "fastapi>=0.143.0",
#     "opentelemetry-sdk",
#     "uvicorn",
# ]
# ///
from fastapi import FastAPI
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)
from pydantic import BaseModel

tracer_provider = TracerProvider()
tracer_provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))


class Item(BaseModel):
    name: str
    price: float


app = FastAPI(telemetry={"tracer_provider": tracer_provider})


@app.get("/")
async def hello():
    return {"message": "Hello World"}


@app.post("/items/")
async def create_item(item: Item):
    return item


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
