"""
Sandhi Communications Module

Provides email and SMS messaging infrastructure with pluggable providers.
"""

from .base import (
    EmailMessage,
    SMSMessage,
    BaseEmailProvider,
    BaseSMSProvider,
    ProviderError,
    ConfigError
)
from .config import get_email_provider, get_sms_provider

__all__ = [
    'EmailMessage',
    'SMSMessage',
    'BaseEmailProvider',
    'BaseSMSProvider',
    'ProviderError',
    'ConfigError',
    'get_email_provider',
    'get_sms_provider',
]
