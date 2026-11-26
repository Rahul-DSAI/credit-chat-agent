from fastapi import APIRouter, File, Form, Request, Depends, UploadFile, status, Query
from typing import List, Optional, Union
from pydantic import ValidationError
from pymongo.database import Database
from app.controllers.chat_controller import ChatController
from fastapi.responses import JSONResponse
from starlette import status as starlette_status
from app.schemas.chat_schema import ChatHistoryResponseSchema, ChatRequest, ChatResponse, ChatAgentRequest, CreditGeniusResponseSchema
from app.dependencies.chat_dependencies import get_chat_controller
from fastapi.exceptions import HTTPException
from app.db import get_db
import datetime
from app.utils.config import settings
from app.utils.logger import setup_logger
logger = setup_logger()
router = APIRouter()



@router.post("/test", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def test_chat(
    req_data: ChatRequest,
    model_data_id: str = Query(..., description="Model Id with which you want to test the chat"),
    chat_controller: ChatController = Depends(get_chat_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            response = await chat_controller.test_chat(db, req_data, model_data_id)
            return JSONResponse(
                        status_code=200, content={"data": response, "message": "Got Answer successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)


@router.post(
    "/transcribe", 
    status_code=status.HTTP_200_OK
)
async def transcribe(
    voice_file: UploadFile = File(..., description="File to be transcribed"),
    chat_controller: ChatController = Depends(get_chat_controller),
):
    
    try:
        response = await chat_controller.transcribe(voice_file)
        return JSONResponse(
                    status_code=200, content={"data": response, "message": "Got transcription successfully"}
                )
    except ValidationError as ve:
        return JSONResponse(
            status_code=422,
            content={"message": ve.errors()}
        )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)


@router.post(
    "/askCreditAssistant", 
    response_model=CreditGeniusResponseSchema,
    status_code=status.HTTP_200_OK
)
async def ask_chat_agent(
    user_query: Optional[str] = Form(None),
    user_id: str = Form(...),
    credit_service_user_id: Optional[str] = Form(None),
    is_verified: Optional[bool] = Form(False),
    is_premium: Optional[bool] = Form(False),
    voice_file: Optional[UploadFile] = File(None),
    chat_controller: ChatController = Depends(get_chat_controller),
):
    
    try:
        req_data = ChatAgentRequest(
            user_query=user_query,
            user_id=user_id,
            credit_service_user_id=credit_service_user_id,
            is_verified=is_verified,
            is_premium=is_premium,
        )
        response = await chat_controller.ask_chat_agent(req_data, voice_file)
        return JSONResponse(
                    status_code=200, content={"data": response, "message": "Got Answer successfully"}
                )
    except ValidationError as ve:
        return JSONResponse(
            status_code=422,
            content={"message": ve.errors()}
        )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)


@router.get(
    "/getChatHistory",
    response_model=ChatHistoryResponseSchema
)
async def get_chat_history(
    user_id: str = Query(..., description="User Id for which we need to get the chat history"),
    credit_service_user_id: str = Query(None, description="credit service user_id"),
    before_question_number: str = Query(None, description="before queston number"),
    size: int = Query(None, description="Number of message you would like to load at a time"),
    chat_controller: ChatController = Depends(get_chat_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            data = await chat_controller.get_chat_history(db, user_id, credit_service_user_id, before_question_number, size)
            return JSONResponse(
                        status_code=200, content={"chat_history": data, "message": "Chat History fetched successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)


@router.delete(
    "/deleteChatHistory",
)
async def ask_chat_agent(
    user_id: str = Query(..., description="User Id for which we need to get the chat history"),
    chat_history_ids: str = Query(None, description="Deleteing chat history ids seperated by comma (,)"),
    credit_service_user_id: str = Query(None, description="credit service user_id"),
    start_date: str =  Query(None, description=f"start_date in {settings.ACCEPTED_DATE_TIME_STRING} format to filter createdAt"),
    end_date: str =  Query(None, description=f"end_date in {settings.ACCEPTED_DATE_TIME_STRING} format to filter createdAt"),
    chat_controller: ChatController = Depends(get_chat_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            if chat_history_ids is not None:
                chat_history_ids = chat_history_ids.split(",")
            await chat_controller.delete_chat_history(db, chat_history_ids, start_date, end_date, user_id, credit_service_user_id)
            return JSONResponse(
                        status_code=200, content={"message": "Chat History deleted successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)


