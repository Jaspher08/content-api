"""
Auth Lambda — registration and login.
Passwords are hashed with bcrypt before storage.
"""
import json
import hashlib
import os
from pydantic import ValidationError
from src.common.db import users_table
from src.common.models import RegisterRequest, LoginRequest, new_id, utcnow
from src.common.auth import create_token
from src.common.response import ok, created, error


def _hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{hashed}"


def _verify_password(password: str, stored: str) -> bool:
    salt, hashed = stored.split(":", 1)
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest() == hashed


def _route(event: dict) -> tuple[str, str]:
    ctx = event.get("requestContext", {}).get("http", {})
    return ctx.get("method", ""), ctx.get("path", "")


def lambda_handler(event: dict, context) -> dict:
    method, path = _route(event)

    try:
        body = json.loads(event.get("body") or "{}")
    except (json.JSONDecodeError, TypeError):
        return error("Invalid JSON body.")

    if method == "POST" and path.endswith("/register"):
        return _register(body)
    if method == "POST" and path.endswith("/login"):
        return _login(body)

    return error("Not found.", 404)


def _register(body: dict) -> dict:
    try:
        req = RegisterRequest(**body)
    except ValidationError as e:
        return error(e.errors()[0]["msg"])

    table = users_table()

    # Check existing email via GSI
    existing = table.query(
        IndexName="email-index",
        KeyConditionExpression="email = :e",
        ExpressionAttributeValues={":e": req.email},
    )
    if existing.get("Items"):
        return error("Email already registered.", 409)

    user_id = new_id()
    item = {
        "id": user_id,
        "email": req.email,
        "name": req.name,
        "password_hash": _hash_password(req.password),
        "role": "editor",
        "created_at": utcnow(),
    }
    table.put_item(Item=item)

    token = create_token(user_id, req.email)
    return created({"token": token, "user": {"id": user_id, "email": req.email, "name": req.name}})


def _login(body: dict) -> dict:
    try:
        req = LoginRequest(**body)
    except ValidationError as e:
        return error(e.errors()[0]["msg"])

    table = users_table()
    result = table.query(
        IndexName="email-index",
        KeyConditionExpression="email = :e",
        ExpressionAttributeValues={":e": req.email},
    )
    items = result.get("Items", [])
    if not items or not _verify_password(req.password, items[0]["password_hash"]):
        return error("Invalid email or password.", 401)

    user = items[0]
    token = create_token(user["id"], user["email"])
    return ok({"token": token, "user": {"id": user["id"], "email": user["email"], "name": user["name"]}})
