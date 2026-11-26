from fastapi import APIRouter, File, Request, Depends, status, Query
from typing import List, Union
from pymongo.database import Database
from app.controllers.credit_report_controller import CreditReportController
from fastapi.responses import JSONResponse
from starlette import status as starlette_status
from app.schemas.chat_schema import ChatRequest, ChatResponse
from app.dependencies.chat_report_dependencies import get_credit_report_controller
from fastapi.exceptions import HTTPException
from app.db import get_db
import datetime
from app.schemas.credit_report_schema import CreditReportSortFields
from app.utils.config import settings
from app.utils.logger import setup_logger
logger = setup_logger()
router = APIRouter()



@router.post("/add_credit_report", status_code=status.HTTP_200_OK)
async def add_credit_report(
    user_id: str = Query(..., description="user_id"),
    credit_service_user_id: str = Query(..., description="credit_service_user_id"),
    credit_report_controller: CreditReportController = Depends(get_credit_report_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            response = await credit_report_controller.add_credit_report(db, credit_service_user_id, user_id)
            return JSONResponse(
                        status_code=200, content={"data": response, "message": "Latest credit report added successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)



@router.post("/fetch_context", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def test_chat(
    user_id: str = Query(..., description="user_id"),
    user_query: str = Query(..., description="user_query"),
    credit_report_controller: CreditReportController = Depends(get_credit_report_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            response = await credit_report_controller.get_credit_report_context(db, user_id, user_query)
            return JSONResponse(
                        status_code=200, content={"data": response, "message": "Got Context successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)




@router.get("/get_credit_reports", status_code=status.HTTP_200_OK)
async def get_credit_reports(
    user_id: str = Query(..., description="user_id"),
    sortBy: List[CreditReportSortFields] = Query([CreditReportSortFields.createdAt_DESC], description=f"sortBy"),
    credit_report_controller: CreditReportController = Depends(get_credit_report_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        sort_params = []
        # Validate sort parameters
        if sortBy is not None and len(sortBy) > 0:
            for item in sortBy:
                [field, order] = item.value.split(":")
                if field not in [field for (field, _) in sort_params]:
                    sort_params.append((field, 1 if order == "ASC" else -1))
            # Convert the list of tuples into a dictionary
            sort_params = {field: order for field, order in sort_params}
        async with db_instance as db:
            response = await credit_report_controller.get_credit_reports(db, user_id, sort_params)
            return JSONResponse(
                        status_code=200, content={"data": response, "message": "Report Fetch successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)



@router.delete("/delete_credit_report/{report_id}", status_code=status.HTTP_200_OK)
async def delete_credit_report(
    report_id: str,
    credit_report_controller: CreditReportController = Depends(get_credit_report_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            await credit_report_controller.delete_credit_report(db, report_id)
            return JSONResponse(
                        status_code=200, content={"message": "Report Deleted successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)



@router.delete("/delete_user_credit_reports", status_code=status.HTTP_200_OK)
async def delete_user_credit_reports(
    user_id: str = Query(..., description="user_id"),
    credit_report_controller: CreditReportController = Depends(get_credit_report_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            await credit_report_controller.delete_user_credit_reports(db, user_id)
            return JSONResponse(
                        status_code=200, content={"message": "Report Deleted successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)




@router.get("/get_latest_credit_scores/{user_id}", status_code=status.HTTP_200_OK)
async def get_latest_credit_scores(
    user_id: str,
    credit_report_controller: CreditReportController = Depends(get_credit_report_controller),
    db_instance: Database = Depends(get_db)
):
    
    try:
        async with db_instance as db:
            response = await credit_report_controller.get_latest_credit_scores(db, user_id)
            return JSONResponse(
                        status_code=200, content={"data": response, "message": "Report fetched successfully"}
                    )
    except Exception as error:
        # Log the error
        logger.exception(error)
        # Return a JSON response with an error message
        return JSONResponse(content={"message": str(error)}, status_code=500)


