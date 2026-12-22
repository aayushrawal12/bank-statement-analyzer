from pydantic import BaseModel, EmailStr, Field


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RefreshIn(BaseModel):
    refresh_token: str


class CategoryUpdate(BaseModel):
    category: str
    apply_to_merchant: bool = True  # also change every other transaction from the same merchant
