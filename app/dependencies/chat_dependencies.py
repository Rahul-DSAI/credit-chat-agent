from app.services.chat_service import ChatService
from app.controllers.chat_controller import ChatController
from app.repositories.model_data_repositories import ModelDataRepository
from app.services.data_ingestor import DataIngestor

def get_chat_controller():
    """
    Returns an instance of DataIngestionController.

    Returns:
        DataIngestionController: An instance of DataIngestionController.
    """
    model_data_repo = ModelDataRepository()
    chat_service = ChatService()
    data_ingestor = DataIngestor()
    return ChatController(chat_service, model_data_repo, data_ingestor)

# Export the required function
__all__ = [
    "get_chat_controller",
]