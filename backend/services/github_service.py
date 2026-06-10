"""GitHub repository indexing and analysis service."""

import os
import re
from pathlib import Path

from github import Github
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database.models import Repository
from backend.rag.chunker import chunk_text
from backend.rag.embeddings import get_embedding_service
from backend.rag.llm import get_llm_service
from backend.rag.retriever import Retriever
from backend.vectorstore.qdrant_client import get_vector_store

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs",
    ".cpp", ".c", ".h", ".cs", ".rb", ".php", ".swift", ".kt",
    ".yaml", ".yml", ".json", ".toml", ".md", ".txt", ".sql",
    ".html", ".css", ".scss", ".vue", ".dart",
}

SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", "venv", ".venv",
    "dist", "build", ".next", "target", "vendor",
}


class GitHubService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embeddings = get_embedding_service()
        self.vector_store = get_vector_store()
        self.retriever = Retriever()
        self.llm = get_llm_service()
        self.github = Github(self.settings.github_token) if self.settings.github_token else Github()

    def _parse_repo_url(self, url: str) -> tuple[str, str]:
        pattern = r"github\.com[/:]([^/]+)/([^/.]+)"
        match = re.search(pattern, url)
        if not match:
            raise ValueError(f"Invalid GitHub URL: {url}")
        return match.group(1), match.group(2).replace(".git", "")

    def connect_and_index(self, db: Session, url: str) -> Repository:
        owner, name = self._parse_repo_url(url)

        existing = db.query(Repository).filter(Repository.url == url).first()
        if existing:
            return existing

        repo = Repository(
            name=name,
            url=url,
            owner=owner,
            status="processing",
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)

        try:
            gh_repo = self.github.get_repo(f"{owner}/{name}")
            repo.description = gh_repo.description
            repo.language = gh_repo.language

            local_path = Path(self.settings.repos_dir) / f"{owner}_{name}"
            repo.local_path = str(local_path)

            if not local_path.exists():
                local_path.mkdir(parents=True, exist_ok=True)
                self._clone_repo(url, local_path)

            files = self._collect_files(local_path)
            repo.file_count = len(files)

            all_chunks: list[dict] = []
            for file_info in files:
                chunks = chunk_text(
                    file_info["content"],
                    chunk_size=self.settings.chunk_size,
                    chunk_overlap=self.settings.chunk_overlap,
                    metadata={
                        "file_path": file_info["path"],
                        "filename": file_info["path"],
                        "language": file_info.get("language", ""),
                        "repo_name": name,
                    },
                )
                for chunk in chunks:
                    chunk["source_id"] = repo.id
                all_chunks.extend(chunks)

            if all_chunks:
                texts = [c["text"] for c in all_chunks]
                embeddings = self.embeddings.embed_batch(texts)
                self.vector_store.upsert_chunks("repositories", all_chunks, embeddings)

            repo.chunk_count = len(all_chunks)
            repo.status = "indexed"
        except Exception as exc:
            repo.status = f"error: {exc}"
            raise
        finally:
            db.commit()
            db.refresh(repo)

        return repo

    def _clone_repo(self, url: str, local_path: Path) -> None:
        import subprocess

        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(local_path)],
            check=True,
            capture_output=True,
            timeout=300,
        )

    def _collect_files(self, repo_path: Path) -> list[dict]:
        files: list[dict] = []
        for root, dirs, filenames in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fname in filenames:
                fpath = Path(root) / fname
                ext = fpath.suffix.lower()
                if ext not in CODE_EXTENSIONS:
                    continue
                try:
                    if fpath.stat().st_size > 100_000:
                        continue
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                    rel_path = str(fpath.relative_to(repo_path))
                    files.append({
                        "path": rel_path,
                        "content": f"File: {rel_path}\n\n{content}",
                        "language": ext.lstrip("."),
                    })
                except (OSError, UnicodeDecodeError):
                    continue
        return files

    def list_repositories(self, db: Session) -> list[Repository]:
        return db.query(Repository).order_by(Repository.created_at.desc()).all()

    def get_repository(self, db: Session, repo_id: int) -> Repository | None:
        return db.query(Repository).filter(Repository.id == repo_id).first()

    def delete_repository(self, db: Session, repo_id: int) -> bool:
        repo = self.get_repository(db, repo_id)
        if not repo:
            return False
        self.vector_store.delete_by_source("repositories", repo_id)
        if repo.local_path:
            import shutil
            shutil.rmtree(repo.local_path, ignore_errors=True)
        db.delete(repo)
        db.commit()
        return True

    def query(self, db: Session, query: str, repo_id: int | None = None) -> dict:
        results = self.retriever.retrieve(
            query, source_type="repositories", source_id=repo_id
        )
        context = self.retriever.format_context(results)
        answer = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are a senior software architect. "
                "Explain codebases, architecture, and implementation details clearly."
            ),
        )
        return {"answer": answer, "sources": self.retriever.get_sources(results)}

    def explain_structure(self, db: Session, repo_id: int) -> str:
        repo = self.get_repository(db, repo_id)
        if not repo or not repo.local_path:
            return "Repository not found or not indexed."

        structure = self._build_tree(Path(repo.local_path))
        return self.llm.generate(
            f"Explain the project structure of {repo.name}:\n\n{structure}",
            system_instruction="You are explaining a codebase folder structure to a new developer.",
        )

    def _build_tree(self, path: Path, prefix: str = "", max_depth: int = 4) -> str:
        if max_depth <= 0:
            return ""
        lines: list[str] = []
        try:
            entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return ""
        for entry in entries:
            if entry.name in SKIP_DIRS or entry.name.startswith("."):
                continue
            lines.append(f"{prefix}{entry.name}{'/' if entry.is_dir() else ''}")
            if entry.is_dir():
                lines.append(self._build_tree(entry, prefix + "  ", max_depth - 1))
        return "\n".join(lines)

    def analyze_dependencies(self, db: Session, repo_id: int) -> str:
        repo = self.get_repository(db, repo_id)
        if not repo or not repo.local_path:
            return "Repository not found."

        dep_files: list[str] = []
        dep_names = {
            "requirements.txt", "pyproject.toml", "package.json",
            "go.mod", "Cargo.toml", "pom.xml", "Gemfile",
        }
        repo_path = Path(repo.local_path)
        for name in dep_names:
            fpath = repo_path / name
            if fpath.exists():
                dep_files.append(f"=== {name} ===\n{fpath.read_text(encoding='utf-8', errors='ignore')}")

        if not dep_files:
            return "No standard dependency files found in this repository."

        return self.llm.generate(
            f"Analyze dependencies for {repo.name}:\n\n" + "\n\n".join(dep_files),
            system_instruction="You are analyzing project dependencies and their purposes.",
        )
