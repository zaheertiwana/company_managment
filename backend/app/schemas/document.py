import uuid
from datetime import datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: uuid.UUID
    file_name: str
    file_type: str
    file_url: str
    uploaded_by: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    is_public: bool
    created_at: datetime

    model_config = {"from_attributes": True}
