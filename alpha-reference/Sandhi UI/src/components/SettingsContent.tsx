import React, { useEffect, useState, useCallback } from 'react';
import {
  fetchSettings,
  updateSettings,
  pingSmGateway,
  fetchSmsGateQr,
  SettingsResponse,
} from '../lib/api';

// ─── Types ────────────────────────────────────────────────────────────────────

interface GatewayStatus {
  connected: boolean;
  host?: string;
  port?: number;
  reason?: string;
}

// ─── Sub-components ────────────────────────────────────────────────────────────

function StatusDot({ connected }: { connected: boolean | null }) {
  if (connected === null)
    return <span className="w-2 h-2 rounded-full bg-vscode-text-muted inline-block" />;
  return (
    <span
      className={`w-2 h-2 rounded-full inline-block ${
        connected ? 'bg-green-400' : 'bg-red-400'
      }`}
    />
  );
}

function FieldRow({
  label,
  value,
  sensitive,
  isSet,
  onChange,
  placeholder,
  type = 'text',
}: {
  label: string;
  value: string;
  sensitive: boolean;
  isSet?: boolean;
  onChange: (v: string) => void;
  placeholder?: string;
  type?: string;
}) {
  return (
    <div className="flex items-center gap-3 py-2">
      <span className="text-xs text-vscode-text-muted w-40 shrink-0">{label}</span>
      {sensitive ? (
        <div className="flex items-center gap-2 flex-1">
          <input
            type="password"
            className="flex-1 bg-vscode-bg border border-vscode-border rounded px-2 py-1 text-xs text-vscode-text font-mono focus:outline-none focus:border-vscode-accent"
            placeholder={isSet ? '••••••••' : placeholder || 'not set'}
            value={value}
            onChange={(e) => onChange(e.target.value)}
          />
          {isSet && !value && (
            <span className="text-xs text-green-400">set</span>
          )}
        </div>
      ) : (
        <input
          type={type}
          className="flex-1 bg-vscode-bg border border-vscode-border rounded px-2 py-1 text-xs text-vscode-text font-mono focus:outline-none focus:border-vscode-accent"
          placeholder={placeholder || 'not set'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </div>
  );
}

// ─── Main Component ────────────────────────────────────────────────────────────

export function SettingsContent() {
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Local editable values
  const [smsgateHost, setSmsgateHost] = useState('');
  const [smsgatePort, setSmsgatePort] = useState('8080');
  const [smsgateLogin, setSmsgateLogin] = useState('');
  const [smsgatePassword, setSmsgatePassword] = useState('');
  const [smsgateFrom, setSmsgateFrom] = useState('');
  const [smsProvider, setSmsProvider] = useState('smsgate');
  const [emailProvider, setEmailProvider] = useState('resend');
  const [resendFromEmail, setResendFromEmail] = useState('');
  const [resendFromName, setResendFromName] = useState('');
  const [resendApiKey, setResendApiKey] = useState('');
  const [resendApiKeySet, setResendApiKeySet] = useState(false);
  const [twilioAccountSid, setTwilioAccountSid] = useState('');
  const [twilioAccountSidSet, setTwilioAccountSidSet] = useState(false);
  const [twilioAuthToken, setTwilioAuthToken] = useState('');
  const [twilioAuthTokenSet, setTwilioAuthTokenSet] = useState(false);
  const [twilioFromNumber, setTwilioFromNumber] = useState('');

  // Gateway status
  const [gatewayStatus, setGatewayStatus] = useState<GatewayStatus | null>(null);
  const [pinging, setPinging] = useState(false);

  // QR code
  const [qrDataUri, setQrDataUri] = useState<string | null>(null);
  const [qrLoading, setQrLoading] = useState(false);
  const [qrError, setQrError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchSettings();
      setSettings(data);

      setSmsgateHost(data.SMSGATE_HOST?.value ?? '');
      setSmsgatePort(data.SMSGATE_PORT?.value ?? '8080');
      setSmsgateLogin(data.SMSGATE_LOGIN?.value ?? '');
      // password — don't pre-fill even if set, user must re-enter to change
      setSmsgateFrom(data.SMSGATE_FROM?.value ?? '');
      setSmsProvider(data.SMS_PROVIDER?.value ?? 'smsgate');
      setEmailProvider(data.EMAIL_PROVIDER?.value ?? 'resend');
      setResendFromEmail(data.RESEND_FROM_EMAIL?.value ?? '');
      setResendFromName(data.RESEND_FROM_NAME?.value ?? '');
      setResendApiKeySet(!!data.RESEND_API_KEY?.set);
      setTwilioAccountSidSet(!!data.TWILIO_ACCOUNT_SID?.set);
      setTwilioAuthTokenSet(!!data.TWILIO_AUTH_TOKEN?.set);
      setTwilioFromNumber(data.TWILIO_FROM_NUMBER?.value ?? '');

      setGatewayStatus(data._smsgate_status ?? null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      const updates: Record<string, string> = {
        SMSGATE_HOST: smsgateHost,
        SMSGATE_PORT: smsgatePort,
        SMSGATE_LOGIN: smsgateLogin,
        SMSGATE_FROM: smsgateFrom,
        SMS_PROVIDER: smsProvider,
        EMAIL_PROVIDER: emailProvider,
        RESEND_FROM_EMAIL: resendFromEmail,
        RESEND_FROM_NAME: resendFromName,
      };
      // Only include password if user typed something
      if (smsgatePassword) updates.SMSGATE_PASSWORD = smsgatePassword;
      if (resendApiKey) updates.RESEND_API_KEY = resendApiKey;
      if (twilioAccountSid) updates.TWILIO_ACCOUNT_SID = twilioAccountSid;
      if (twilioAuthToken) updates.TWILIO_AUTH_TOKEN = twilioAuthToken;
      updates.TWILIO_FROM_NUMBER = twilioFromNumber;

      await updateSettings(updates);
      setSaved(true);
      setSmsgatePassword(''); // clear after save
      setResendApiKey('');
      setTwilioAccountSid('');
      setTwilioAuthToken('');
      await load();
      setTimeout(() => setSaved(false), 3000);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const handlePing = async () => {
    setPinging(true);
    try {
      const result = await pingSmGateway();
      setGatewayStatus(result);
    } catch {
      setGatewayStatus({ connected: false, reason: 'request_failed' });
    } finally {
      setPinging(false);
    }
  };

  const handleShowQr = async () => {
    setQrLoading(true);
    setQrError(null);
    setQrDataUri(null);
    try {
      const result = await fetchSmsGateQr();
      setQrDataUri(result.data_uri);
    } catch (e: any) {
      setQrError(e.message);
    } finally {
      setQrLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center text-vscode-text-muted text-xs uppercase tracking-widest">
        Loading settings...
      </div>
    );
  }

  const gatewayConnected = gatewayStatus?.connected ?? null;

  return (
    <div className="flex-1 overflow-y-auto p-8 max-w-3xl mx-auto">
      <h1 className="text-lg font-bold text-vscode-text uppercase tracking-widest mb-8">
        Settings
      </h1>

      {/* ── SMS Gateway for Android ────────────────────────────────────── */}
      <section className="mb-8">
        <div className="flex items-center justify-between mb-1">
          <h2 className="text-xs font-bold uppercase tracking-widest text-vscode-accent">
            SMS Gateway · Own Phone
          </h2>
          <div className="flex items-center gap-2">
            <StatusDot connected={gatewayConnected} />
            <span className="text-xs text-vscode-text-muted">
              {gatewayConnected === null
                ? 'unknown'
                : gatewayConnected
                ? `connected · ${gatewayStatus?.host}`
                : `offline · ${gatewayStatus?.reason ?? 'not reachable'}`}
            </span>
          </div>
        </div>
        <p className="text-xs text-vscode-text-muted mb-4 leading-relaxed">
          Use your own phone's SIM to send SMS — no fees, no third-party account.{' '}
          <a
            href="https://sms-gate.app"
            target="_blank"
            rel="noreferrer"
            className="text-vscode-accent hover:underline"
          >
            Install SMS Gateway for Android
          </a>
          , enable <strong>Local Server</strong>, then fill in the credentials shown in the app.
        </p>

        <div className="bg-vscode-panel border border-vscode-border rounded p-4 mb-3">
          <FieldRow label="Phone IP / host" value={smsgateHost} sensitive={false} onChange={setSmsgateHost} placeholder="100.102.35.25" />
          <FieldRow label="Port" value={smsgatePort} sensitive={false} onChange={setSmsgatePort} placeholder="8080" type="number" />
          <FieldRow label="Username" value={smsgateLogin} sensitive={false} onChange={setSmsgateLogin} placeholder="from the app" />
          <FieldRow
            label="Password"
            value={smsgatePassword}
            sensitive={true}
            isSet={settings?.SMSGATE_PASSWORD?.set}
            onChange={setSmsgatePassword}
            placeholder="from the app"
          />
          <FieldRow label="From number" value={smsgateFrom} sensitive={false} onChange={setSmsgateFrom} placeholder="+61412345678" />
        </div>

        <div className="flex gap-2 flex-wrap">
          <button
            onClick={handlePing}
            disabled={pinging || !smsgateHost}
            className="px-3 py-1.5 text-xs border border-vscode-border rounded text-vscode-text-muted hover:text-vscode-text hover:border-vscode-accent disabled:opacity-40 transition-colors"
          >
            {pinging ? 'Checking...' : 'Test Connection'}
          </button>
          <button
            onClick={handleShowQr}
            disabled={qrLoading || !smsgateHost || !smsgateLogin}
            className="px-3 py-1.5 text-xs border border-vscode-border rounded text-vscode-text-muted hover:text-vscode-text hover:border-vscode-accent disabled:opacity-40 transition-colors"
          >
            {qrLoading ? 'Generating...' : 'Show QR Code'}
          </button>
        </div>

        {/* QR Code display */}
        {qrDataUri && (
          <div className="mt-4 flex flex-col items-center gap-2">
            <p className="text-xs text-vscode-text-muted text-center">
              Scan this QR with the SMS Gateway app's "Scan QR" option to auto-configure.
            </p>
            <div className="bg-white p-3 rounded-lg inline-block">
              <img src={qrDataUri} alt="SMS Gateway QR Code" className="w-48 h-48" />
            </div>
            <button
              onClick={() => setQrDataUri(null)}
              className="text-xs text-vscode-text-muted hover:text-vscode-text"
            >
              Dismiss
            </button>
          </div>
        )}
        {qrError && (
          <p className="mt-2 text-xs text-red-400">{qrError}</p>
        )}
      </section>

      {/* ── Provider Selection ─────────────────────────────────────────── */}
      <section className="mb-8">
        <h2 className="text-xs font-bold uppercase tracking-widest text-vscode-accent mb-3">
          Provider Selection
        </h2>
        <div className="bg-vscode-panel border border-vscode-border rounded p-4">
          <div className="flex items-center gap-3 py-2">
            <span className="text-xs text-vscode-text-muted w-40 shrink-0">SMS provider</span>
            <select
              className="flex-1 bg-vscode-bg border border-vscode-border rounded px-2 py-1 text-xs text-vscode-text focus:outline-none focus:border-vscode-accent"
              value={smsProvider}
              onChange={(e) => setSmsProvider(e.target.value)}
            >
              <option value="smsgate">SMS Gateway for Android (own phone)</option>
              <option value="twilio">Twilio</option>
              <option value="dry-run">Dry run (no actual sends)</option>
            </select>
          </div>
          <div className="flex items-center gap-3 py-2">
            <span className="text-xs text-vscode-text-muted w-40 shrink-0">Email provider</span>
            <select
              className="flex-1 bg-vscode-bg border border-vscode-border rounded px-2 py-1 text-xs text-vscode-text focus:outline-none focus:border-vscode-accent"
              value={emailProvider}
              onChange={(e) => setEmailProvider(e.target.value)}
            >
              <option value="resend">Resend</option>
              <option value="dry-run">Dry run (no actual sends)</option>
            </select>
          </div>
        </div>
      </section>

      {/* ── Twilio (only when selected) ─────────────────────────────────── */}
      {smsProvider === 'twilio' && (
        <section className="mb-8">
          <h2 className="text-xs font-bold uppercase tracking-widest text-vscode-accent mb-3">
            SMS · Twilio
          </h2>
          <div className="bg-vscode-panel border border-vscode-border rounded p-4">
            <FieldRow
              label="Account SID"
              value={twilioAccountSid}
              sensitive={true}
              isSet={twilioAccountSidSet}
              onChange={setTwilioAccountSid}
              placeholder={twilioAccountSidSet ? '✓ set — enter new SID to replace' : 'ACxxxxxxxxxxxxxxxxxxxxxx'}
              type="password"
            />
            <FieldRow
              label="Auth Token"
              value={twilioAuthToken}
              sensitive={true}
              isSet={twilioAuthTokenSet}
              onChange={setTwilioAuthToken}
              placeholder={twilioAuthTokenSet ? '✓ set — enter new token to replace' : '32-char auth token'}
              type="password"
            />
            <FieldRow
              label="From number"
              value={twilioFromNumber}
              sensitive={false}
              onChange={setTwilioFromNumber}
              placeholder="+61400000000"
            />
          </div>
        </section>
      )}

      {/* ── Email Settings ─────────────────────────────────────────────── */}
      <section className="mb-8">
        <h2 className="text-xs font-bold uppercase tracking-widest text-vscode-accent mb-3">
          Email · Resend
        </h2>
        <div className="bg-vscode-panel border border-vscode-border rounded p-4">
          <FieldRow
            label="API key"
            value={resendApiKey}
            sensitive={true}
            isSet={resendApiKeySet}
            onChange={setResendApiKey}
            placeholder={resendApiKeySet ? '✓ set — enter new key to replace' : 're_xxxxxxxxxxxxxxxx'}
            type="password"
          />
          <FieldRow label="From address" value={resendFromEmail} sensitive={false} onChange={setResendFromEmail} placeholder="sandhi@yourdomain.com" />
          <FieldRow label="Display name" value={resendFromName} sensitive={false} onChange={setResendFromName} placeholder="Sandhi Astrology" />
        </div>
        <p className="text-xs text-vscode-text-muted mt-2">
          The from address must use a domain verified at{' '}
          <a href="https://resend.com/domains" target="_blank" rel="noreferrer" className="text-vscode-accent hover:underline">
            resend.com/domains
          </a>
          . Current verified domain: <code className="font-mono">aurava.art</code>.
        </p>
      </section>

      {/* ── Save ──────────────────────────────────────────────────────── */}
      {error && (
        <p className="text-xs text-red-400 mb-3">{error}</p>
      )}
      <div className="flex items-center gap-3">
        <button
          onClick={handleSave}
          disabled={saving}
          className="px-4 py-2 text-xs font-bold uppercase tracking-widest bg-vscode-accent text-white rounded hover:opacity-90 disabled:opacity-50 transition-opacity"
        >
          {saving ? 'Saving...' : 'Save Settings'}
        </button>
        {saved && (
          <span className="text-xs text-green-400">Saved — restart backend to apply.</span>
        )}
      </div>

      <p className="text-xs text-vscode-text-muted mt-6 opacity-50">
        Settings are persisted to the <code className="font-mono">.env</code> file and applied immediately to the running process.
        Changes to SMS_PROVIDER or EMAIL_PROVIDER take effect on the next request.
      </p>
    </div>
  );
}
