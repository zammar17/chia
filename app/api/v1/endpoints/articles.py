from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_role
from app.db.session import get_db
from app.models.article import Article
from app.models.user import User, UserRole
from app.schemas.article import ArticleCreate, ArticleUpdate, ArticleResponse

router = APIRouter()


@router.get("/", response_model=List[ArticleResponse], summary="List articles")
def list_articles(
    search: Optional[str] = Query(None, description="Search by title or content"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(Article)
    if search:
        q = q.filter(
            (Article.title.ilike(f"%{search}%")) | (Article.content.ilike(f"%{search}%"))
        )
    return q.offset(offset).limit(limit).all()


@router.get("/{article_id}", response_model=ArticleResponse, summary="Get article by ID")
def get_article(
    article_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


@router.post("/", response_model=ArticleResponse, status_code=201, summary="Create article")
def create_article(
    payload: ArticleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    article = Article(title=payload.title, content=payload.content, author_id=current_user.id)
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


@router.put("/{article_id}", response_model=ArticleResponse, summary="Update article")
def update_article(
    article_id: int,
    payload: ArticleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    # user: only own articles; editor: any article; admin: any article
    if current_user.role == UserRole.user and article.author_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your article")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(article, field, value)
    db.commit()
    db.refresh(article)
    return article


@router.delete("/{article_id}", status_code=204, summary="Delete article")
def delete_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    if current_user.role == UserRole.user and article.author_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your article")
    if current_user.role == UserRole.editor:
        raise HTTPException(status_code=403, detail="Editors cannot delete articles")

    db.delete(article)
    db.commit()
