from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

# --- Generic API Response Schemas ---
DataT = TypeVar('DataT')


class ApiResponse(BaseModel, Generic[DataT]):
    code: int = 0
    data: Optional[DataT] = None


class ErrorResponse(BaseModel):
    code: int
    msg: str


# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str
    websocket_url: str


class TokenData(BaseModel):
    account: Optional[str] = None


# --- User Schemas ---
class UserBase(BaseModel):
    account: str
    username: str
    telephone: Optional[str] = None


class UserCreate(BaseModel):
    account: str
    password: str


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3)
    telephone: Optional[str] = None


class PasswordUpdate(BaseModel):
    old_password: str
    new_password: str


class UserInDB(UserBase):
    id: int
    hashed_password: str

    model_config = ConfigDict(from_attributes=True)


class User(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# --- Login Response Schema ---
class PlayerInfo(BaseModel):
    username: str
    telephone: Optional[str] = None


class TokenWithPlayerInfo(BaseModel):
    access_token: str
    ws_url: str
    player_info: PlayerInfo


# --- Item Schemas ---
class ItemBase(BaseModel):
    name: str
    description: Optional[str] = None


class ItemCreate(ItemBase):
    pass


class Item(ItemBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
