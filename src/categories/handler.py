"""
Categories Lambda — CRUD endpoints, JWT-protected.
"""
import json
from pydantic import ValidationError
from src.common.auth import require_auth
from src.common.db import categories_table
from src.common.models import CategoryCreate, CategoryUpdate, new_id, utcnow
from src.common.response import ok, created, no_content, error


def _route(event: dict) -> tuple[str, str | None]:
    ctx = event.get("requestContext", {}).get("http", {})
    cat_id = (event.get("pathParameters") or {}).get("id")
    return ctx.get("method", ""), cat_id


def lambda_handler(event: dict, context) -> dict:
    method, cat_id = _route(event)

    if method == "OPTIONS":
        return ok({"message": "OK"})

    return _dispatch(event, method, cat_id)


@require_auth
def _dispatch(event: dict, method: str, cat_id: str | None) -> dict:
    if method == "GET" and not cat_id:
        return _list()
    if method == "GET" and cat_id:
        return _get(cat_id)
    if method == "POST":
        return _create(event)
    if method == "PUT" and cat_id:
        return _update(cat_id, event)
    if method == "DELETE" and cat_id:
        return _delete(cat_id)
    return error("Not found.", 404)


def _list() -> dict:
    result = categories_table().scan()
    return ok({"items": result.get("Items", []), "count": result.get("Count", 0)})


def _get(cat_id: str) -> dict:
    result = categories_table().get_item(Key={"id": cat_id})
    item = result.get("Item")
    if not item:
        return error("Category not found.", 404)
    return ok(item)


def _create(event: dict) -> dict:
    try:
        body = json.loads(event.get("body") or "{}")
        req = CategoryCreate(**body)
    except (json.JSONDecodeError, TypeError):
        return error("Invalid JSON body.")
    except ValidationError as e:
        return error(e.errors()[0]["msg"])

    item = {"id": new_id(), "created_at": utcnow(), **req.model_dump()}
    categories_table().put_item(Item=item)
    return created(item)


def _update(cat_id: str, event: dict) -> dict:
    existing = categories_table().get_item(Key={"id": cat_id}).get("Item")
    if not existing:
        return error("Category not found.", 404)

    try:
        body = json.loads(event.get("body") or "{}")
        req = CategoryUpdate(**body)
    except (json.JSONDecodeError, TypeError):
        return error("Invalid JSON body.")
    except ValidationError as e:
        return error(e.errors()[0]["msg"])

    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    updates["updated_at"] = utcnow()

    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in updates)
    names = {f"#{k}": k for k in updates}
    values = {f":{k}": v for k, v in updates.items()}

    result = categories_table().update_item(
        Key={"id": cat_id},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )
    return ok(result["Attributes"])


def _delete(cat_id: str) -> dict:
    existing = categories_table().get_item(Key={"id": cat_id}).get("Item")
    if not existing:
        return error("Category not found.", 404)
    categories_table().delete_item(Key={"id": cat_id})
    return no_content()
