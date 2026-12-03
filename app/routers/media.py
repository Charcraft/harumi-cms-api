from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.database import get_db
from app.db.models import User
from app.schemas.media import MediaAssetOut
from app.services import media_service

router = APIRouter(prefix="/api/v1/media", tags=["Biblioteca de Medios"])


@router.get("", response_model=list[MediaAssetOut], summary="Listar imagenes de la galeria y subidas")
def list_media(db: Session = Depends(get_db)) -> list[MediaAssetOut]:
    return media_service.list_media(db)


@router.post("", response_model=MediaAssetOut, status_code=201, summary="Subir imagen multipart con alt_text obligatorio y validacion MIME")
async def upload_media(
    file: UploadFile = File(...),
    alt_text: str = Form(..., min_length=3),
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> MediaAssetOut:
    return await media_service.upload_media(db, file=file, alt_text=alt_text, actor=user.email)


@router.delete("/{media_id}", status_code=204, summary="Eliminar imagen subida")
def delete_media(
    media_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> Response:
    media_service.delete_media(db, media_id, actor=user.email)
    return Response(status_code=204)
