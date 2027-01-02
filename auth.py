import os
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from auth_database import (
    authenticate_user,
    create_session,
    get_session_user,
    delete_session,
    SESSION_SECONDS
)

router = APIRouter(prefix='/auth', tags=['Authentication'])
COOKIE_NAME = 'pulpitrelay_session'
SECURE_COOKIE = os.getenv('PULPITRELAY_SECURE_COOKIES') == 'true'


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


def require_user(request: Request):
    user = get_session_user(request.cookies.get(COOKIE_NAME))
    if user is None:
        raise HTTPException(401, 'Please log in')
    return user


def require_operator(user: dict = Depends(require_user)):
    if user['role'] != 'operator':
        raise HTTPException(403, 'Operator access required')
    return user


@router.post('/login')
def login(data: LoginRequest, request: Request, response: Response):
    user = authenticate_user(data.username, data.password)

    if user is None:
        raise HTTPException(401, 'Invalid username or password')

    delete_session(request.cookies.get(COOKIE_NAME))
    token = create_session(user['id'])

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=SECURE_COOKIE,
        samesite='strict',
        max_age=SESSION_SECONDS,
        path='/'
    )
    return user


@router.get('/me')
def me(user: dict = Depends(require_user)):
    return user


@router.post('/logout')
def logout(request: Request, response: Response):
    delete_session(request.cookies.get(COOKIE_NAME))
    response.delete_cookie(COOKIE_NAME, path='/')
    return {'message': 'Logged out'}