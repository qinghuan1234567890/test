import os
import sys
import asyncio
import logging
import json
from typing import Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import multiprocessing

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from utils import JobInput
from engine import OpenAIvLLMEngine, vLLMEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="vLLM Local Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vllm_engine = vLLMEngine()
OpenAIvLLMEngine = OpenAIvLLMEngine(vllm_engine)

class ChatCompletionRequest(BaseModel):
    model: str
    lora_name: Optional[str] = None
    messages: list
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 100
    stream: Optional[bool] = False
    top_p: Optional[float] = 1.0
    n: Optional[int] = 1

@app.get("/v1/models")
async def list_models():
    try:
        job_input = JobInput({
            "openai_route": "/v1/models",
            "openai_input": {}
        })
        
        async for result in OpenAIvLLMEngine.generate(job_input):
            return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest, http_request: Request):
    try:
        request_body = await http_request.json()
        
        model_to_use = request.lora_name if request.lora_name else request.model
        
        job_input = JobInput({
            "model": model_to_use,
            "messages": request.messages,
            "stream": request.stream,
            "sampling_params": {
                "temperature": request.temperature,
                "max_tokens": request.max_tokens,
                "top_p": request.top_p,
                "n": request.n
            },
            "openai_route": "/v1/chat/completions",
            "openai_input": request.model_dump()
        })
        
        if request.stream:
            async def generate_stream():
                async for batch in OpenAIvLLMEngine.generate(job_input):
                    if isinstance(batch, dict) and "error" in batch:
                        yield f"data: {json.dumps(batch)}\n\n"
                        return
                    yield f"data: {json.dumps(batch)}\n\n"
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(generate_stream(), media_type="text/event-stream")
        else:
            async for result in OpenAIvLLMEngine.generate(job_input):
                # OpenAI-style error
                if isinstance(result, dict) and "error" in result:
                    return JSONResponse(
                        status_code=result["error"].get("code", 400),
                        content={"error": result["error"]},
                    )

                # engine-style error（你现在遇到的）
                if isinstance(result, dict) and "message" in result and "code" in result:
                    return JSONResponse(
                        status_code=result["code"],
                        content={
                            "error": {
                                "message": result["message"],
                                "type": "RequestError",
                                "code": result["code"],
                            }
                        },
                    )

                return JSONResponse(content=result)

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in chat completions")
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "message": str(e),
                    "type": e.__class__.__name__,
                    "code": 500,
                }
            },
        )


@app.get("/health")
async def health_check():
    return {"status": "healthy"}

def main():
    multiprocessing.freeze_support()
    
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting vLLM Local Server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    main()
