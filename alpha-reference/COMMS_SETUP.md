# Sandhi Communication Pipeline Setup Guide

This guide walks through setting up the email/SMS communication infrastructure for Sandhi Alpha-0.6.

## Overview

The communication pipeline handles:
- Email delivery via Resend.com
- SMS delivery via Twilio
- Queue processing with retry logic
- Audit logging of all send attempts
- Dry-run testing mode

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs `requests==2.32.3` (needed for HTTP API calls).

### 2. Run Database Migration

Apply the communication logs migration:

```bash
sqlite3 sandhi.db < migrations/002_communication_logs.sql
```

Or let the system create it automatically on first use.

### 3. Configure Providers (Optional)

For testing, you can skip this step and use dry-run mode. For production, set these environment variables:

#### Email (Resend.com)

1. Sign up at https://resend.com
2. Get your API key from https://resend.com/api-keys
3. Set environment variables:

```bash
export EMAIL_PROVIDER="resend"
export RESEND_API_KEY="re_xxxxxxxxxxxxx"
export RESEND_FROM_EMAIL="astrology@sandhi.app"
export RESEND_FROM_NAME="Sandhi Astrology"
```

#### SMS (Twilio)

1. Sign up at https://www.twilio.com
2. Get credentials from https://www.twilio.com/console
3. Set environment variables:

```bash
export SMS_PROVIDER="twilio"
export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxx"
export TWILIO_AUTH_TOKEN="your_auth_token"
export TWILIO_FROM_NUMBER="+61412345678"
```

### 4. Validate Setup

```bash
cd sandhi_cli/comms
python cli.py validate
```

Expected output:
```
EMAIL PROVIDER:
  ✓ Valid: ResendProvider

SMS PROVIDER:
  ✓ Valid: TwilioProvider

Status: All providers configured correctly ✓
```

If credentials are not set, you'll see:
```
EMAIL PROVIDER:
  ✓ Valid: DryRunEmailProvider

SMS PROVIDER:
  ✓ Valid: DryRunSMSProvider
```

This is fine for testing!

## Usage Examples

### CLI Tool

The CLI provides easy testing and management:

```bash
# Validate configuration
python sandhi_cli/comms/cli.py validate

# Send test email (dry-run)
python sandhi_cli/comms/cli.py test-email test@example.com --dry-run

# Send test SMS (dry-run)
python sandhi_cli/comms/cli.py test-sms +61412345678 --dry-run

# Process queue (dry-run)
python sandhi_cli/comms/cli.py process --dry-run --batch-size 10

# View logs
python sandhi_cli/comms/cli.py logs --limit 20
```

For real sends, remove `--dry-run` and ensure providers are configured.

### API Endpoints

Start the API server:

```bash
cd /Users/gaura/Sandhi
python -m sandhi_cli.api_v2
```

Then use these endpoints:

#### Check Queue Status

```bash
curl http://localhost:8001/api/comms/status
```

#### Process Queue Now

```bash
# Dry-run (safe for testing)
curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=true&batch_size=10"

# Real send
curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=false&batch_size=10"
```

#### Send Test Message

```bash
curl -X POST http://localhost:8001/api/comms/test-send \
  -H "Content-Type: application/json" \
  -d '{
    "channel": "email",
    "recipient": "test@example.com",
    "subject": "Test",
    "body": "Hello from Sandhi!",
    "dry_run": true
  }'
```

#### View Logs

```bash
curl "http://localhost:8001/api/comms/logs?limit=50"
```

### Python API

```python
from sandhi_cli.comms.config import get_email_provider
from sandhi_cli.comms.base import EmailMessage

# Get provider (dry_run=True for testing)
provider = get_email_provider(dry_run=True)

# Create and send message
message = EmailMessage(
    to_email="client@example.com",
    to_name="John Doe",
    subject="Your Saturn Return",
    html_body="<p>Your Saturn Return begins next month.</p>",
    text_body="Your Saturn Return begins next month."
)

result = provider.send(message)
print(f"Sent! ID: {result.provider_id}, Status: {result.status}")
```

## Architecture

### Directory Structure

```
sandhi_cli/comms/
├── __init__.py           # Public API
├── base.py               # Provider abstractions
├── config.py             # Provider factory
├── processor.py          # Queue processing
├── cli.py                # CLI tool
├── example_usage.py      # Examples
├── README.md             # Full documentation
├── email/
│   ├── __init__.py
│   └── resend.py         # Resend provider
└── sms/
    ├── __init__.py
    └── twilio.py         # Twilio provider
```

### Flow

1. **Enqueue**: Messages are added to `message_queue` table via `/api/queue` endpoint
2. **Reserve**: Processor reserves messages (status: queued → reserved)
3. **Send**: Provider sends via API (Resend/Twilio)
4. **Log**: Attempt is logged to `communication_logs` table
5. **Update**: Status updated to sent/failed/queued (retry)

