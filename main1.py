import uvicorn
from fastapi import FastAPI
from app.routes.chat_route_websocket import router as ws_router  # adjust import path as needed

def create_app() -> FastAPI:
    app = FastAPI(
        title="Credit Assistant Chat WebSocket API",
        description="WebSocket endpoints for askCreditAssistant and getChatHistory",
        version="1.0.0"
    )
    app.include_router(ws_router)
    return app

def main():
    app = create_app()
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )

if __name__ == "__main__":
    main()