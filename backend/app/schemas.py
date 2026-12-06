from pydantic import BaseModel, ConfigDict
from typing import Optional

class ProfileIn(BaseModel):
    name: str = "Candidate"
    education: str = ""
    skills: str = ""
    experience: str = ""
    interests: str = ""
    resume_text: str = ""

class EmailIn(BaseModel):
    founder_id: int
    subject: str
    body: str

class EventIn(BaseModel):
    founder_id: int
    event_type: str
    note: str = ""

class EmailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    founder_id: int
    subject: str
    body: str
    status: str
