"""
Configuration and factory functions for communication providers.
"""

import os
from typing import Union

from .base import (
    BaseEmailProvider,
    BaseSMSProvider,
    DryRunEmailProvider,
    DryRunSMSProvider,
    ConfigError
)


def get_email_provider(dry_run: bool = False) -> BaseEmailProvider:
    """
    Get the configured email provider.

    Args:
        dry_run: If True, return a dry-run provider that doesn't send real emails

    Returns:
        Configured email provider instance

    Raises:
        ConfigError: If provider type is unknown or configuration is invalid

    Environment Variables:
        EMAIL_PROVIDER: Provider to use (default: 'resend')
            - 'resend': Use Resend.com
            - 'dry-run': Use dry-run provider (testing only)

    Example:
        export EMAIL_PROVIDER="resend"
        export RESEND_API_KEY="re_123..."
    """
    if dry_run:
        return DryRunEmailProvider()

    provider_type = os.getenv("EMAIL_PROVIDER", "resend").lower()

    if provider_type == "resend":
        from .email.resend import ResendProvider
        provider = ResendProvider()
        provider.validate_config()  # Raises ConfigError if misconfigured — let it propagate
        return provider

    elif provider_type == "dry-run":
        return DryRunEmailProvider()

    else:
        raise ConfigError(
            f"Unknown email provider: {provider_type}. "
            f"Supported providers: resend, dry-run"
        )


def get_sms_provider(dry_run: bool = False) -> BaseSMSProvider:
    """
    Get the configured SMS provider.

    Args:
        dry_run: If True, return a dry-run provider that doesn't send real SMS

    Returns:
        Configured SMS provider instance

    Raises:
        ConfigError: If provider type is unknown or configuration is invalid

    Environment Variables:
        SMS_PROVIDER: Provider to use (default: 'twilio')
            - 'twilio': Use Twilio
            - 'dry-run': Use dry-run provider (testing only)

    Example:
        export SMS_PROVIDER="twilio"
        export TWILIO_ACCOUNT_SID="ACxxx..."
        export TWILIO_AUTH_TOKEN="..."
        export TWILIO_FROM_NUMBER="+61412345678"
    """
    if dry_run:
        return DryRunSMSProvider()

    provider_type = os.getenv("SMS_PROVIDER", "twilio").lower()

    if provider_type == "twilio":
        from .sms.twilio import TwilioProvider
        provider = TwilioProvider()
        provider.validate_config()  # Raises ConfigError if misconfigured — let it propagate
        return provider

    elif provider_type == "smsgate":
        from .sms.smsgate import SMSGateProvider
        provider = SMSGateProvider()
        provider.validate_config()  # Raises ConfigError if not reachable — let it propagate
        return provider

    elif provider_type == "dry-run":
        return DryRunSMSProvider()

    else:
        raise ConfigError(
            f"Unknown SMS provider: {provider_type}. "
            f"Supported providers: twilio, smsgate, dry-run"
        )


def validate_all_providers(dry_run: bool = False) -> dict:
    """
    Validate all configured providers.

    Args:
        dry_run: If True, skip validation (always valid)

    Returns:
        Dictionary with validation results for each provider type
    """
    results = {
        "email": {"valid": False, "provider": None, "error": None},
        "sms": {"valid": False, "provider": None, "error": None}
    }

    # Validate email provider
    try:
        email_provider = get_email_provider(dry_run=dry_run)
        email_provider.validate_config()
        results["email"]["valid"] = True
        results["email"]["provider"] = email_provider.__class__.__name__
    except Exception as e:
        results["email"]["error"] = str(e)

    # Validate SMS provider
    try:
        sms_provider = get_sms_provider(dry_run=dry_run)
        sms_provider.validate_config()
        results["sms"]["valid"] = True
        results["sms"]["provider"] = sms_provider.__class__.__name__
    except Exception as e:
        results["sms"]["error"] = str(e)

    return results
