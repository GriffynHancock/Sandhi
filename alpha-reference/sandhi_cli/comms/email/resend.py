"""
Resend.com email provider implementation.

Documentation: https://resend.com/docs/api-reference/emails/send-email
"""

import os
import requests
from typing import Dict, Any

from ..base import BaseEmailProvider, EmailMessage, SendResult, ProviderError, ConfigError


class ResendProvider(BaseEmailProvider):
    """
    Email provider using Resend.com API.

    Configuration:
        RESEND_API_KEY: API key from resend.com
        RESEND_FROM_EMAIL: Default from email (optional, can be set per-message)
        RESEND_FROM_NAME: Default from name (optional)

    Example:
        export RESEND_API_KEY="re_123456..."
        export RESEND_FROM_EMAIL="astrology@sandhi.app"
        export RESEND_FROM_NAME="Sandhi Astrology"
    """

    BASE_URL = "https://api.resend.com"

    def __init__(self):
        self.api_key = os.getenv("RESEND_API_KEY")
        # Default to Resend's verified test sender until RESEND_FROM_EMAIL is set with a verified domain
        self.default_from_email = os.getenv("RESEND_FROM_EMAIL", "onboarding@resend.dev")
        self.default_from_name = os.getenv("RESEND_FROM_NAME", "Sandhi Astrology")

    def validate_config(self) -> bool:
        """Validate that required configuration is present."""
        if not self.api_key:
            raise ConfigError(
                "RESEND_API_KEY environment variable is not set. "
                "Get your API key from https://resend.com/api-keys"
            )
        return True

    def send(self, message: EmailMessage) -> SendResult:
        """
        Send an email via Resend API.

        Args:
            message: EmailMessage with all required fields

        Returns:
            SendResult with Resend message ID and status

        Raises:
            ProviderError: If the API request fails
            ConfigError: If credentials are not configured
        """
        self.validate_config()

        # Build request payload
        payload: Dict[str, Any] = {
            "from": self._format_from_address(message),
            "to": [f"{message.to_name} <{message.to_email}>"] if message.to_name else [message.to_email],
            "subject": message.subject,
        }

        # Add body content
        if message.html_body:
            payload["html"] = message.html_body
        if message.text_body:
            payload["text"] = message.text_body

        # Optional fields
        if message.reply_to:
            payload["reply_to"] = message.reply_to

        if message.cc:
            payload["cc"] = message.cc

        if message.bcc:
            payload["bcc"] = message.bcc

        if message.tags:
            payload["tags"] = [{"name": k, "value": v} for k, v in message.tags.items()]

        # Make API request
        try:
            response = requests.post(
                f"{self.BASE_URL}/emails",
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                return SendResult(
                    success=True,
                    provider_id=data.get("id", "unknown"),
                    status="sent",
                    metadata={
                        "to": message.to_email,
                        "subject": message.subject,
                        "resend_id": data.get("id")
                    }
                )
            else:
                # API returned an error
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                error_msg = error_data.get("message", response.text)

                raise ProviderError(
                    f"Resend API error ({response.status_code}): {error_msg}"
                )

        except requests.exceptions.RequestException as e:
            raise ProviderError(f"Network error sending email via Resend: {e}")
        except Exception as e:
            raise ProviderError(f"Unexpected error sending email via Resend: {e}")

    def _format_from_address(self, message: EmailMessage) -> str:
        """Format the from address with optional name."""
        from_email = message.from_email or self.default_from_email
        from_name = message.from_name or self.default_from_name

        if from_name:
            return f"{from_name} <{from_email}>"
        return from_email
