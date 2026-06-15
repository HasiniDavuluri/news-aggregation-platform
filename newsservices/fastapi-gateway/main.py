import base64
import json
import os
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

SPRING_BACKEND_URL = os.getenv(
    "SPRING_BACKEND_URL",
    "http://localhost:8080"
)

NODE_BACKEND_URL = os.getenv(
    "NODE_BACKEND_URL",
    "http://localhost:5000"
)

app = FastAPI(title="News Aggregation API Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MOCK_CATEGORIES = [
    {"id": "general", "name": "General"},
    {"id": "business", "name": "Business"},
    {"id": "technology", "name": "Technology"},
    {"id": "sports", "name": "Sports"},
    {"id": "entertainment", "name": "Entertainment"},
]

MOCK_ARTICLES = [
    {
        "uuid": "mock-001",
        "title": "University Review System Stabilized",
        "description": "The news aggregation platform now routes traffic through a FastAPI gateway with Spring Boot authentication.",
        "url": "https://example.com/review-system",
        "image_url": None,
        "published_at": "2026-05-26T09:00:00Z",
        "source": "Campus Tech Desk",
        "category": "technology",
    },
    {
        "uuid": "mock-002",
        "title": "Role Based Reading Experience Launched",
        "description": "User, manager, and admin navigation views are generated from JWT role claims.",
        "url": "https://example.com/role-based-news",
        "image_url": None,
        "published_at": "2026-05-26T10:00:00Z",
        "source": "News Platform Lab",
        "category": "general",
    },
    {
        "uuid": "mock-003",
        "title": "Gateway Mock Layer Replaces Pending Mongo Service",
        "description": "FastAPI temporarily serves stable mock articles while the Node and MongoDB service is pending.",
        "url": "https://example.com/gateway-mock",
        "image_url": None,
        "published_at": "2026-05-26T11:00:00Z",
        "source": "Backend Review Board",
        "category": "business",
    },
]


# JWT Decode
def decode_role_id(authorization: str | None) -> int | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None

    token = authorization.replace("Bearer ", "", 1)
    parts = token.split(".")

    if len(parts) != 3:
        return None

    payload = parts[1] + "=" * (-len(parts[1]) % 4)

    try:
        claims = json.loads(
            base64.urlsafe_b64decode(payload.encode()).decode()
        )
    except (ValueError, json.JSONDecodeError):
        return None

    return claims.get("role_id")


# Spring Boot Forwarding
async def forward_to_spring(
    request: Request,
    path: str,
    authorization: str | None = None,
) -> Response:

    headers = {}

    if authorization:
        headers["Authorization"] = authorization

    content_type = request.headers.get("content-type")

    if content_type:
        headers["Content-Type"] = content_type

    body = await request.body()

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            backend_response = await client.request(
                request.method,
                f"{SPRING_BACKEND_URL}{path}",
                content=body,
                headers=headers,
            )

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Spring Boot service is not reachable: {exc}",
        ) from exc

    return Response(
        content=backend_response.content,
        status_code=backend_response.status_code,
        media_type=backend_response.headers.get("content-type"),
    )


# Node.js Forwarding
async def forward_to_node(
    request: Request,
    path: str,
) -> Response:

    body = await request.body()

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            backend_response = await client.request(
                request.method,
                f"{NODE_BACKEND_URL}{path}",
                content=body,
                headers={
                    "Content-Type": request.headers.get(
                        "content-type",
                        "application/json",
                    )
                },
            )

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Node service is not reachable: {exc}",
        ) from exc

    return Response(
        content=backend_response.content,
        status_code=backend_response.status_code,
        media_type=backend_response.headers.get("content-type"),
    )


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "UP",
        "spring_backend": SPRING_BACKEND_URL,
        "node_backend": NODE_BACKEND_URL,
    }


# Spring Auth Gateway
@app.api_route(
    "/api/auth/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE"],
)
async def auth_gateway(
    path: str,
    request: Request,
    authorization: str | None = Header(default=None),
) -> Response:
    return await forward_to_spring(
        request,
        f"/api/auth/{path}",
        authorization,
    )


# Categories
@app.get("/api/news/categories")
async def get_categories():
    return MOCK_CATEGORIES


# Feed
@app.get("/api/news/feed")
async def get_feed(
    category: str | None = None,
    limit: int = 9,
):
    articles = MOCK_ARTICLES

    if category:
        articles = [
            article
            for article in articles
            if article["category"] == category
        ]

    return articles[:limit]


# Search
@app.get("/api/news/search")
async def search_news(
    q: str = "",
    authorization: str | None = Header(default=None),
):

    role_id = decode_role_id(authorization)
    normalized_query = q.strip().lower()

    if normalized_query:
        articles = [
            article
            for article in MOCK_ARTICLES
            if normalized_query in article["title"].lower()
            or normalized_query in article["description"].lower()
            or normalized_query in article["category"].lower()
        ]
    else:
        articles = MOCK_ARTICLES

    return {
        "role_id": role_id,
        "query": q,
        "results": articles,
    }


# Legacy Users Gateway
@app.api_route(
    "/users/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE"],
)
async def legacy_users_gateway(
    path: str,
    request: Request,
    authorization: str | None = Header(default=None),
):
    return await forward_to_spring(
        request,
        f"/users/{path}",
        authorization,
    )


# -------------------------
# NODE.JS COMMENT GATEWAY
# -------------------------

@app.api_route(
    "/api/comments",
    methods=["GET", "POST"],
)
async def comments_gateway(
    request: Request,
):
    return await forward_to_node(
        request,
        "/comments",
    )


@app.api_route(
    "/api/comments/{comment_id}",
    methods=["PUT", "DELETE"],
)
async def comment_gateway(
    comment_id: str,
    request: Request,
):
    return await forward_to_node(
        request,
        f"/comments/{comment_id}",
    )