### Database Tables

#### message_queue

Existing table with these key fields:
- `id`, `client_id`, `subject`, `body`
- `status`: queued, reserved, sent, failed, cancelled
- `scheduled_for`: when to send
- `metadata`: JSON with retry count, etc.

#### communication_logs (NEW)

Tracks all send attempts:
- `message_id`: link to queue
- `channel`: email or sms
- `recipient`: email address or phone
- `status`: sent, failed, dry_run
- `provider_id`: Resend ID or Twilio SID
- `error`: error message if failed
- `metadata`: provider-specific details

## Testing

### Dry-Run Mode

**Always use dry-run mode for testing!**

```bash
# CLI
python sandhi_cli/comms/cli.py process --dry-run

# API
curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=true"

# Python
from sandhi_cli.comms.processor import process_queue
process_queue(db_path="sandhi.db", dry_run=True)
```

Dry-run mode:
- Prints messages to console
- Creates log entries with status='dry_run'
- Does NOT call external APIs
- Does NOT consume credits

### Without Credentials

If provider credentials are not set, the system automatically falls back to dry-run mode:

```
[EMAIL PROVIDER WARNING] RESEND_API_KEY environment variable is not set
[EMAIL PROVIDER] Returning dry-run provider instead
```

This is safe and useful for development!

## Production Deployment

### 1. Set Environment Variables

Add to your `.env` file or system environment:

```bash
# Email
EMAIL_PROVIDER=resend
RESEND_API_KEY=re_xxxxxxxxxxxxx
RESEND_FROM_EMAIL=astrology@sandhi.app
RESEND_FROM_NAME="Sandhi Astrology"

# SMS
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_NUMBER=+61412345678
```

### 2. Schedule Queue Processing

#### Option A: Cron Job

```bash
# Add to crontab (every 5 minutes)
*/5 * * * * curl -X POST "http://localhost:8001/api/comms/send-now?dry_run=false&batch_size=20"
```

#### Option B: Systemd Timer

Create `/etc/systemd/system/sandhi-comms.service`:

```ini
[Unit]
Description=Sandhi Communication Queue Processor

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /path/to/sandhi_cli/comms/cli.py process --batch-size 20
EnvironmentFile=/path/to/.env
```

Create `/etc/systemd/system/sandhi-comms.timer`:

```ini
[Unit]
Description=Sandhi Communication Queue Timer

[Timer]
OnBootSec=5min
OnUnitActiveSec=5min

[Install]
WantedBy=timers.target
```

Enable:
```bash
sudo systemctl enable sandhi-comms.timer
sudo systemctl start sandhi-comms.timer
```

#### Option C: Background Daemon

Create a simple daemon script:

```python
#!/usr/bin/env python3
import time
from sandhi_cli.comms.processor import process_queue

while True:
    result = process_queue(db_path="sandhi.db", batch_size=20, dry_run=False)
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Processed {result['sent']} messages")
    time.sleep(300)  # 5 minutes
```

Run with supervisor or systemd.

### 3. Monitor

Check logs regularly:

```bash
# Queue status
curl http://localhost:8001/api/comms/status

# Recent logs
curl "http://localhost:8001/api/comms/logs?limit=100"

# Failed messages
curl "http://localhost:8001/api/comms/logs?status=failed&limit=50"
```

## Troubleshooting

### Provider Not Configured

**Symptom**: Messages show status='dry_run' in logs

**Solution**: Set environment variables and restart API server

```bash
export RESEND_API_KEY="re_xxxxx"
python -m sandhi_cli.api_v2
```

### Messages Stuck in Queue

**Symptom**: Messages with status='queued' not being processed

**Solution**: Trigger processing manually:

```bash
curl -X POST "http://localhost:8001/api/comms/send-now?batch_size=50"
```

### Failed Messages

**Symptom**: Messages with status='failed' in queue

**Solution**: Check logs for error details:

```bash
curl "http://localhost:8001/api/comms/logs?status=failed" | jq '.[].error'
```

Common errors:
- Invalid email/phone format
- Rate limiting (wait and retry)
- Invalid API credentials (check environment variables)

### Database Issues

**Symptom**: Table 'communication_logs' doesn't exist

**Solution**: Run migration:

```bash
sqlite3 sandhi.db < migrations/002_communication_logs.sql
```

## Next Steps

1. **Test in dry-run mode**: Verify everything works without real sends
2. **Configure one provider**: Start with email (Resend.com)
3. **Send test message**: Use CLI or API to send a real test
4. **Schedule processing**: Set up cron job or systemd timer
5. **Monitor logs**: Check daily for failed messages

## Support

For questions or issues:
- Check the full documentation: `sandhi_cli/comms/README.md`
- Review examples: `sandhi_cli/comms/example_usage.py`
- Test with CLI: `python sandhi_cli/comms/cli.py --help`

---

Built for Sandhi Alpha-0.6
