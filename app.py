import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse
from health import check_dependencies
from rag_pipeline import ask
from uuid import uuid4
from error_handler import handle_error
from fastapi import Depends
from auth import authenticate
from authorization import authorize_tenant
from telemetry import initialize_telemetry
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

initialize_telemetry()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("grainspec")


app = FastAPI(
    title="GrainSpec",
    description="AI-powered supplier compliance assistant",
    version="1.0.0"
)
FastAPIInstrumentor.instrument_app(app)

class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )


@app.get("/healthz")
def health():
    return {"status": "healthy"}


@app.post("/ask")
def ask_question(
    request: AskRequest,
    tenant_id: str = Depends(authorize_tenant)
):
    request_id = str(uuid4())

    try:
        result = ask(
            question=request.question,
            tenant_id=tenant_id
        )

        result["request_id"] = request_id

        return JSONResponse(
            content=result,
            headers={"X-Request-ID": request_id}
        )

    except Exception as error:
        return handle_error(error, request_id)

      
    
@app.get("/readyz")
def readiness():

    result = check_dependencies()

    status_code = (
        200 if result["status"] == "ready"
        else 503
    )

    return JSONResponse(
        status_code=status_code,
        content=result
    )

@app.get("/whoami")
def whoami(identity: dict = Depends(authenticate)):
    return identity