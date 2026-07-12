from pydantic import BaseModel
from typing import Optional


class RunCreate(BaseModel):
    customer_id: str
    date_from: str
    date_to: str


class FaqGenerate(BaseModel):
    intent_ids: list[str]


class FaqUpdate(BaseModel):
    question: Optional[str] = None
    internal: Optional[str] = None
    customer: Optional[str] = None
    mark_reviewed: Optional[bool] = None


class SourceAdd(BaseModel):
    call_id: str
