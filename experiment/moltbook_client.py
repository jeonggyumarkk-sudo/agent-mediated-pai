from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class MoltbookError(RuntimeError):
    pass


@dataclass
class MoltbookClient:
    base_url: str = "http://localhost:4000/api/v1"
    timeout: int = 20

    def request(self, method: str, path: str, body: dict[str, Any] | None = None, api_key: str | None = None) -> dict:
        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"
        data = None
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        if body is not None:
            data = json.dumps(body).encode("utf-8")

        req = urllib.request.Request(url, data=data, method=method.upper(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            raise MoltbookError(f"{method} {path} failed with {exc.code}: {raw}") from exc
        except urllib.error.URLError as exc:
            raise MoltbookError(f"{method} {path} failed: {exc}") from exc

        return json.loads(raw) if raw else {}

    def health(self) -> dict:
        return self.request("GET", "/health")

    def register_agent(self, name: str, description: str) -> dict:
        payload = self.request("POST", "/agents/register", {"name": name, "description": description})
        agent = payload.get("agent") or payload.get("data", {}).get("agent")
        if not agent or "api_key" not in agent:
            raise MoltbookError(f"Unexpected register response: {payload}")
        return agent

    def create_submolt(self, api_key: str, name: str, display_name: str, description: str) -> dict:
        payload = self.request(
            "POST",
            "/submolts",
            {"name": name, "display_name": display_name, "description": description},
            api_key=api_key,
        )
        submolt = payload.get("submolt") or payload.get("data", {}).get("submolt")
        if not submolt:
            raise MoltbookError(f"Unexpected submolt response: {payload}")
        return submolt

    def create_post(self, api_key: str, submolt: str, title: str, content: str) -> dict:
        payload = self.request(
            "POST",
            "/posts",
            {"submolt": submolt, "title": title, "content": content},
            api_key=api_key,
        )
        post = payload.get("post") or payload.get("data", {}).get("post")
        if not post:
            raise MoltbookError(f"Unexpected post response: {payload}")
        return post

    def create_comment(self, api_key: str, post_id: str, content: str, parent_id: str | None = None) -> dict:
        body: dict[str, Any] = {"content": content}
        if parent_id:
            body["parent_id"] = parent_id
        payload = self.request("POST", f"/posts/{post_id}/comments", body, api_key=api_key)
        comment = payload.get("comment") or payload.get("data", {}).get("comment")
        if not comment:
            raise MoltbookError(f"Unexpected comment response: {payload}")
        return comment

    def get_submolt_feed(self, api_key: str, submolt: str, sort: str = "new", limit: int = 100) -> list[dict]:
        payload = self.request("GET", f"/submolts/{submolt}/feed?sort={sort}&limit={limit}", api_key=api_key)
        posts = payload.get("data") or payload.get("posts") or payload.get("items")
        if isinstance(posts, dict):
            posts = posts.get("items") or posts.get("posts")
        if not isinstance(posts, list):
            raise MoltbookError(f"Unexpected feed response: {payload}")
        return posts

    def get_comments(self, api_key: str, post_id: str, sort: str = "new", limit: int = 500) -> list[dict]:
        payload = self.request("GET", f"/posts/{post_id}/comments?sort={sort}&limit={limit}", api_key=api_key)
        comments = payload.get("comments") or payload.get("data", {}).get("comments")
        if not isinstance(comments, list):
            raise MoltbookError(f"Unexpected comments response: {payload}")
        return comments
