# Sandhi Communication Pipeline

Backend infrastructure for sending email and SMS messages to clients based on astrological events.

## Architecture

```
sandhi_cli/comms/
├── __init__.py           # Public API exports
├── base.py               # Abstract provider interfaces
├── config.py             # Provider factory and configuration
├── processor.py          # Queue processing logic
├── email/
│   ├── __init__.py
│   └── resend.py         # Resend.com email provider
└── sms/
    ├── __init__.py
    └── twilio.py         # Twilio SMS provider
```

## Features

- **Provider Abstraction**: Pluggable email/SMS providers with a clean interface
- **Queue Processing**: Reliable message queue with atomic reservation
- **Retry Logic**: Automatic retry on failure (up to 3 attempts)
- **Dry Run Mode**: Test without sending real messages
- **Logging**: Complete audit trail of all send attempts
- **Error Handling**: Graceful degradation with clear error messages

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Providers

#### Email (Resend.com - Recommended)

```bash
export EMAIL_PROVIDER="resend"
export RESEND_API_KEY="re_xxxxxxxxxxxxx"
export RESEND_FROM_EMAIL="astrology@sandhi.app"
export RESEND_FROM_NAME="Sandhi Astrology"
```

Get your API key from: https://resend.com/api-keys

#### SMS (Twilio - Recommended)

```bash
export SMS_PROVIDER="twilio"
export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxx"
export TWILIO_AUTH_TOKEN="your_auth_token"
export TWILIO_FROM_NUMBER="+61412345678"
```

Get your credentials from: https://www.twilio.com/console

### 3. Run Database Migration

The communication logs table will be created automatically on first use, or you can run the migration manually:

```bash
sqlite3 sandhi.db < migrations/002_communication_logs.sql
```

## Usage

### API Endpoints

#### 1. Process Queue Now

```bash
# Dry run (simulate)
curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=true&batch_size=10"

# Real send
curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=false&batch_size=10"
```

Response:
```json
{
  "status": "success",
  "processed": 5,
  "sent": 4,
  "failed": 1,
  "retried": 1,
  "messages": [...]
}
```

#### 2. Get Queue Status

```bash
curl "http://localhost:8001/api/comms/status"
```

Response:
```json
{
  "queue": {
    "queued": 10,
    "reserved": 2,
    "sent": 45,
    "failed": 3,
    "cancelled": 1,
    "total": 61
  },
  "activity": {
    "last_24h": 12
  },
  "providers": {
    "email": {"valid": true, "provider": "ResendProvider", "error": null},
    "sms": {"valid": true, "provider": "TwilioProvider", "error": null}
  }
}
```

#### 3. Send Test Message

```bash
# Test email (dry run)
curl -X POST "http://localhost:8001/api/comms/test-send" \
  -H "Content-Type: application/json" \
  -d '{
    "channel": "email",
    "recipient": "test@example.com",
    "subject": "Test Message",
    "body": "This is a test.",
    "dry_run": true
  }'

# Test SMS (dry run)
curl -X POST "http://localhost:8001/api/comms/test-send" \
  -H "Content-Type: application/json" \
  -d '{
    "channel": "sms",
    "recipient": "+61412345678",
    "body": "This is a test SMS.",
    "dry_run": true
  }'
```

#### 4. Get Communication Logs

```bash
# All logs (last 50)
curl "http://localhost:8001/api/comms/logs"

# Filter by message ID
curl "http://localhost:8001/api/comms/logs?message_id=123"

# Filter by channel
curl "http://localhost:8001/api/comms/logs?channel=email&status=sent&limit=100"
```

### Python API

#### Send Email

```python
from sandhi_cli.comms.config import get_email_provider
from sandhi_cli.comms.base import EmailMessage

# Get provider
provider = get_email_provider(dry_run=False)

# Create message
message = EmailMessage(
    to_email="client@example.com",
    to_name="John Doe",
    subject="Your Saturn Return",
    html_body="<p>Your Saturn Return begins next month.</p>",
    text_body="Your Saturn Return begins next month."
)

# Send
result = provider.send(message)
print(f"Sent! ID: {result.provider_id}")
```

#### Send SMS

```python
from sandhi_cli.comms.config import get_sms_provider
from sandhi_cli.comms.base import SMSMessage

# Get provider
provider = get_sms_provider(dry_run=False)

# Create message
message = SMSMessage(
    to_phone="+61412345678",
    body="Reminder: Your consultation is tomorrow at 2pm."
)

# Send
result = provider.send(message)
print(f"Sent! SID: {result.provider_id}")
```

#### Process Queue

```python
from sandhi_cli.comms.processor import process_queue

# Process with dry run
result = process_queue(
    db_path="sandhi.db",
    batch_size=10,
    dry_run=True
)

print(f"Processed {result['sent']} messages")
```

### CLI Example

Run the example script:

```bash
cd sandhi_cli/comms
python example_usage.py
```

## Queue Processing

The processor follows this workflow:

