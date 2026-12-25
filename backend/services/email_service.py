import base64
from email.mime.text import MIMEText

import httpx

from backend.config.config import settings


class EmailError(Exception):
    pass


def is_configured() -> bool:
    return bool(
        settings.gmail_client_id
        and settings.gmail_client_secret
        and settings.gmail_refresh_token
        and settings.gmail_sender
    )


def get_access_token() -> str:
    try:
        with httpx.Client(timeout=30) as client:
            response = client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.gmail_client_id,
                    "client_secret": settings.gmail_client_secret,
                    "refresh_token": settings.gmail_refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            response.raise_for_status()
        return response.json()["access_token"]
    except (httpx.HTTPError, KeyError) as exc:
        raise EmailError(f"Gmail token refresh failed: {exc}")


def send_email(to: str, subject: str, body: str) -> None:
    if not is_configured():
        return
    token = get_access_token()
    message = MIMEText(body)
    message["To"] = to
    message["From"] = settings.gmail_sender
    message["Subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    try:
        with httpx.Client(timeout=30) as client:
            response = client.post(
                "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                headers={"Authorization": f"Bearer {token}"},
                json={"raw": raw},
            )
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise EmailError(f"Failed to send email: {exc}")


def notify_application_submitted(to: str, job_title: str, company_name: str) -> None:
    send_email(
        to,
        f"Application submitted: {job_title} at {company_name}",
        f"Your application for {job_title} at {company_name} was submitted "
        "successfully by the job application agent.",
    )


def notify_status_change(to: str, job_title: str, new_status: str) -> None:
    send_email(
        to,
        f"Application update: {job_title} — {new_status}",
        f"The status of your application for {job_title} is now: {new_status}.",
    )


def send_daily_report(to: str, report: dict) -> None:
    lines = [f"{key}: {value}" for key, value in report.items()]
    send_email(to, "Daily job application agent report", "\n".join(lines))
