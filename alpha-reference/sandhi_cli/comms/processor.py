"""
Queue processor for sending emails and SMS messages.

This module handles:
- Reserving messages from the queue
- Sending via configured providers
- Updating message status
- Retry logic for failed messages
- Logging all send attempts
"""

import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any, List

from . import queue as queue_module
from .config import get_email_provider, get_sms_provider
from .base import EmailMessage, SMSMessage, ProviderError, ConfigError


class ProcessorError(Exception):
    """Raised when queue processing fails."""
    pass


def get_db(db_path: str):
    """Get database connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def log_communication(
    db_path: str,
    message_id: int,
    channel: str,
    recipient: str,
    status: str,
    provider_id: Optional[str] = None,
    error: Optional[str] = None,
    metadata: Optional[Dict] = None
) -> int:
    """
    Log a communication attempt to the database.

    Args:
        db_path: Path to SQLite database
        message_id: ID of the queued message
        channel: 'email' or 'sms'
        recipient: Email address or phone number
        status: 'sent', 'failed', 'dry_run'
        provider_id: ID from the provider (e.g., Resend message ID)
        error: Error message if failed
        metadata: Additional metadata to store

    Returns:
        ID of the log entry
    """
    conn = get_db(db_path)
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()

        # Check if communication_logs table exists
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='communication_logs'")
        if not c.fetchone():
            # Create table if it doesn't exist
            c.execute("""
                CREATE TABLE IF NOT EXISTS communication_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id INTEGER NOT NULL,
                    channel TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    status TEXT NOT NULL,
                    provider_id TEXT,
                    error TEXT,
                    metadata TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(message_id) REFERENCES message_queue(id) ON DELETE CASCADE
                )
            """)
            c.execute("CREATE INDEX IF NOT EXISTS idx_comm_logs_message_id ON communication_logs(message_id)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_comm_logs_created_at ON communication_logs(created_at)")

        meta_json = json.dumps(metadata) if metadata else None

        c.execute("""
            INSERT INTO communication_logs
            (message_id, channel, recipient, status, provider_id, error, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (message_id, channel, recipient, status, provider_id, error, meta_json, now))

        log_id = c.lastrowid
        conn.commit()
        return log_id
    finally:
        conn.close()


