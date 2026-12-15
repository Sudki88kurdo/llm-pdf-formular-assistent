from pydantic import BaseModel
from typing import Literal

class ChatRequest(BaseModel):
    session_id: str
    message: str
    sprache: str

class HelpRequest(BaseModel):
    session_id: str
    field_id: str
    question: str
    sprache: str
    provider: Literal["local", "cloud"] = "local"

class UpdateFieldRequest(BaseModel):
    session_id: str
    field_id: str
    new_value: str

class FocusFieldRequest(BaseModel):
    session_id: str
    field_id: str | None = None