1. **Reserve** messages atomically from the queue (status: `queued` → `reserved`)
2. **Send** via configured provider (email or SMS)
3. **Log** the attempt to `communication_logs` table
4. **Update** status:
   - Success: `reserved` → `sent`
   - Failure (attempts < 3): `reserved` → `queued` (retry)
   - Failure (attempts ≥ 3): `reserved` → `failed`

## Database Schema

### message_queue

Existing table for queued messages (see `migrations/001_message_queue.sql`)

### communication_logs

New table for tracking send attempts:

```sql
CREATE TABLE communication_logs (
    id INTEGER PRIMARY KEY,
    message_id INTEGER NOT NULL,
    channel TEXT NOT NULL,          -- 'email' or 'sms'
    recipient TEXT NOT NULL,
    status TEXT NOT NULL,            -- 'sent', 'failed', 'dry_run'
    provider_id TEXT,                -- Resend ID / Twilio SID
    error TEXT,
    metadata TEXT,                   -- JSON
    created_at TEXT NOT NULL,
    FOREIGN KEY(message_id) REFERENCES message_queue(id)
);
```

## Testing

### Dry Run Mode

All providers support dry-run mode for testing without real sends:

```python
provider = get_email_provider(dry_run=True)
result = provider.send(message)  # Prints to console, doesn't send
```

### Without Credentials

If credentials are not configured, the system automatically falls back to dry-run mode with a warning:

```
[EMAIL PROVIDER WARNING] RESEND_API_KEY environment variable is not set
[EMAIL PROVIDER] Returning dry-run provider instead
```

## Provider Implementation

### Adding a New Email Provider

```python
# sandhi_cli/comms/email/sendgrid.py
from ..base import BaseEmailProvider, EmailMessage, SendResult

class SendGridProvider(BaseEmailProvider):
    def __init__(self):
        self.api_key = os.getenv("SENDGRID_API_KEY")

    def validate_config(self) -> bool:
        if not self.api_key:
            raise ConfigError("SENDGRID_API_KEY not set")
        return True

    def send(self, message: EmailMessage) -> SendResult:
        # Implementation here
        pass
```

Then update `config.py`:

```python
def get_email_provider(dry_run=False):
    provider_type = os.getenv("EMAIL_PROVIDER", "resend")

    if provider_type == "sendgrid":
        from .email.sendgrid import SendGridProvider
        return SendGridProvider()
    # ... existing code
```

## Scheduled Processing

To process the queue on a schedule, use a cron job or systemd timer:

```bash
# Crontab: Process queue every 5 minutes
*/5 * * * * curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=false&batch_size=20"
```

Or create a dedicated daemon:

```python
import time
from sandhi_cli.comms.processor import process_queue

while True:
    result = process_queue(db_path="sandhi.db", batch_size=20, dry_run=False)
    print(f"Processed {result['sent']} messages")
    time.sleep(300)  # 5 minutes
```

## Error Handling

The system handles errors gracefully:

1. **Provider Errors**: Logged and retried (up to 3 attempts)
2. **Config Errors**: Falls back to dry-run mode with warnings
3. **Network Errors**: Retried with exponential backoff
4. **Invalid Data**: Logged and marked as failed (no retry)

## Environment Variables Reference

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `EMAIL_PROVIDER` | No | Email provider to use | `resend` (default) |
| `RESEND_API_KEY` | Yes (for Resend) | API key from resend.com | `re_123...` |
| `RESEND_FROM_EMAIL` | No | Default from email | `astrology@sandhi.app` |
| `RESEND_FROM_NAME` | No | Default from name | `Sandhi Astrology` |
| `SMS_PROVIDER` | No | SMS provider to use | `twilio` (default) |
| `TWILIO_ACCOUNT_SID` | Yes (for Twilio) | Account SID | `AC123...` |
| `TWILIO_AUTH_TOKEN` | Yes (for Twilio) | Auth token | `abc123...` |
| `TWILIO_FROM_NUMBER` | Yes (for Twilio) | Phone number (E.164) | `+61412345678` |

## Troubleshooting

### Provider Configuration Issues

```bash
# Check provider status
curl "http://localhost:8001/api/comms/status"

# Test with dry run
curl -X POST "http://localhost:8001/api/comms/test-send" \
  -H "Content-Type: application/json" \
  -d '{"channel": "email", "recipient": "test@example.com", "dry_run": true}'
```

### Queue Processing Issues

```bash
# Check queue status
curl "http://localhost:8001/api/queue?status=failed&limit=10"

# View logs for failed messages
curl "http://localhost:8001/api/comms/logs?status=failed&limit=50"
```

### Database Issues

```bash
# Check if tables exist
sqlite3 sandhi.db "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('message_queue', 'communication_logs')"

# Run migrations
sqlite3 sandhi.db < migrations/001_message_queue.sql
sqlite3 sandhi.db < migrations/002_communication_logs.sql
```

## License

Part of the Sandhi astrology platform.
