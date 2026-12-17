from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import RoleChecker, get_current_user, get_db
from app.core.config import settings
from app.core.security import CookieManager
from app.models.user import User, UserRole
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MyProfileResponse,
    MyProfileUpdateRequest,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    UserResponse,
    VerifyEmailRequest,
)
from app.schemas.base import MessageResponse
from app.services.auth_service import AuthService
from app.services.email_service import EmailService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> AuthResponse:
    service = AuthService(db)
    user = service.register_user(payload)
    raw_token = service.create_verification_token(user)
    verification_link = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
    background_tasks.add_task(
        EmailService().send_verification_email,
        to_email=user.email,
        full_name=user.full_name,
        verification_link=verification_link,
    )
    return AuthResponse(
        message="Account registered successfully. Please check your email to verify your account.",
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    user, token = AuthService(db).authenticate_user(
        email=payload.email,
        password=payload.password,
        allowed_roles={UserRole.STUDENT, UserRole.TEACHER},
    )
    CookieManager.set_auth_cookie(response, token, settings.COOKIE_NAME)
    return AuthResponse(
        message="Logged in successfully.",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response) -> MessageResponse:
    CookieManager.clear_auth_cookie(response, settings.COOKIE_NAME)
    return MessageResponse(message="Logged out successfully.")


@router.post("/admin/login", response_model=AuthResponse)
def admin_login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    user, token = AuthService(db).authenticate_user(
        email=payload.email,
        password=payload.password,
        allowed_roles={UserRole.ADMIN},
    )
    CookieManager.set_auth_cookie(response, token, settings.ADMIN_COOKIE_NAME)
    return AuthResponse(
        message="Admin logged in successfully.",
        user=UserResponse.model_validate(user),
    )


@router.post("/admin/logout", response_model=MessageResponse)
def admin_logout(response: Response) -> MessageResponse:
    CookieManager.clear_auth_cookie(response, settings.ADMIN_COOKIE_NAME)
    return MessageResponse(message="Admin logged out successfully.")


@router.get("/admin/me", response_model=UserResponse)
def get_admin_me(
    current_admin: User = Depends(RoleChecker([UserRole.ADMIN])),
) -> UserResponse:
    return UserResponse.model_validate(current_admin)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get("/me/profile", response_model=MyProfileResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MyProfileResponse:
    return AuthService(db).get_my_profile(current_user)


@router.patch("/me/profile", response_model=MyProfileResponse)
def update_my_profile(
    payload: MyProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MyProfileResponse:
    return AuthService(db).update_my_profile(current_user, payload)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    AuthService(db).change_password(
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    return MessageResponse(message="Password changed successfully.")


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MessageResponse:
    result = AuthService(db).request_password_reset(payload.email)
    if result is not None:
        user, raw_token = result
        reset_link = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
        background_tasks.add_task(
            EmailService().send_password_reset_email,
            to_email=user.email,
            full_name=user.full_name,
            reset_link=reset_link,
        )
    return MessageResponse(
        message="If an account with that email exists, a password reset link has been sent to your email."
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AuthService(db).reset_password(
        raw_token=payload.token,
        new_password=payload.new_password,
    )
    return MessageResponse(message="Password has been reset successfully.")


@router.post("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    updated_user = await AuthService(db).update_avatar(current_user, file)
    return UserResponse.model_validate(updated_user)


@router.delete("/me/avatar", response_model=UserResponse)
def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    updated_user = AuthService(db).remove_avatar(current_user)
    return UserResponse.model_validate(updated_user)


@router.get("/admin-check", response_model=MessageResponse)
def admin_check(
    _: User = Depends(RoleChecker([UserRole.ADMIN])),
) -> MessageResponse:
    return MessageResponse(message="Admin access verified.")


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AuthService(db).verify_email(payload.token)
    return MessageResponse(message="Email verified successfully. You can now log in.")


@router.post("/resend-verification", response_model=MessageResponse)
def resend_verification(
    payload: ResendVerificationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MessageResponse:
    result = AuthService(db).resend_verification(payload.email)
    if result:
        user, raw_token = result
        verification_link = (
            f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
        )
        background_tasks.add_task(
            EmailService().send_verification_email,
            to_email=user.email,
            full_name=user.full_name,
            verification_link=verification_link,
        )
    return MessageResponse(
        message="If your account exists and is unverified, a verification link has been sent to your email."
    )
