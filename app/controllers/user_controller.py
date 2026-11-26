from app.services.pinecone_vectorizer import OpenAIEmbedding, VectorizerEngine
from fastapi.responses import JSONResponse
from app.utils.helpers.date_helper import get_user_time, convert_timezone
from app.repositories.user_repositories import UserRepository
from app.repositories.chat_history_repositories import ChatHistoryRepository
from app.repositories.credit_report_repositories import CreditReportRepository
from datetime import datetime
from app.utils.config import settings
from fastapi.exceptions import HTTPException
from app.utils.logger import setup_logger
logger = setup_logger()


class UserController:

    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo
        self.service_name = "user_manage_service"

    async def get_users(
        self,
        db,
        userId: str,
        startDate: datetime,
        endDate: datetime,
        name: str,
        email: str,
        sort_params: list,
    ) -> dict:
        """
        **Summary:** This method is responsible for fetching all users based on the provided criteria.
        **Args:**
        - `db` (Database): db session referance.
        - `userId` (str): comma separated list of user Ids to filter by.
        - `startDate` (datetime): start date of the time range for which data is to be retrieved.
        - `endDate` (datetime): end date of the time range for which data is to be retrieved.
        - `name` (str): filter the users by name.
        - `email` (str): filter the users by email.
        - `sort_params` (list): sorting parameters for the data.
        **Returns:**
        - A dictionary containing the list of users and a success message.
        """
        try:
            filterData = {}
            input_timezone = None
            if userId is not None:
                filterData["_id"] = {
                        '$in': [int(id) for id in userId.split(",")]
                    }
            if name is not None:
                filterData["name"] = name
            if email is not None:
                filterData["email"] = email
            if startDate is not None:
                input_timezone = startDate.tzname().replace("UTC","")
                filterData["createdAt"] = {
                    '$gte': convert_timezone(startDate, to_string=False, timeZone="UTC"),
                }
                if endDate is None:
                    endDate = startDate.replace(hour=23, minute=59, second=59)
                    filterData["createdAt"]["$lte"] = convert_timezone(endDate, to_string=False, timeZone="UTC")
                else:
                    filterData["createdAt"]["$lte"] = convert_timezone(endDate, to_string=False, timeZone="UTC")
            data = await self.user_repo.get_users(db, filterData, sort_params, input_timezone)
            return data
        except Exception as error:
            logger.exception(error)
            raise error
    

    async def get_user_detail(self, db, userId):
        """**Summary:**
        This method is responsible for fetching all users.

        **Args:**
        - `db` (Database): db session referance.
        - `userId` (int): Id of the user for which need to retrive the details.
        """
        try:
            data = await self.user_repo.get_user_details_by_id(db, userId)
            # delte the credit reports of the user
            credit_report_repo = CreditReportRepository()
            reports = await credit_report_repo.get_user_reports(db, userId)
            if data is None:
                data = {}
            data["reports"] = reports
            return data
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": userId})
            raise error


    async def add_user(self, user_data, db):
        """**Summary:**
        This method is responsible for adding a user with an API key.

        **Args:**
        - `user_data` (Dict): user data to be inserted.
        - `db` (Database): db session referance.
        """
        try:
            inserted_id = await self.user_repo.add_user(db, user_data)
            return inserted_id
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name})
            raise error


    async def update_user(self, id, user_data, db):
        """**summary**
        A method to update an existing user based on the provided user id and user data.

        **Args:**
        - `id` (int): The user id to update.
        - `user_data` (Dict): The user data to update.
        - `db` (Database): The database session reference.

        **Returns:**
        - A message dict indicating the success of the update operation.
        - If the user id is invalid, returns a JSONResponse with a 401 status code and a message indicating an invalid user id.
        """
        try:
            update_flag = await self.user_repo.update_user(db, id, user_data)
            return update_flag
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": id})
            raise error
        
    

    async def delete_user(
        self,
        db,
        user_id: str,
    ) -> dict:
        try:
            filterData = {}
            user_data = await self.user_repo.get_user_details_by_id(db, user_id)
            if user_data:
                # check if yser is exits or not
                encoder = OpenAIEmbedding(model_name=settings.EMBEDDING_MODEL_NAME)
                vectorizer = VectorizerEngine(
                    encoder=encoder,
                    vector_db_name=settings.VECTOR_DB_NAME,
                    batch_size=10,
                    dimension=settings.VECTOR_DIMENSION,
                    namespace="credit_reports"
                )

                # delte the chat history of the user
                chat_history_repo = ChatHistoryRepository(user_id, None, db)
                histry_delete_status = await chat_history_repo.delete_chat_history({"user_id": user_id})
                print("histry_delete_status:: ",histry_delete_status)
                # delte the credit reports of the user
                credit_report_repo = CreditReportRepository()
                reports = await credit_report_repo.get_user_reports(db, user_id)
                report_delete_status = []
                for report in reports:
                    try:
                        reportDataIds = report["reportDataIds"]
                        userId = report["userId"]
                        await vectorizer.delete_items(reportDataIds)
                        report_id = report["_id"]
                        await credit_report_repo.delete_credit_reports(db, {"_id": report_id})
                        report_delete_status.append(True)
                    except Exception as error:
                        report_delete_status.append(False)
                        continue
                print("report_delete_status:: ",report_delete_status)
                # delte the user details from user
                await self.user_repo.delete_user_by_id(db, user_id)
                is_deleted = True
            else:
                is_deleted = False
            return is_deleted
        except Exception as error:
            logger.exception(error, extra={"moduleName": settings.MODULE, "serviceName": self.service_name, "userId": user_id})
            raise error
        
