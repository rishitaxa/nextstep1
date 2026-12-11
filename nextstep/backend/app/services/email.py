"""Email service with SendGrid and console fallback."""
from __future__ import annotations

import logging
from typing import List, Optional

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, HtmlContent

from app.core.config import get_settings
from app.core.logging import get_logger


settings = get_settings()
logger = get_logger(__name__)


class EmailService:
    def __init__(self):
        self.client = None
        if settings.sendgrid_api_key:
            self.client = SendGridAPIClient(settings.sendgrid_api_key)

    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        unsubscribe_token: Optional[str] = None,
    ) -> bool:
        """Send email via SendGrid or log to console."""
        from_email = Email(settings.sendgrid_from_email, settings.sendgrid_from_name)
        to = To(to_email)

        if not text_content:
            # Simple HTML to text conversion
            import re
            text_content = re.sub("<[^<]+?>", "", html_content)

        mail = Mail(from_email, to, subject, Content("text/plain", text_content), HtmlContent(html_content))

        # Add unsubscribe header
        if unsubscribe_token:
            unsubscribe_url = f"{settings.frontend_url}/unsubscribe?token={unsubscribe_token}"
            mail.add_header("List-Unsubscribe", f"<{unsubscribe_url}>")

        if self.client:
            try:
                response = self.client.send(mail)
                logger.info("Email sent via SendGrid", to=to_email, status=response.status_code)
                return True
            except Exception as e:
                logger.error("SendGrid error", error=str(e), to=to_email)
                return False
        else:
            # Console fallback
            logger.info("EMAIL (console fallback)", to=to_email, subject=subject, body=text_content[:500])
            return True

    async def send_verification_email(self, email: str, token: str) -> bool:
        """Send email verification."""
        verify_url = f"{settings.frontend_url}/verify-email?token={token}"
        html = f"""
        <h2>Verify your NextStep account</h2>
        <p>Click the link below to verify your email address:</p>
        <p><a href="{verify_url}">Verify Email</a></p>
        <p>This link expires in 24 hours.</p>
        <p>If you didn't create an account, you can ignore this email.</p>
        """
        return await self.send_email(email, "Verify your NextStep account", html)

    async def send_password_reset_email(self, email: str, token: str) -> bool:
        """Send password reset email."""
        reset_url = f"{settings.frontend_url}/reset-password?token={token}"
        html = f"""
        <h2>Reset your NextStep password</h2>
        <p>Click the link below to reset your password:</p>
        <p><a href="{reset_url}">Reset Password</a></p>
        <p>This link expires in 1 hour.</p>
        <p>If you didn't request this, you can ignore this email.</p>
        """
        return await self.send_email(email, "Reset your NextStep password", html)

    async def send_job_alert_email(
        self,
        email: str,
        jobs: List[dict],
        frequency: str,
        unsubscribe_token: str,
    ) -> bool:
        """Send job alert email (instant, daily, or weekly)."""
        if not jobs:
            return True

        job_cards = ""
        for job in jobs[:5]:
            match_score = job.get("match_score", 0)
            reason = job.get("reason", "")
            missing = job.get("missing_skills", [])
            missing_str = ", ".join(missing[:3]) if missing else "None"

            job_cards += f"""
            <div style="border: 1px solid #e5e7eb; border-radius: 8px; padding: 16px; margin: 12px 0;">
                <h3 style="margin: 0 0 8px 0;"><a href="{job.get('apply_url')}" style="color: #2563eb;">{job.get('title')}</a></h3>
                <p style="margin: 4px 0; color: #6b7280;">{job.get('company')} • {job.get('city', '')}, {job.get('country', '')} • {job.get('employment_type', '').replace('_', ' ').title()}</p>
                <p style="margin: 8px 0;"><strong>Match: {match_score}%</strong></p>
                <p style="margin: 4px 0; color: #374151;">{reason}</p>
                <p style="margin: 4px 0; color: #6b7280;"><strong>Missing skills:</strong> {missing_str}</p>
                <a href="{job.get('apply_url')}" style="display: inline-block; background: #2563eb; color: white; padding: 8px 16px; border-radius: 4px; text-decoration: none;">Apply Now</a>
            </div>
            """

        freq_label = {"instant": "Instant Alert", "daily": "Daily Digest", "weekly": "Weekly Digest"}.get(frequency, "Job Alert")

        html = f"""
        <h2>{freq_label}: {len(jobs)} new match{'' if len(jobs) == 1 else 'es'}</h2>
        <p>We found {len(jobs)} new job{'' if len(jobs) == 1 else 's'} matching your profile.</p>
        {job_cards}
        <hr style="margin: 24px 0;">
        <p style="color: #6b7280; font-size: 14px;">
            <a href="{settings.frontend_url}/unsubscribe?token={unsubscribe_token}">Unsubscribe from job alerts</a> |
            <a href="{settings.frontend_url}/settings">Manage notification preferences</a>
        </p>
        """

        subject = f"NextStep {freq_label}: {len(jobs)} new job match{'' if len(jobs) == 1 else 'es'}"
        return await self.send_email(email, subject, html, unsubscribe_token=unsubscribe_token)