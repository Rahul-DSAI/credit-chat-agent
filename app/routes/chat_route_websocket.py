from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from pymongo.database import Database
from app.controllers.chat_controller import ChatController
from app.schemas.chat_schema import (
    ChatAgentRequest,
    CreditGeniusResponseSchema,
    ChatHistoryResponseSchema,
)
from app.dependencies.chat_dependencies import get_chat_controller
from app.db import get_db
from app.utils.logger import setup_logger

logger = setup_logger()
router = APIRouter()

@router.websocket("/ws/askCreditAssistant")
async def ws_ask_credit_genius(
    websocket: WebSocket,
    chat_controller: ChatController = Depends(get_chat_controller),
):
    await websocket.accept()
    try:
        while True:
            payload = await websocket.receive_json()
            try:
                req = ChatAgentRequest(**payload)
                # If you need file uploads over WebSocket, you'd handle binary frames here.
                response = await chat_controller.ask_chat_agent(req, voice_file=None)
                await websocket.send_json({
                    "status": "success",
                    "data": response,
                    "message": "Got Answer successfully"
                })
            except Exception as exc:
                logger.exception("Error in ask_credit_genius ws handler")
                await websocket.send_json({
                    "status": "error",
                    "message": str(exc)
                })
    except WebSocketDisconnect:
        logger.info("Client disconnected from ws/askCreditAssistant")


@router.websocket("/ws/getChatHistory")
async def ws_get_chat_history(
    websocket: WebSocket,
    chat_controller: ChatController = Depends(get_chat_controller),
    db_instance: Database = Depends(get_db),
):
    await websocket.accept()
    try:
        while True:
            params = await websocket.receive_json()
            try:
                user_id = params["user_id"]
                credit_service_user_id = params.get("credit_service_user_id")
                before_q = params.get("before_question_number")
                size = params.get("size")
                async with db_instance as db:
                    history = await chat_controller.get_chat_history(
                        db, user_id, credit_service_user_id, before_q, size
                    )
                await websocket.send_json({
                    "status": "success",
                    "chat_history": history,
                    "message": "Chat History fetched successfully"
                })
            except Exception as exc:
                logger.exception("Error in getChatHistory ws handler")
                await websocket.send_json({
                    "status": "error",
                    "message": str(exc)
                })
    except WebSocketDisconnect:
        logger.info("Client disconnected from ws/getChatHistory")
