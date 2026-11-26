from typing import Optional, Union
from bson import ObjectId
from fastapi import UploadFile
from fastapi.responses import JSONResponse
from app.repositories.chat_history_repositories import ChatHistoryRepository
from app.repositories.model_data_repositories import ModelDataRepository
from app.schemas.chat_schema import ChatAgentRequest, ChatRequest
from app.services.chat_service import ChatService
from app.services.data_ingestor import DataIngestor
from app.services.chat_agent_service import runnable_graph
from tqdm import tqdm
from app.utils.helpers.date_helper import get_user_time, convert_timezone
from datetime import datetime
from pymongo.database import Database
from app.utils.config import settings
from app.utils.logger import setup_logger

logger = setup_logger()

class ChatController:
    
    def __init__(self, chat_service: ChatService, model_data_repo: ModelDataRepository, data_ingestor: DataIngestor):
        self.chat_service = chat_service
        self.model_data_repo = model_data_repo
        self.data_ingestor = data_ingestor
        self.service_name = "chat_service"

    async def test_chat(self, db: Database, req_data: ChatRequest, model_data_id: str):
        try:
            resp = {
                "question": req_data.question,
                "answer": None
            }
            model_data = await self.model_data_repo.get_model_details_by_id(db, model_data_id)
            if model_data:
                response = await self.chat_service.get_response(question=req_data.question, model_id=model_data["model_id"])
                resp["answer"] = response
            return resp
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name})
            raise error



    async def transcribe(self, voice_file: Optional[UploadFile]):
        user_id = None
        transcribed_text = ""
        try:
            if voice_file is not None:
                extracted_info = await self.data_ingestor.ingest_files([voice_file])
                transcribed_text = extracted_info[voice_file.filename]["content"]
            return transcribed_text
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error


    async def get_chat_history(
        self,
        db,
        user_id: str,
        credit_service_user_id: str,
        before_question_number: str,
        size: int,
    ) -> dict:
        user_id = user_id
        try:
            filterData = {}
            if user_id is not None:
                filterData["user_id"] = user_id
            if credit_service_user_id is not None:
                filterData["credit_service_user_id"] = credit_service_user_id
            if before_question_number is not None:
                filterData["question_number"] = {"$lt": int(before_question_number)}
            chat_history_repo = ChatHistoryRepository(user_id, credit_service_user_id, db)
            data = await chat_history_repo.get_chat_history(filterData, size)
            return data
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
    
    async def ask_chat_agent(self, req_data: ChatAgentRequest, voice_file: Optional[UploadFile]):
        user_id = None
        try:
            input = req_data.model_dump()
            if voice_file is not None:
                extracted_info = await self.data_ingestor.ingest_files([voice_file])
                input["user_query"] = extracted_info[voice_file.filename]["content"]
            if not input["user_query"]:
                return {
                    "question_number": None,
                    "question": None,
                    "traversed_path": " --> ",
                    "response": "No query received.",
                    "error_occured": False,
                    "verified_button": False,
                    "premium_button": False
                }
            else:
                user_id = input["user_id"]
                print(f"[DEBUG] input: {input}")  # Debug
                result = await runnable_graph.ainvoke(input)
                if result["error_occured"]:
                    print("[DEBUG] Error details:", result.get("error_details", {})) 
                    return {
                        "question_number": result.get("question_number", None),
                        "question": result.get("question", input["user_query"]),
                        "traversed_path": " --> ".join(elm for elm in result.get("path",[])),
                        "response": result["error_details"].get("message",""),
                        "error_occured": result["error_occured"],
                        "verified_button": result["non_verified_response"],
                        "premium_button": result["premium_required"]
                    }
                else:
                    print("[DEBUG] Final Output:", result.get("answer")) 
                    return {
                        "question_number": result.get("question_number", None),
                        "question": result.get("question", input["user_query"]),
                        "response": result.get("answer"), 
                        "traversed_path": " --> ".join(elm for elm in result.get("path",[])),
                        "error_occured": result["error_occured"],
                        "verified_button": result["non_verified_response"],
                        "premium_button": result["premium_required"]
                    }
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error

    async def delete_chat_history(
        self,
        db,
        chat_history_ids: Union[list[str], None],
        start_date: datetime,
        end_date: datetime,
        user_id: str,
        credit_service_user_id: str,
    ) -> dict:
        try:
            filterData = {}
            if chat_history_ids is not None and len(chat_history_ids) > 0:
                filterData["_id"] = {
                    "$in": chat_history_ids
                }
            if user_id is not None:
                filterData["user_id"] = user_id
            if credit_service_user_id is not None:
                filterData["credit_service_user_id"] = credit_service_user_id
            if start_date is not None:
                filterData["timestamp"] = {
                    '$gte': convert_timezone(start_date, to_string=False, timeZone="UTC"),
                }
                if end_date is None:
                    end_date = start_date.replace(hour=23, minute=59, second=59)
                    filterData["timestamp"]["$lte"] = convert_timezone(end_date, to_string=False, timeZone="UTC")
                else:
                    filterData["timestamp"]["$lte"] = convert_timezone(end_date, to_string=False, timeZone="UTC")
            chat_history_repo = ChatHistoryRepository(user_id, credit_service_user_id, db)
            data = await chat_history_repo.delete_chat_history(filterData)
            return True
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
    


    async def delete_user_chat_history(
        self,
        db,
        user_id: str,
        credit_service_user_id: str
    ) -> dict:
        try:
            filterData = {}
            filterData["user_id"] = user_id
            chat_history_repo = ChatHistoryRepository(user_id, credit_service_user_id, db)
            data = await chat_history_repo.delete_chat_history(filterData)
            return True
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
    