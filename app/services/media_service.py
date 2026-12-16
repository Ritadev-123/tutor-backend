from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings


class MediaService:
    """Reusable OOP service for validating and storing user avatar uploads."""

    ALLOWED_CONTENT_TYPES: dict[str, str] = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }

    def __init__(self, upload_dir: Path | None = None) -> None:
        self.base_dir = upload_dir or settings.UPLOAD_DIR
        self.avatars_dir = self.base_dir / "avatars"
        self.avatars_dir.mkdir(parents=True, exist_ok=True)

    async def save_avatar(self, file: UploadFile) -> str:
        if file.content_type not in self.ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only JPEG, PNG, and WebP images are allowed.",
            )

        content = await file.read()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded image file is empty.",
            )

        if len(content) > settings.max_avatar_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"Avatar image must be at most {settings.MAX_AVATAR_SIZE_MB} MB.",
            )

        ext = self.ALLOWED_CONTENT_TYPES[file.content_type]
        filename = f"{uuid.uuid4().hex}{ext}"
        target_path = self.avatars_dir / filename
        target_path.write_bytes(content)

        return f"/uploads/avatars/{filename}"

    def delete_avatar(self, avatar_url: str | None) -> None:
        if not avatar_url or not avatar_url.startswith("/uploads/avatars/"):
            return
        filename = Path(avatar_url).name
        target_path = self.avatars_dir / filename
        if target_path.is_file():
            target_path.unlink(missing_ok=True)
