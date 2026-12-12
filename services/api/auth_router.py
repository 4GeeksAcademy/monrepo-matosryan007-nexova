from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from auth import create_access_token, get_current_user, verify_password
from email_service import send_password_reset_email
from user_store import RESET_TOKEN_MINUTES, UserStore

Role = Literal["admin", "manager", "user"]


class ProfileFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=1)
    phone: str | None = None
    address: str | None = None


class UserCreate(ProfileFields):
    email: EmailStr
    password: str = Field(min_length=8)
    is_active: bool = True
    role: Role = "user"


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8)
    is_active: bool | None = None
    role: Role | None = None


class ProfileUpdate(ProfileFields):
    pass


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


auth_router = APIRouter(prefix="/auth", tags=["auth"])
user_router = APIRouter(prefix="/users", tags=["users"])
profile_router = APIRouter(prefix="/profiles", tags=["profiles"])


@auth_router.post("/login")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request):
    record = UserStore.from_request(request).get_by_email(form.username)
    if not record or not record["is_active"] or not verify_password(form.password, record["hassed_password"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password", headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_access_token(record["id"], record["token_version"]), "token_type": "bearer"}


FORGOT_PASSWORD_MESSAGE = "If that address is in our system, you'll receive a link to reset your password."


@auth_router.post("/forgot-password")
def forgot_password(body: ForgotPasswordRequest, request: Request, background: BackgroundTasks):
    """Always answers the same way, whether or not the address exists, so it cannot be used to find out
    who has an account. The email is sent after the response, so timing does not give it away either."""
    store = UserStore.from_request(request)
    record = store.get_by_email(str(body.email))
    if record and record["is_active"]:
        token = store.create_reset_token(record["id"])
        background.add_task(send_password_reset_email, record["email"], token, RESET_TOKEN_MINUTES)
    return {"message": FORGOT_PASSWORD_MESSAGE}


@auth_router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, request: Request):
    store = UserStore.from_request(request)
    user_id = store.consume_reset_token(body.token)
    if user_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This reset link is invalid or has expired. Request a new one.")
    if store.set_password(user_id, body.new_password) is None:  # the account was deleted meanwhile
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This reset link is invalid or has expired. Request a new one.")
    return {"message": "Password updated. You can now sign in."}


@auth_router.post("/change-password")
def change_password(body: ChangePasswordRequest, request: Request, current: Annotated[dict, Depends(get_current_user)]):
    # A wrong current password is a 400, not a 401: the web client treats 401 as "session over".
    if not verify_password(body.current_password, current["hassed_password"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    if body.new_password == body.current_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The new password must be different from the current one.")
    version = UserStore.from_request(request).set_password(current["id"], body.new_password)
    if version is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid authentication credentials", headers={"WWW-Authenticate": "Bearer"})
    # Every older token is now invalid (including the one used for this call), so hand back a fresh one.
    return {"message": "Password changed.", "access_token": create_access_token(current["id"], version), "token_type": "bearer"}


@auth_router.get("/me")
def get_me(request: Request, current: Annotated[dict, Depends(get_current_user)]):
    profile = UserStore.from_request(request).get_profile(current["id"])
    return {"email": current["email"], "role": current["role"], "profile": profile}


@user_router.post("", status_code=201)
def create_user(body: UserCreate, request: Request):
    user = UserStore.from_request(request).create_user(body)
    if user is None:
        # Deliberate trade-off: the sign-up form must tell people the address is taken, so this does reveal
        # that an account exists (unlike /auth/forgot-password). Add rate limiting before a public launch.
        raise HTTPException(409, "Email already registered")
    return user


@user_router.get("/")
def list_users(request: Request, _: Annotated[dict, Depends(get_current_user)]):
    current = _
    if current["role"] != "admin":
        raise HTTPException(403, "Only an admin may list all users")
    return UserStore.from_request(request).list_users()


@user_router.get("/{user_id}")
def get_user(user_id: int, request: Request, current: Annotated[dict, Depends(get_current_user)]):
    if current["id"] != user_id and current["role"] != "admin":
        raise HTTPException(403, "Only an admin or the user owner may access this user")
    user = UserStore.from_request(request).get_user(user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    return user


@user_router.put("")
def update_user(body: UserUpdate, request: Request, current: Annotated[dict, Depends(get_current_user)]):
    if body.role is not None and current["role"] != "admin":
        raise HTTPException(403, "Only an admin can change a user's role")
    user = UserStore.from_request(request).update_user(current["id"], body)
    if user is None:
        raise HTTPException(404, "User not found")
    return user


@user_router.delete("/{user_id}")
def delete_user(user_id: int, request: Request, current: Annotated[dict, Depends(get_current_user)]):
    if current["id"] != user_id and current["role"] != "admin":
        raise HTTPException(403, "Only an admin or the user owner may delete this user")
    if not UserStore.from_request(request).delete_user(user_id):
        raise HTTPException(404, "User not found")
    return {"deleted": True}


@profile_router.get("/me")
def get_my_profile(request: Request, current: Annotated[dict, Depends(get_current_user)]):
    profile = UserStore.from_request(request).get_profile(current["id"])
    if profile is None:
        raise HTTPException(404, "Profile not found")
    return profile


@profile_router.put("/me")
def update_my_profile(body: ProfileUpdate, request: Request, current: Annotated[dict, Depends(get_current_user)]):
    return UserStore.from_request(request).save_profile(current["id"], body.model_dump(exclude_unset=True))
