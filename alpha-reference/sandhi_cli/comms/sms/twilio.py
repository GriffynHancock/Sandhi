"""
Twilio SMS provider implementation.

Documentation: https://www.twilio.com/docs/sms/api/message-resource
"""

import os
import requests
from requests.auth import HTTPBasicAuth
from typing import Dict, Any

from ..base import BaseSMSProvider, SMSMessage, SendResult, ProviderError, ConfigError


class TwilioProvider(BaseSMSProvider):
    """
    SMS provider using Twilio API.

    Configuration:
        TWILIO_ACCOUNT_SID: Account SID from twilio.com
        TWILIO_AUTH_TOKEN: Auth token from twilio.com
        TWILIO_FROM_NUMBER: Phone number to send from (E.164 format: +61412345678)

    Example:
        export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxxxxxxxxxx"
        export TWILIO_AUTH_TOKEN="your_auth_token"
        export TWILIO_FROM_NUMBER="+61412345678"
    """

    BASE_URL = "https://api.twilio.com/2010-04-01"

    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.default_from_number = os.getenv("TWILIO_FROM_NUMBER")

    def validate_config(self) -> bool:
        """Validate that required configuration is present."""
        missing = []

        if not self.account_sid:
            missing.append("TWILIO_ACCOUNT_SID")
        if not self.auth_token:
            missing.append("TWILIO_AUTH_TOKEN")
        if not self.default_from_number:
            missing.append("TWILIO_FROM_NUMBER")

        if missing:
            raise ConfigError(
                f"Missing Twilio configuration: {', '.join(missing)}. "
                f"Get your credentials from https://www.twilio.com/console"
            )

        return True

    def send(self, message: SMSMessage) -> SendResult:
        """
        Send an SMS via Twilio API.

        Args:
            message: SMSMessage with all required fields

        Returns:
            SendResult with Twilio message SID and status

        Raises:
            ProviderError: If the API request fails
            ConfigError: If credentials are not configured
        """
        self.validate_config()

        # Build request payload
        payload: Dict[str, Any] = {
            "To": message.to_phone,
            "From": message.from_phone or self.default_from_number,
            "Body": message.body,
        }

        # Add media URLs if present (MMS)
        if message.media_urls:
            # Twilio expects MediaUrl as multiple fields (MediaUrl0, MediaUrl1, etc.)
            for idx, url in enumerate(message.media_urls):
                payload[f"MediaUrl{idx}"] = url

        # Make API request
        url = f"{self.BASE_URL}/Accounts/{self.account_sid}/Messages.json"

        try:
            response = requests.post(
                url,
                data=payload,
                auth=HTTPBasicAuth(self.account_sid, self.auth_token),
                timeout=30
            )

            if response.status_code in (200, 201):
                data = response.json()
                return SendResult(
                    success=True,
                    provider_id=data.get("sid", "unknown"),
                    status=data.get("status", "queued"),
                    metadata={
                        "to": message.to_phone,
                        "twilio_sid": data.get("sid"),
                        "twilio_status": data.get("status"),
                        "price": data.get("price"),
                        "price_unit": data.get("price_unit")
                    }
                )
            else:
                # API returned an error
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                error_msg = error_data.get("message", response.text)
                error_code = error_data.get("code")

                raise ProviderError(
                    f"Twilio API error ({response.status_code}, code {error_code}): {error_msg}"
                )

        except requests.exceptions.RequestException as e:
            raise ProviderError(f"Network error sending SMS via Twilio: {e}")
        except Exception as e:
            raise ProviderError(f"Unexpected error sending SMS via Twilio: {e}")
