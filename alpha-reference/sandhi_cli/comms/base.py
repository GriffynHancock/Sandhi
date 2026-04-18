"""
Base provider abstractions for email and SMS communications.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any


class ProviderError(Exception):
    """Raised when a provider operation fails."""
    pass


class ConfigError(Exception):
    """Raised when provider configuration is invalid or missing."""
    pass


@dataclass
class EmailMessage:
    """Represents an email message to be sent."""

    to_email: str
    to_name: str
    subject: str
    html_body: str
    text_body: str = ""
    from_email: Optional[str] = None
    from_name: Optional[str] = None
    reply_to: Optional[str] = None
    cc: Optional[List[str]] = None
    bcc: Optional[List[str]] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    tags: Optional[Dict[str, str]] = None

    def __post_init__(self):
        """Validate required fields."""
        if not self.to_email:
            raise ValueError("to_email is required")
        if not self.subject:
            raise ValueError("subject is required")
        if not self.html_body and not self.text_body:
            raise ValueError("at least one of html_body or text_body is required")


@dataclass
class SMSMessage:
    """Represents an SMS message to be sent."""

    to_phone: str
    body: str
    from_phone: Optional[str] = None
    media_urls: Optional[List[str]] = None

    def __post_init__(self):
        """Validate required fields."""
        if not self.to_phone:
            raise ValueError("to_phone is required")
        if not self.body:
            raise ValueError("body is required")
        # Validate SMS length
        if len(self.body) > 1600:
            raise ValueError("SMS body exceeds 1600 characters (recommended max)")


@dataclass
class SendResult:
    """Result of a send operation."""

    success: bool
    provider_id: str
    status: str
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseEmailProvider(ABC):
    """Abstract base class for email providers."""

    @abstractmethod
    def send(self, message: EmailMessage) -> SendResult:
        """
        Send an email message.

        Args:
            message: EmailMessage instance with all required fields

        Returns:
            SendResult with success status and provider details

        Raises:
            ProviderError: If the send operation fails
            ConfigError: If provider is not configured correctly
        """
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """
        Validate that the provider is configured correctly.

        Returns:
            True if configuration is valid

        Raises:
            ConfigError: If configuration is invalid with details
        """
        pass


class BaseSMSProvider(ABC):
    """Abstract base class for SMS providers."""

    @abstractmethod
    def send(self, message: SMSMessage) -> SendResult:
        """
        Send an SMS message.

        Args:
            message: SMSMessage instance with all required fields

        Returns:
            SendResult with success status and provider details

        Raises:
            ProviderError: If the send operation fails
            ConfigError: If provider is not configured correctly
        """
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """
        Validate that the provider is configured correctly.

        Returns:
            True if configuration is valid

        Raises:
            ConfigError: If configuration is invalid with details
        """
        pass


class DryRunEmailProvider(BaseEmailProvider):
    """Email provider for testing that doesn't actually send messages."""

    def send(self, message: EmailMessage) -> SendResult:
        """Simulate sending an email."""
        print(f"[DRY RUN EMAIL] To: {message.to_email}")
        print(f"[DRY RUN EMAIL] Subject: {message.subject}")
        print(f"[DRY RUN EMAIL] Body: {message.text_body or message.html_body[:100]}")

        return SendResult(
            success=True,
            provider_id="dry-run-email-123",
            status="dry_run",
            metadata={"to": message.to_email, "subject": message.subject}
        )

    def validate_config(self) -> bool:
        """Always valid for dry run."""
        return True


class DryRunSMSProvider(BaseSMSProvider):
    """SMS provider for testing that doesn't actually send messages."""

    def send(self, message: SMSMessage) -> SendResult:
        """Simulate sending an SMS."""
        print(f"[DRY RUN SMS] To: {message.to_phone}")
        print(f"[DRY RUN SMS] Body: {message.body}")

        return SendResult(
            success=True,
            provider_id="dry-run-sms-123",
            status="dry_run",
            metadata={"to": message.to_phone}
        )

    def validate_config(self) -> bool:
        """Always valid for dry run."""
        return True
