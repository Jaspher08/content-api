"""
Articles Lambda — CRUD endpoints, JWT-protected.
"""
import json
from boto3.dynamodb.conditions import Key
from pydantic import ValidationError
from src.common.auth import require_auth
from src.common.db import articles_table
from src.common.models import ArticleCreate, ArticleUpdate, new_id, utcnow
from src.common.response import ok, created, no_content, error


def _route(event: dict) -> tuple[str, str, str | None]:
    ctx = event.get("requestContext", {}).get("http", {})
    article_id = (event.get("pathParameters") or {}).get("id")
    return ctx.get("method", ""), ctx.get("path", ""), article_id


def lambda_handler(event: dict, context) -> dict:
    method, path, article_id = _route(event)

    if method == "OPTIONS":
        return ok({"message": "OK"})

    return _dispatch(event, method, article_id)


@require_auth
def _dispatch(event: dict, method: str, article_id: str | None) -> dict:
    if method == "GET" and not article_id:
        return _list(event)
    if method == "GET" and article_id:
        return _get(article_id)
    if method == "POST":
        return _create(event)
    if method == "PUT" and article_id:
        return _update(article_id, event)
    if method == "DELETE" and article_id:
        return _delete(article_id)
    return error("Not found.", 404)


def _list(event: dict) -> dict:
    params = event.get("queryStringParameters") or {}
    category_id = params.get("category_id")
    table = articles_table()

    if category_id:
        result = table.query(
            IndexName="category-index",
            KeyConditionExpression=Key("category_id").eq(category_id),
            ScanIndexForward=False,
            Limit=20,
        )
    else:
        result = table.scan(Limit=20)

    return ok({"items": result.get("Items", []), "count": result.get("Count", 0)})


def _get(article_id: str) -> dict:
    result = articles_table().get_item(Key={"id": article_id})
    item = result.get("Item")
    if not item:
        return error("Article not found.", 404)
    return ok(item)


def _create(event: dict) -> dict:
    try:
        body = json.loads(event.get("body") or "{}")
        req = ArticleCreate(**body)
    except (json.JSONDecodeError, TypeError):
        return error("Invalid JSON body.")
    except ValidationError as e:
        return error(e.errors()[0]["msg"])

    user = event["_user"]
    item = {
        "id": new_id(),
        "author_id": user["sub"],
        "author_email": user["email"],
        "created_at": utcnow(),
        "updated_at": utcnow(),
        **req.model_dump(),
    }
    articles_table().put_item(Item=item)
    return created(item)


def _update(article_id: str, event: dict) -> dict:
    existing = articles_table().get_item(Key={"id": article_id}).get("Item")
    if not existing:
        return error("Article not found.", 404)

    try:
        body = json.loads(event.get("body") or "{}")
        req = ArticleUpdate(**body)
    except (json.JSONDecodeError, TypeError):
        return error("Invalid JSON body.")
    except ValidationError as e:
        return error(e.errors()[0]["msg"])

    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    updates["updated_at"] = utcnow()

    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in updates)
    names = {f"#{k}": k for k in updates}
    values = {f":{k}": v for k, v in updates.items()}

    result = articles_table().update_item(
        Key={"id": article_id},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )
    return ok(result["Attributes"])


def _delete(article_id: str) -> dict:
    existing = articles_table().get_item(Key={"id": article_id}).get("Item")
    if not existing:
        return error("Article not found.", 404)
    articles_table().delete_item(Key={"id": article_id})
    return no_content()