def send_email_for_message(
    message: Dict,
    client_email: str,
    provider,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Send an email for a queued message.

    Args:
        message: Message dict from queue
        client_email: Client's email address
        provider: Email provider instance
        dry_run: If True, don't actually send

    Returns:
        SendResult dict with status

    Raises:
        ProviderError: If send fails
    """
    email_msg = EmailMessage(
        to_email=client_email,
        to_name=f"Client #{message['client_id']}",  # Could be enhanced with real name
        subject=message['subject'],
        html_body=message['body'],
        text_body=message['body'],  # Simple fallback
        tags={'message_id': str(message['id']), 'client_id': str(message['client_id'])}
    )

    result = provider.send(email_msg)
    return {
        'success': result.success,
        'provider_id': result.provider_id,
        'status': result.status,
        'error': result.error,
        'metadata': result.metadata
    }


def send_sms_for_message(
    message: Dict,
    client_phone: str,
    provider,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Send an SMS for a queued message.

    Args:
        message: Message dict from queue
        client_phone: Client's phone number
        provider: SMS provider instance
        dry_run: If True, don't actually send

    Returns:
        SendResult dict with status

    Raises:
        ProviderError: If send fails
    """
    # Use subject + body for SMS (keep it concise)
    sms_body = f"{message['subject']}\n\n{message['body'][:140]}"

    sms_msg = SMSMessage(
        to_phone=client_phone,
        body=sms_body
    )

    result = provider.send(sms_msg)
    return {
        'success': result.success,
        'provider_id': result.provider_id,
        'status': result.status,
        'error': result.error,
        'metadata': result.metadata
    }


def process_message(
    message: Dict,
    db_path: str,
    email_provider,
    sms_provider,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Process a single message: send it and update status.

    Args:
        message: Message dict from queue
        db_path: Path to database
        email_provider: Email provider instance
        sms_provider: SMS provider instance
        dry_run: If True, simulate sending without real API calls

    Returns:
        Result dict with status
    """
    message_id = message['id']
    client_id = message['client_id']

    # Get client contact info
    conn = get_db(db_path)
    try:
        c = conn.cursor()
        c.execute("SELECT email, phone FROM clients WHERE id = ?", (client_id,))
        row = c.fetchone()
        if not row:
            raise ProcessorError(f"Client {client_id} not found")

        client_email = row['email']
        client_phone = row['phone']
    finally:
        conn.close()

    # Determine channel (default to email for now)
    # In the future, this could be configurable per message
    channel = 'email' if client_email else 'sms' if client_phone else None

    if not channel:
        error = "No valid contact method (email or phone) for client"
        log_communication(
            db_path, message_id, 'email', 'unknown', 'failed',
            error=error
        )
        return {'success': False, 'error': error, 'channel': None}

    # Attempt to send
    try:
        if channel == 'email':
            result = send_email_for_message(message, client_email, email_provider, dry_run)
            recipient = client_email
        else:  # sms
            result = send_sms_for_message(message, client_phone, sms_provider, dry_run)
            recipient = client_phone

        # Log the attempt
        log_communication(
            db_path,
            message_id,
            channel,
            recipient,
            result['status'],
            provider_id=result.get('provider_id'),
            error=result.get('error'),
            metadata=result.get('metadata')
        )

        # Update message status
        if result['success']:
            # Import here to avoid circular dependency
            from .. import queue as queue_mod
            queue_mod.update_message_status(message_id, 'sent')
            return {'success': True, 'channel': channel, 'recipient': recipient}
        else:
            # Failed - handle retry logic
            return handle_failed_message(message, db_path, result['error'])

    except (ProviderError, ConfigError) as e:
        # Provider error - log and handle retry
        error_msg = str(e)
        log_communication(
            db_path, message_id, channel,
            client_email if channel == 'email' else client_phone,
            'failed', error=error_msg
        )
        return handle_failed_message(message, db_path, error_msg)

    except Exception as e:
        # Unexpected error
        error_msg = f"Unexpected error: {e}"
        log_communication(
            db_path, message_id, channel or 'unknown', 'unknown', 'failed',
            error=error_msg
        )
        return handle_failed_message(message, db_path, error_msg)


def handle_failed_message(message: Dict, db_path: str, error: str) -> Dict[str, Any]:
    """
    Handle a failed message with retry logic.

    Args:
        message: Message dict
        db_path: Path to database
        error: Error message

    Returns:
        Result dict
    """
    message_id = message['id']

    # Get current attempt count from metadata
    metadata = message.get('metadata', {})
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except:
            metadata = {}

    attempts = metadata.get('send_attempts', 0) + 1
    max_attempts = 3

    conn = get_db(db_path)
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()

        if attempts < max_attempts:
            # Retry - update metadata and reset to queued
            metadata['send_attempts'] = attempts
            metadata['last_error'] = error
            metadata['last_attempt'] = now

            c.execute("""
                UPDATE message_queue
                SET status = 'queued', metadata = ?, updated_at = ?
                WHERE id = ?
            """, (json.dumps(metadata), now, message_id))

            conn.commit()
            return {
                'success': False,
                'error': error,
                'retry': True,
                'attempts': attempts,
                'max_attempts': max_attempts
            }
        else:
            # Max attempts reached - mark as failed
            metadata['send_attempts'] = attempts
            metadata['last_error'] = error
            metadata['last_attempt'] = now

            c.execute("""
                UPDATE message_queue
                SET status = 'failed', metadata = ?, updated_at = ?
                WHERE id = ?
            """, (json.dumps(metadata), now, message_id))

            conn.commit()
            return {
                'success': False,
                'error': f"Failed after {attempts} attempts: {error}",
                'retry': False,
                'attempts': attempts,
                'max_attempts': max_attempts
            }
    finally:
        conn.close()


def process_queue(
    db_path: str = "sandhi.db",
    batch_size: int = 10,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Process the message queue: reserve messages, send them, update status.

    Args:
        db_path: Path to SQLite database
        batch_size: Number of messages to process in one batch
        dry_run: If True, simulate sending without real API calls

    Returns:
        Summary dict with processing results
    """
    # Get providers
    email_provider = get_email_provider(dry_run=dry_run)
    sms_provider = get_sms_provider(dry_run=dry_run)

    # Reserve messages from queue
    from .. import queue as queue_mod
    messages = queue_mod.reserve_next_batch(batch_size)

    if not messages:
        return {
            'status': 'success',
            'processed': 0,
            'sent': 0,
            'failed': 0,
            'retried': 0,
            'messages': []
        }

    # Process each message
    results = []
    sent_count = 0
    failed_count = 0
    retried_count = 0

    for message in messages:
        result = process_message(
            message, db_path, email_provider, sms_provider, dry_run
        )

        if result['success']:
            sent_count += 1
        elif result.get('retry'):
            retried_count += 1
        else:
            failed_count += 1

        results.append({
            'message_id': message['id'],
            'client_id': message['client_id'],
            'result': result
        })

    return {
        'status': 'success',
        'processed': len(messages),
        'sent': sent_count,
        'failed': failed_count,
        'retried': retried_count,
        'messages': results
    }
