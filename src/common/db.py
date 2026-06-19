"""
DynamoDB client — module-level singleton reused across warm Lambda invocations.
"""
import os
import boto3

_dynamodb = None


def get_table(name: str):
    global _dynamodb
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION", "ap-southeast-1"))
    return _dynamodb.Table(name)


def articles_table():
    return get_table(os.environ["ARTICLES_TABLE"])


def categories_table():
    return get_table(os.environ["CATEGORIES_TABLE"])


def users_table():
    return get_table(os.environ["USERS_TABLE"])
