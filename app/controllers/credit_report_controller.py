import asyncio
import os
import sys
sys.path.append(os.getcwd())
import traceback
from typing import Union
from fastapi.responses import JSONResponse
import openai
from app.repositories.credit_report_repositories import CreditReportRepository
from app.services.credit_report_extractor import CreditReportExtractor
from app.services.credit_report_processor import CreditReportProcessor
from app.services.pinecone_vectorizer import VectorizerEngine, OpenAIEmbedding
from tqdm import tqdm
from pymongo.database import Database
from app.utils.config import settings
from app.utils.logger import setup_logger

logger = setup_logger()

class CreditReportController:
    
    def __init__(
            self, 
            credit_report_extractor_service: CreditReportExtractor, 
            credit_report_processor_service: CreditReportProcessor, 
            credit_report_repo: CreditReportRepository,

        ):
        self.credit_report_extractor_service = credit_report_extractor_service
        self.credit_report_processor_service = credit_report_processor_service
        self.credit_report_repo = credit_report_repo
        self.encoder = OpenAIEmbedding(model_name=settings.EMBEDDING_MODEL_NAME)
        self.temperature = 0
        self.max_tokens = 500
        self.openai = openai
        self.model_id = settings.BASE_MODEL
        self.openai.api_key = settings.OPENAI_API_KEY
        self.client = self.openai.Client()  # Create a client instance
        self.vectorizer = VectorizerEngine(
            encoder=self.encoder,
            vector_db_name=settings.VECTOR_DB_NAME,
            batch_size=10,
            dimension=settings.VECTOR_DIMENSION,
            namespace="credit_reports"
        )
        self.service_name = "credit_report_service"

    async def get_credit_report_context(self, db: Database, user_id: str, user_query: str) -> Union[None, str]:
        user_context = None
        print("User_id........", user_id)
        print("User_query........", user_query)
        try:
            if not self.vectorizer.vectordb:
                # Load the vector store
                self.vectorizer.load_vectorstore()
            # step-1: first need to check if there is data in mongo db for the user
            report = await self.credit_report_repo.get_todays_reoprt(db, user_id)
            # print(report)
            # print("get_credit_report_context: report:: ",len(report))
            if report:
                # There are report in the mongo that means we have the latest data
                if not report["isVectorized"]:
                    mongo_data, vector_data, reportDataIds = await self.credit_report_processor_service.process_report(credit_report_json=None, user_id=user_id, categorized_resp=report["report"])   
                    print("credit report processed")
                    # Sync the vector DB with the latest QA pairs
                    await self.vectorizer.create_vectorstore(vector_data, "report_data_id", "topics")
                    print("credit report added to vector db")
                    await self.credit_report_repo.update_report(db, report["_id"], {"isVectorized": True, "reportDataIds": reportDataIds})
                    print("Make credit report is vectorize true") 
                context_list, score_list = await self.vectorizer.get_related_topics(user_id, user_query, top_context=3)
                print("get_credit_report_context:: context found - ",len(context_list))
                print("get_credit_report_context:: score_list found - ",score_list)
                if context_list is not None:
                    combined_context = "; \n".join(elm for elm in context_list)
                    if len(combined_context) > 5:
                        user_context = combined_context
            else:
                # There are no report in the mongo db for today
                credit_report, error_message = await self.credit_report_extractor_service.get_credit_report(user_id)     
                if credit_report:
                    print("credit report found")
                    mongo_data, vector_data, reportDataIds = await self.credit_report_processor_service.process_report(user_id=user_id, credit_report_json=credit_report, categorized_resp=None)   
                    if mongo_data is not None:
                        print("credit report processed")
                        mongo_data["isVectorized"] = False
                        inserted_id = await self.credit_report_repo.add_report(db, mongo_data)
                        print("credit report added:: ",inserted_id)
                        if not self.vectorizer.vectordb:
                            self.vectorizer.load_vectorstore()
                        await self.vectorizer.create_vectorstore(vector_data, "report_data_id", "topics")
                        print("credit report added to vector db")
                        await self.credit_report_repo.update_report(db, inserted_id, {"isVectorized": True, "reportDataIds": reportDataIds})
                        print("Make credit report is vectorize true")
                    # inserted_id = await self.credit_report_repo.add_report(db ,mongo_data) 
                    context_list, score_list = await self.vectorizer.get_related_topics(user_id, user_query, top_context=3)
                    print("get_credit_report_context:: context found - ",len(context_list))
                    print("get_credit_report_context:: score_list found - ",score_list)
                    if context_list is not None:
                        combined_context = "; \n".join(elm for elm in context_list)
                        if len(combined_context) > 5:
                            user_context = combined_context
            return user_context
        except Exception as error:
            print("get_credit_report_context:: error:: ",traceback.format_exc())
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name})
            return user_context
        
   
    async def get_credit_reports(self, db: Database, user_id: str, sort_params: list):
        try:
            filterData = {"userId": user_id}
            reports = await self.credit_report_repo.get_reports(db, filterData, sort_params)
            return reports
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error


    async def delete_credit_report(self, db: Database, report_id: str):
        userId = None
        try:
            filterData = {"_id": report_id}
            report = await self.credit_report_repo.get_report(db, filterData)
            if report :
                reportDataIds = report["reportDataIds"]
                userId = report["userId"]
                await self.vectorizer.delete_items(reportDataIds)
                await self.credit_report_repo.delete_credit_reports(db, filterData)
            return True
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": userId})
            raise error


    async def add_credit_report(self, db: Database, credit_service_user_id: str, user_id: str):
        try:
            inserted_id = None
            today_report = await self.credit_report_repo.get_todays_reoprt(db, user_id)
            if not today_report:
                # There are no report in the mongo db for today
                credit_report, error_message = await self.credit_report_extractor_service.get_credit_report(credit_service_user_id)     
                if credit_report:
                    print("credit report found")
                    mongo_data, vector_data, reportDataIds = await self.credit_report_processor_service.process_report(user_id=user_id, credit_report_json=credit_report, categorized_resp=None)   
                    if mongo_data is not None:
                        print("credit report processed")
                        mongo_data["isVectorized"] = False
                        inserted_id = await self.credit_report_repo.add_report(db, mongo_data)
                        print("credit report added:: ",inserted_id)
                        if not self.vectorizer.vectordb:
                            self.vectorizer.load_vectorstore()
                        await self.vectorizer.create_vectorstore(vector_data, "report_data_id", "topics")
                        await asyncio.sleep(3) # wait for 3 second so that vector db get time to load the data
                        print("credit report added to vector db")
                        await self.credit_report_repo.update_report(db, inserted_id, {"isVectorized": True, "reportDataIds": reportDataIds})
                        print("Make credit report is vectorize true")
                        mongo_data["isVectorized"] = True
            else:
                mongo_data, vector_data, reportDataIds = await self.credit_report_processor_service.process_report(credit_report_json=None, user_id=user_id, categorized_resp=today_report["report"])   
                inserted_id = today_report["_id"]
                print("credit report processed")
                if "isVectorized" in today_report:
                    # Sync the vector DB with the latest QA pairs
                    if not self.vectorizer.vectordb:
                        self.vectorizer.load_vectorstore()
                    await self.vectorizer.create_vectorstore(vector_data, "report_data_id", "topics")
                    await asyncio.sleep(3) # wait for 3 second so that vector db get time to load the data
                    print("credit report added to vector db")
                    await self.credit_report_repo.update_report(db, today_report["_id"], {"isVectorized": True, "reportDataIds": reportDataIds})
            older_report_ids = await self.credit_report_repo.get_older_reports(db, user_id)
            print("credit report older_report_ids:: ",older_report_ids)
            for report_id in older_report_ids:
                await self.delete_credit_report(db, report_id)
            return inserted_id
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
        

    async def get_latest_credit_scores(self, db: Database, user_id: str):
        try:
            score_details = await self.credit_report_repo.get_latest_credit_scores(db, user_id)
            return score_details
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
        

    async def delete_user_credit_reports(self, db: Database, user_id: str):
        try:
            reports = await self.credit_report_repo.get_user_reports(db, user_id)
            for report in reports:
                reportDataIds = report["reportDataIds"]
                userId = report["userId"]
                await self.vectorizer.delete_items(reportDataIds)
                report_id = report["_id"]
                await self.credit_report_repo.delete_credit_reports(db, {"_id": report_id})
            return True
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
