
import datetime
import traceback
from typing import List, Union
from app.utils.config import settings
from app.utils.constants import DBCollections
from app.utils.helpers.common_helper import generate_uuid
from app.utils.helpers.password_helper import hash_password
from app.utils.helpers.date_helper import get_user_time, convert_timezone
from app.schemas.metadata_schema import MetadataSchema
from app.utils.helpers.auth_helper import generate_api_key
from app.schemas.model_data_schema import ModelDataSchema
from app.attribute_selector.credit_report_attributes import CreditReportProjections
from pymongo.database import Database
from app.utils.logger import setup_logger
logger = setup_logger()


class CreditReportRepository:

    def __init__(self):
        # Get the logger instance
        self.logger = logger
        self.latest_report_count = 2
        self.serviceName = "credit_report_repository"



    async def add_report(self, db: Database, data: dict):
        userId = data.get("userId", None)
        try:
            if "id" in data:
                del data["id"]
            newReportId = generate_uuid()
            data["_id"] = newReportId
            data["createdAt"] = get_user_time()
            data["updatedAt"] = get_user_time()
            result = db[DBCollections.CREDIT_REPORT.value].insert_one(data)
            # Get the inserted id to return to call copy config api from the ui after user creation
            inserted_id = result.inserted_id
            return inserted_id
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": userId})
            raise error

    async def update_report(self, db: Database, id: str, data: dict):
        try:
            is_report_exists = (
                db[DBCollections.CREDIT_REPORT.value].find_one({
                    "_id": id
                })
            )
            if is_report_exists:
                if "id" in data:
                    del data["id"]
                data["updatedAt"] = get_user_time()
                db[DBCollections.CREDIT_REPORT.value].update_one({"_id": id}, {"$set": data})
                return True
            else:
                return False
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName})
            raise error
        


    async def get_report(self, db: Database, filterData: dict, input_timezone = None):
        userId = filterData.get("userId", None)
        try:
            data = db[DBCollections.CREDIT_REPORT.value].find_one(filterData, CreditReportProjections.get_all_attribute(input_timezone))
            return data
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": userId})
            raise error
        

    async def get_reports(self, db: Database, filterData: dict, sort_params: list, input_timezone = None):
        userId = filterData.get("userId", None)
        try:
            pipeline = [
                {"$match": filterData},
                {"$project": CreditReportProjections.get_selected_attribute(input_timezone)},
                {"$sort": sort_params}
            ]
            data = list(db[DBCollections.CREDIT_REPORT.value].aggregate(pipeline))
            return data
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": userId})
            raise error
        

    async def get_latest_credit_scores(self, db: Database, user_id: str):
        try:
            credit_scores = {}
            reports = db[DBCollections.CREDIT_REPORT.value].find({"userId": user_id}).sort({"createdAt": -1})
            latest_reports = reports[:self.latest_report_count]
            for indx, report in enumerate(latest_reports):
                score_data = report["report"]["CREDIT_SCORE"]
                if isinstance(score_data, dict):
                    score_data = [score_data]
                for score in score_data:
                    data = {"score": score["@_Value"], "date": score["@_Date"], "source": score["@CreditRepositorySourceType"]}
                    if indx in credit_scores:
                        credit_scores[indx].append(data)
                    else:
                        credit_scores[indx] = [data]
            return credit_scores
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": user_id})
            raise error
        
        
    async def get_todays_reoprt(self, db: Database, user_id: str):
        try: 
            today = datetime.datetime.now(datetime.UTC)
            start_of_day = today.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = today.replace(hour=23, minute=59, second=59, microsecond=999999)

            filter_data = {
                "updatedAt": {
                    "$gte": start_of_day,
                    "$lt": end_of_day
                },
                "userId": user_id
            }
            report = db[DBCollections.CREDIT_REPORT.value].find_one(filter_data)
            # print("report:: ",report)
            return report
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": user_id})
            raise error
        
    
    async def get_older_reports(self, db: Database, user_id: str):
        older_report_ids = []
        try:
            reports = db[DBCollections.CREDIT_REPORT.value].find({"userId": user_id}).sort({"createdAt": -1})
            for indx, report in enumerate(reports):
                if indx >= self.latest_report_count:
                    older_report_ids.append(report["_id"])
            return older_report_ids
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": user_id})
            return older_report_ids
    

    async def delete_credit_reports(self, db: Database, filterData: dict):
        userId = filterData.get("filterData", None)
        try:
            res = db[DBCollections.CREDIT_REPORT.value].delete_many(filterData)
            return res
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": userId})
            raise error
        

    async def get_user_reports(self, db: Database, user_id: str):
        try:
            data = list(db[DBCollections.CREDIT_REPORT.value].find({"userId": user_id}, CreditReportProjections.get_selected_attribute()))
            return data
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": user_id})
            raise error
        

    async def delete_user_credit_reports(self, db: Database, user_id: str):
        try:
            res = db[DBCollections.CREDIT_REPORT.value].delete_many({"userId": user_id})
            return res
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.serviceName, "userId": user_id})
            raise error