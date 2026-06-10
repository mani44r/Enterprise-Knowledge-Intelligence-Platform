"""GitHub repository API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.schemas import QueryRequest, RepositoryCreate, RepositoryResponse
from backend.services.github_service import GitHubService

router = APIRouter(prefix="/repositories", tags=["Repositories"])


@router.post("/connect", response_model=RepositoryResponse)
def connect_repository(
    request: RepositoryCreate,
    db: Session = Depends(get_db),
):
    service = GitHubService()
    try:
        repo = service.connect_and_index(db, request.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Indexing failed: {exc}") from exc
    return repo


@router.get("/", response_model=list[RepositoryResponse])
def list_repositories(db: Session = Depends(get_db)):
    return GitHubService().list_repositories(db)


@router.get("/{repo_id}", response_model=RepositoryResponse)
def get_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = GitHubService().get_repository(db, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo


@router.delete("/{repo_id}")
def delete_repository(repo_id: int, db: Session = Depends(get_db)):
    if not GitHubService().delete_repository(db, repo_id):
        raise HTTPException(status_code=404, detail="Repository not found")
    return {"message": "Repository deleted"}


@router.post("/query")
def query_repositories(request: QueryRequest, db: Session = Depends(get_db)):
    return GitHubService().query(db, request.query)


@router.get("/{repo_id}/structure")
def explain_structure(repo_id: int, db: Session = Depends(get_db)):
    explanation = GitHubService().explain_structure(db, repo_id)
    return {"explanation": explanation}


@router.get("/{repo_id}/dependencies")
def analyze_dependencies(repo_id: int, db: Session = Depends(get_db)):
    analysis = GitHubService().analyze_dependencies(db, repo_id)
    return {"analysis": analysis}
