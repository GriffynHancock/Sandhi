"""
SMS Gateway for Android™ provider implementation.

Uses the local server mode of the open-source SMSGate app:
  https://sms-gate.app / https://github.com/capcom6/android-sms-gateway

The Android app runs a local HTTP server on your phone. Your phone and the
Sandhi backend must be on the same network (or connected via Tailscale).

Setup:
  1. Install the SMS Gateway for Android app on your phone (Play Store or APK)
  2. Open the app, toggle "Local Server" on, tap "Offline" to start it
  3. The app shows your credentials (username + password) and IP address
  4. Configure Sandhi with those values (or scan the QR code in Settings)

Configuration:
    SMSGATE_HOST:     IP or hostname of the phone (e.g. 100.102.35.25)
    SMSGATE_PORT:     Port the app runs on (default: 8080)
    SMSGATE_LOGIN:    Username shown in the app
    SMSGATE_PASSWORD: Password shown in the app
    SMSGATE_FROM:     Phone number to send from (optional; app uses device default)
"""

import os
import requests
from requests.auth import HTTPBasicAuth
from typing import Optional

from ..base import BaseSMSProvider, SMSMessage, SendResult, ProviderError, ConfigError


class SMSGateProvider(BaseSMSProvider):
    """
    SMS provider using the SMS Gateway for Android™ local server.

    No Twilio account, no fees — uses your own phone's SIM to send real SMS.
    The phone must be reachable from the backend (same network or Tailscale).

    API docs: http://<phone-ip>:8080/docs  (Swagger UI, when app is running)
    """

    def __init__(self):
        self.host = os.getenv("SMSGATE_HOST", "").strip()
        self.port = int(os.getenv("SMSGATE_PORT", "8080"))
        self.login = os.getenv("SMSGATE_LOGIN", "").strip()
        self.password = os.getenv("SMSGATE_PASSWORD", "").strip()
        self.from_number = os.getenv("SMSGATE_FROM", "").strip() or None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def validate_config(self) -> bool:
        """Validate that required configuration is present and phone is reachable."""
        missing = []
        if not self.host:
            missing.append("SMSGATE_HOST")
        if not self.login:
            missing.append("SMSGATE_LOGIN")
        if not self.password:
            missing.append("SMSGATE_PASSWORD")

        if missing:
            raise ConfigError(
                f"Missing SMS Gateway configuration: {', '.join(missing)}. "
                f"Install the 'SMS Gateway for Android' app on your phone, "
                f"enable Local Server mode, then scan the QR code in Sandhi Settings."
            )

        # Quick reachability check
        try:
            resp = requests.get(
                f"{self.base_url}/health",
                auth=HTTPBasicAuth(self.login, self.password),
                timeout=3
            )
            if resp.status_code not in (200, 204):
                raise ConfigError(
                    f"SMS Gateway returned HTTP {resp.status_code}. "
                    f"Is the app running on {self.host}:{self.port}?"
                )
        except requests.exceptions.ConnectionError:
            raise ConfigError(
                f"Cannot reach SMS Gateway at {self.host}:{self.port}. "
                f"Check the phone is on and the app's Local Server is running."
            )
        except requests.exceptions.Timeout:
            raise ConfigError(
                f"Timeout connecting to SMS Gateway at {self.host}:{self.port}. "
                f"Check Tailscale or network connectivity."
            )

        return True

    def send(self, message: SMSMessage) -> SendResult:
        """
        Send an SMS via the local SMS Gateway for Android server.

        Args:
            message: SMSMessage with to_phone and body set

        Returns:
            SendResult with the gateway's message ID

        Raises:
            ProviderError: If the request fails
            ConfigError:   If credentials are not configured
        """
        if not self.host or not self.login or not self.password:
            raise ConfigError(
                "SMS Gateway not configured. "
                "Scan the QR code in Sandhi Settings to pair your phone."
            )

        payload = {
            "phoneNumbers": [message.to_phone],
            "textMessage": {"text": message.body},
        }

        try:
            response = requests.post(
                f"{self.base_url}/message",
                json=payload,
                auth=HTTPBasicAuth(self.login, self.password),
                timeout=15
            )

            if response.status_code in (200, 201, 202):
                data = response.json()
                msg_id = data.get("id", "unknown")
                state = data.get("state", "Pending")
                return SendResult(
                    success=True,
                    provider_id=msg_id,
                    status="sent" if state in ("Sent", "Delivered") else "queued",
                    metadata={
                        "to": message.to_phone,
                        "smsgate_id": msg_id,
                        "smsgate_state": state,
                        "gateway_host": self.host,
                    }
                )
            else:
                try:
                    err = response.json()
                    msg = err.get("message", response.text)
                except Exception:
                    msg = response.text
                raise ProviderError(
                    f"SMS Gateway error ({response.status_code}): {msg}"
                )

        except requests.exceptions.ConnectionError:
            raise ProviderError(
                f"Cannot reach SMS Gateway at {self.host}:{self.port}. "
                f"Is your phone's SMS Gateway app running?"
            )
        except requests.exceptions.Timeout:
            raise ProviderError(
                f"SMS Gateway at {self.host}:{self.port} timed out."
            )
        except ProviderError:
            raise
        except Exception as e:
            raise ProviderError(f"Unexpected error sending SMS via SMSGate: {e}")

    def ping(self) -> dict:
        """
        Check if the gateway is reachable and authenticated.
        Returns a dict with status info for the Settings UI.
        """
        if not self.host or not self.login or not self.password:
            return {"connected": False, "reason": "not_configured"}

        try:
            resp = requests.get(
                f"{self.base_url}/health",
                auth=HTTPBasicAuth(self.login, self.password),
                timeout=3
            )
            if resp.status_code in (200, 204):
                return {
                    "connected": True,
                    "host": self.host,
                    "port": self.port,
                }
            return {
                "connected": False,
                "reason": f"http_{resp.status_code}",
                "host": self.host,
            }
        except requests.exceptions.ConnectionError:
            return {"connected": False, "reason": "unreachable", "host": self.host}
        except requests.exceptions.Timeout:
            return {"connected": False, "reason": "timeout", "host": self.host}
        except Exception as e:
            return {"connected": False, "reason": str(e)}
