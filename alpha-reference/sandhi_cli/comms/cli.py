#!/usr/bin/env python3
"""
CLI tool for testing and managing the Sandhi communication pipeline.

Usage:
    python -m sandhi_cli.comms.cli validate
    python -m sandhi_cli.comms.cli test-email test@example.com
    python -m sandhi_cli.comms.cli test-sms +61412345678
    python -m sandhi_cli.comms.cli process --dry-run
    python -m sandhi_cli.comms.cli process --batch-size 20
    python -m sandhi_cli.comms.cli logs --limit 10
"""

import sys
import os
import argparse
import json

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from sandhi_cli.comms.config import (
    get_email_provider,
    get_sms_provider,
    validate_all_providers
)
from sandhi_cli.comms.base import EmailMessage, SMSMessage
from sandhi_cli.comms.processor import process_queue
import sqlite3


def cmd_validate(args):
    """Validate provider configuration."""
    print("Validating communication providers...\n")

    results = validate_all_providers(dry_run=False)

    # Email
    print("EMAIL PROVIDER:")
    if results['email']['valid']:
        print(f"  ✓ Valid: {results['email']['provider']}")
    else:
        print(f"  ✗ Invalid: {results['email']['error']}")

    # SMS
    print("\nSMS PROVIDER:")
    if results['sms']['valid']:
        print(f"  ✓ Valid: {results['sms']['provider']}")
    else:
        print(f"  ✗ Invalid: {results['sms']['error']}")

    # Overall status
    print("\n" + "=" * 60)
    if results['email']['valid'] and results['sms']['valid']:
        print("Status: All providers configured correctly ✓")
        return 0
    else:
        print("Status: Some providers need configuration ✗")
        return 1


def cmd_test_email(args):
    """Send a test email."""
    recipient = args.recipient
    dry_run = args.dry_run

    print(f"Sending test email to {recipient}...")
    if dry_run:
        print("(Dry run mode - no real email will be sent)\n")

    provider = get_email_provider(dry_run=dry_run)

    message = EmailMessage(
        to_email=recipient,
        to_name="Test Recipient",
        subject=args.subject or "Test Email from Sandhi",
        html_body=args.body or "<p>This is a test email from the Sandhi communication pipeline.</p>",
        text_body=args.body or "This is a test email from the Sandhi communication pipeline."
    )

    try:
        result = provider.send(message)

        print(f"Success: {result.success}")
        print(f"Provider: {provider.__class__.__name__}")
        print(f"Provider ID: {result.provider_id}")
        print(f"Status: {result.status}")

        if result.metadata:
            print(f"Metadata: {json.dumps(result.metadata, indent=2)}")

        return 0 if result.success else 1

    except Exception as e:
        print(f"Error: {e}")
        return 1


def cmd_test_sms(args):
    """Send a test SMS."""
    recipient = args.recipient
    dry_run = args.dry_run

    print(f"Sending test SMS to {recipient}...")
    if dry_run:
        print("(Dry run mode - no real SMS will be sent)\n")

    provider = get_sms_provider(dry_run=dry_run)

    message = SMSMessage(
        to_phone=recipient,
        body=args.body or "This is a test SMS from Sandhi."
    )

    try:
        result = provider.send(message)

        print(f"Success: {result.success}")
        print(f"Provider: {provider.__class__.__name__}")
        print(f"Provider ID: {result.provider_id}")
        print(f"Status: {result.status}")

        if result.metadata:
            print(f"Metadata: {json.dumps(result.metadata, indent=2)}")

        return 0 if result.success else 1

    except Exception as e:
        print(f"Error: {e}")
        return 1


def cmd_process(args):
    """Process the message queue."""
    batch_size = args.batch_size
    dry_run = args.dry_run

    print(f"Processing message queue (batch size: {batch_size})...")
    if dry_run:
        print("(Dry run mode - no real messages will be sent)\n")

    try:
        result = process_queue(
            db_path=args.db_path,
            batch_size=batch_size,
            dry_run=dry_run
        )

        print(f"\nStatus: {result['status']}")
        print(f"Processed: {result['processed']}")
        print(f"Sent: {result['sent']}")
        print(f"Failed: {result['failed']}")
        print(f"Retried: {result['retried']}")

        if args.verbose and result['messages']:
            print("\nDetails:")
            for msg in result['messages']:
                print(f"  Message {msg['message_id']} (Client {msg['client_id']}): {msg['result']}")

        return 0

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        if args.verbose:
            traceback.print_exc()
        return 1


def cmd_logs(args):
    """View communication logs."""
    print(f"Fetching communication logs (limit: {args.limit})...\n")

    try:
        conn = sqlite3.connect(args.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        query = "SELECT * FROM communication_logs WHERE 1=1"
        params = []

        if args.channel:
            query += " AND channel = ?"
            params.append(args.channel)

        if args.status:
            query += " AND status = ?"
            params.append(args.status)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(args.limit)

        c.execute(query, params)
        rows = c.fetchall()

        if not rows:
            print("No logs found.")
            return 0

        for row in rows:
            log = dict(row)
            print(f"[{log['created_at']}] {log['channel'].upper()}")
            print(f"  Message ID: {log['message_id']}")
            print(f"  Recipient: {log['recipient']}")
            print(f"  Status: {log['status']}")
            if log['provider_id']:
                print(f"  Provider ID: {log['provider_id']}")
            if log['error']:
                print(f"  Error: {log['error']}")
            print()

        conn.close()
        return 0

    except Exception as e:
        print(f"Error: {e}")
        return 1


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Sandhi Communication Pipeline CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # validate
    parser_validate = subparsers.add_parser('validate', help='Validate provider configuration')
    parser_validate.set_defaults(func=cmd_validate)

    # test-email
    parser_test_email = subparsers.add_parser('test-email', help='Send a test email')
    parser_test_email.add_argument('recipient', help='Email address')
    parser_test_email.add_argument('--subject', help='Email subject')
    parser_test_email.add_argument('--body', help='Email body')
    parser_test_email.add_argument('--dry-run', action='store_true', help='Simulate without sending')
    parser_test_email.set_defaults(func=cmd_test_email)

    # test-sms
    parser_test_sms = subparsers.add_parser('test-sms', help='Send a test SMS')
    parser_test_sms.add_argument('recipient', help='Phone number (E.164 format)')
    parser_test_sms.add_argument('--body', help='SMS body')
    parser_test_sms.add_argument('--dry-run', action='store_true', help='Simulate without sending')
    parser_test_sms.set_defaults(func=cmd_test_sms)

    # process
    parser_process = subparsers.add_parser('process', help='Process the message queue')
    parser_process.add_argument('--batch-size', type=int, default=10, help='Number of messages to process')
    parser_process.add_argument('--dry-run', action='store_true', help='Simulate without sending')
    parser_process.add_argument('--db-path', default='sandhi.db', help='Path to database')
    parser_process.add_argument('--verbose', action='store_true', help='Verbose output')
    parser_process.set_defaults(func=cmd_process)

    # logs
    parser_logs = subparsers.add_parser('logs', help='View communication logs')
    parser_logs.add_argument('--limit', type=int, default=10, help='Number of logs to show')
    parser_logs.add_argument('--channel', choices=['email', 'sms'], help='Filter by channel')
    parser_logs.add_argument('--status', help='Filter by status')
    parser_logs.add_argument('--db-path', default='sandhi.db', help='Path to database')
    parser_logs.set_defaults(func=cmd_logs)

    # Parse and execute
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
