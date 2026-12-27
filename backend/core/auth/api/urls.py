from django.urls import path

from core.auth.api import account_views as account
from core.auth.api import login_views as login

urlpatterns = [
    path("session", login.SessionView.as_view()),
    path("login", login.LoginView.as_view()),
    path("second-factor/totp", login.TotpView.as_view()),
    path("second-factor/recovery-code", login.RecoveryCodeView.as_view()),
    path("second-factor/passkey/options", login.PasskeyOptionsView.as_view()),
    path("second-factor/passkey", login.PasskeyView.as_view()),
    path("enrollment/totp", login.EnrollmentView.as_view()),
    path("enrollment/totp/confirm", login.ConfirmEnrollmentView.as_view()),
    path("me", account.MeView.as_view()),
    path("logout", account.LogoutView.as_view()),
    path("password", account.PasswordView.as_view()),
    path("recovery-codes", account.RecoveryCodesView.as_view()),
    path("second-factor/reset", account.ResetSecondFactorView.as_view()),
    path("passkeys", account.PasskeysView.as_view()),
    path("passkeys/options", account.NewPasskeyOptionsView.as_view()),
    path("passkeys/<uuid:pk>", account.PasskeyDetailView.as_view()),
]
