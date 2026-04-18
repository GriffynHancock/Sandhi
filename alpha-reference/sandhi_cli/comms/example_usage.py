#!/usr/bin/env python3
"""
Example usage of the Sandhi communication pipeline.

This script demonstrates:
1. Testing provider configuration
2. Sending test messages
3. Processing the queue
4. Viewing logs
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from sandhi_cli.comms.config import (
    get_email_provider,
    get_sms_provider,
    validate_all_providers
)
from sandhi_cli.comms.base import EmailMessage, SMSMessage
from sandhi_cli.comms.processor import process_queue


def example_1_validate_providers():
    """Example 1: Validate provider configuration."""
    print("\n=== Example 1: Validate Providers ===\n")

    results = validate_all_providers(dry_run=False)

    print("Email Provider:")
    print(f"  Valid: {results['email']['valid']}")
    print(f"  Provider: {results['email']['provider']}")
    if results['email']['error']:
        print(f"  Error: {results['email']['error']}")

    print("\nSMS Provider:")
    print(f"  Valid: {results['sms']['valid']}")
    print(f"  Provider: {results['sms']['provider']}")
    if results['sms']['error']:
        print(f"  Error: {results['sms']['error']}")


def example_2_send_test_email():
    """Example 2: Send a test email."""
    print("\n=== Example 2: Send Test Email ===\n")

    # Get provider (dry_run=True for testing)
    provider = get_email_provider(dry_run=True)

    # Create message
    message = EmailMessage(
        to_email="client@example.com",
        to_name="Test Client",
        subject="Your Saturn Return is Approaching",
        html_body="<p>Hello! Your Saturn Return begins next month.</p>",
        text_body="Hello! Your Saturn Return begins next month."
    )

    # Send
    result = provider.send(message)

    print(f"Success: {result.success}")
    print(f"Provider ID: {result.provider_id}")
    print(f"Status: {result.status}")
    print(f"Metadata: {result.metadata}")


def example_3_send_test_sms():
    """Example 3: Send a test SMS."""
    print("\n=== Example 3: Send Test SMS ===\n")

    # Get provider (dry_run=True for testing)
    provider = get_sms_provider(dry_run=True)

    # Create message
    message = SMSMessage(
        to_phone="+61412345678",
        body="Reminder: Your consultation is tomorrow at 2pm."
    )

    # Send
    result = provider.send(message)

    print(f"Success: {result.success}")
    print(f"Provider ID: {result.provider_id}")
    print(f"Status: {result.status}")
    print(f"Metadata: {result.metadata}")


def example_4_process_queue():
    """Example 4: Process the message queue."""
    print("\n=== Example 4: Process Queue ===\n")

    # Process with dry_run=True for testing
    result = process_queue(
        db_path="sandhi.db",
        batch_size=5,
        dry_run=True
    )

    print(f"Status: {result['status']}")
    print(f"Processed: {result['processed']}")
    print(f"Sent: {result['sent']}")
    print(f"Failed: {result['failed']}")
    print(f"Retried: {result['retried']}")

    if result['messages']:
        print("\nFirst message:")
        msg = result['messages'][0]
        print(f"  Message ID: {msg['message_id']}")
        print(f"  Client ID: {msg['client_id']}")
        print(f"  Result: {msg['result']}")


def example_5_real_send():
    """Example 5: Send real emails (requires valid credentials)."""
    print("\n=== Example 5: Real Send (Commented Out) ===\n")
    print("To send real messages, uncomment the code below and set environment variables:\n")

    print("""
    # Set environment variables:
    # export RESEND_API_KEY="re_123..."
    # export RESEND_FROM_EMAIL="astrology@sandhi.app"

    # Then uncomment and run:
    # provider = get_email_provider(dry_run=False)
    # message = EmailMessage(
    #     to_email="real-client@example.com",
    #     to_name="Real Client",
    #     subject="Your Astrological Update",
    #     html_body="<p>Your personalized astrological update...</p>",
    #     text_body="Your personalized astrological update..."
    # )
    # result = provider.send(message)
    # print(f"Sent! Provider ID: {result.provider_id}")
    """)


def main():
    """Run all examples."""
    print("=" * 60)
    print("Sandhi Communication Pipeline - Example Usage")
    print("=" * 60)

    try:
        example_1_validate_providers()
        example_2_send_test_email()
        example_3_send_test_sms()
        example_4_process_queue()
        example_5_real_send()

        print("\n" + "=" * 60)
        print("All examples completed successfully!")
        print("=" * 60)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
