"""API 请求 / 响应 DTO。"""
from __future__ import annotations

from pydantic import BaseModel


class AskRequest(BaseModel):
    question: str
    top_k: int | None = None
    session_id: str | None = None
    # 显式开新会话：忽略 cookie 兜底，强制 create。前端“新会话”必须用它，
    # 因为服务端下发的会话 cookie 是 HttpOnly，JavaScript 无法清除。
    new_session: bool = False
    reset: bool = False
    stateless: bool = False


class ChatRequest(BaseModel):
    messages: list
    model: str | None = None
    session_id: str | None = None
    new_session: bool = False
    stream: bool = False
    stateless: bool = False


class TrackRequest(BaseModel):
    path: str = "/"
    title: str | None = None


class SessionPatch(BaseModel):
    title: str = ""
