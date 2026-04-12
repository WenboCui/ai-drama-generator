from pydantic import BaseModel


class StartBrainstormRequest(BaseModel):
    reference_text: str = ""
    adaptation_notes: str = ""


class BrainstormReplyRequest(BaseModel):
    content: str
