"""HTTP client for Company Brain API."""

import os

import requests

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api")


class APIClient:
    def __init__(self, base_url: str = API_BASE):
        self.base_url = base_url

    def _handle_response(self, resp: requests.Response):
        if resp.ok:
            return resp.json()
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise requests.HTTPError(f"{resp.status_code} {detail}", response=resp)

    def _get(self, path: str, params: dict | None = None):
        resp = requests.get(f"{self.base_url}{path}", params=params, timeout=120)
        return self._handle_response(resp)

    def _post(self, path: str, json_data: dict | None = None, files=None, data=None):
        resp = requests.post(
            f"{self.base_url}{path}",
            json=json_data,
            files=files,
            data=data,
            timeout=300,
        )
        return self._handle_response(resp)

    def _delete(self, path: str):
        resp = requests.delete(f"{self.base_url}{path}", timeout=30)
        return self._handle_response(resp)

    def get_metrics(self):
        return self._get("/dashboard/metrics")

    def upload_document(self, file):
        return self._post("/documents/upload", files={"file": file})

    def list_documents(self):
        return self._get("/documents/")

    def delete_document(self, doc_id: int):
        return self._delete(f"/documents/{doc_id}")

    def query_documents(self, query: str):
        return self._post("/documents/query", json_data={"query": query})

    def summarize_documents(self):
        return self._post("/documents/summarize-all")

    def connect_repository(self, url: str):
        return self._post("/repositories/connect", json_data={"url": url})

    def list_repositories(self):
        return self._get("/repositories/")

    def delete_repository(self, repo_id: int):
        return self._delete(f"/repositories/{repo_id}")

    def query_repositories(self, query: str):
        return self._post("/repositories/query", json_data={"query": query})

    def explain_structure(self, repo_id: int):
        return self._get(f"/repositories/{repo_id}/structure")

    def analyze_dependencies(self, repo_id: int):
        return self._get(f"/repositories/{repo_id}/dependencies")

    def upload_meeting(self, file, title: str | None = None):
        data = {"title": title} if title else None
        return self._post("/meetings/upload", files={"file": file}, data=data)

    def list_meetings(self):
        return self._get("/meetings/")

    def delete_meeting(self, meeting_id: int):
        return self._delete(f"/meetings/{meeting_id}")

    def query_meetings(self, query: str):
        return self._post("/meetings/query", json_data={"query": query})

    def get_pending_tasks(self):
        return self._get("/meetings/actions/pending")

    def get_all_decisions(self):
        return self._get("/meetings/decisions/all")

    def create_memory(self, entry: dict):
        return self._post("/memory/", json_data=entry)

    def list_memory(self, category: str | None = None):
        params = {"category": category} if category else None
        return self._get("/memory/", params=params)

    def delete_memory(self, entry_id: int):
        return self._delete(f"/memory/{entry_id}")

    def query_memory(self, query: str):
        return self._post("/memory/query", json_data={"query": query})

    def send_chat(self, message: str, session_id: int | None = None):
        return self._post(
            "/chat/",
            json_data={"message": message, "session_id": session_id},
        )

    def list_chat_sessions(self):
        return self._get("/chat/sessions")

    def get_chat_messages(self, session_id: int):
        return self._get(f"/chat/sessions/{session_id}/messages")

    def delete_chat_session(self, session_id: int):
        return self._delete(f"/chat/sessions/{session_id}")

    def generate_report(self, report_type: str, title: str | None = None):
        return self._post(
            "/reports/generate",
            json_data={"report_type": report_type, "title": title},
        )

    def list_reports(self):
        return self._get("/reports/")

    def delete_report(self, report_id: int):
        return self._delete(f"/reports/{report_id}")

    def health_check(self):
        try:
            resp = requests.get(
                self.base_url.replace("/api", "") + "/health", timeout=5
            )
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def gemini_check(self):
        try:
            resp = requests.get(
                self.base_url.replace("/api", "") + "/health/gemini", timeout=15
            )
            return resp.json()
        except requests.RequestException:
            return {"ok": False, "error": "Could not reach backend"}
