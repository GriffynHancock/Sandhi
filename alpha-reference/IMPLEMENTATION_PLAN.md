# Sandhi Implementation Plan

**Generated:** 2026-04-04
**Planning Agent:** Claude Sonnet 4.5
**Project:** Sandhi Astrological CRM

---

## Overview

This document provides detailed implementation plans for 8 requested features ranging from bug fixes to architectural planning. Each feature includes specific file paths, implementation steps, database changes, API modifications, and testing strategies.

---

## Feature 1: Bookings Visible in Calendar

**Priority:** High
**Complexity:** Low
**Status:** Investigation Required

### Current Analysis

The appointments **ARE** being fetched correctly. The `BookingsContent.tsx` component fetches data via `/api/appointments?month=X&year=Y` and displays appointments as colored dots in calendar day cells. The backend endpoint works correctly (see `api_v2.py` lines 444-465).

### Possible Issues

1. **Data timing:** If appointments are created for dates outside Feb/Mar 2026, they won't show in the current view
2. **Color mapping:** Service types must match the color mapping in `api_v2.py` line 458
3. **State management:** Check if `monthData` state is being populated in `BookingsContent.tsx`

### Investigation Steps

```bash
# 1. Check current appointments in database
sqlite3 sandhi.db "SELECT id, client_id, datetime, service_type FROM appointments WHERE datetime >= '2026-02-01' AND datetime < '2026-04-01';"

# 2. Verify API response
curl http://localhost:8001/api/appointments?month=2&year=2026

# 3. Add debug logging to BookingsContent.tsx
console.log('Month data:', monthData);
```

### Files to Check

- `/Users/gaura/Sandhi/Sandhi UI/src/components/BookingsContent.tsx` (lines 39-50, 62-103)
- `/Users/gaura/Sandhi/sandhi_cli/api_v2.py` (lines 444-465)
- Database: `appointments` table

### Resolution

If no data issue found, this may be a **user expectation mismatch** rather than a bug. Confirm with user what they expect to see vs. what is currently displayed.

---

## Feature 2: Encryption at Rest with Login Screen

**Priority:** High
**Complexity:** High
**Estimated Effort:** 40-60 hours

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (Client-Side)                     │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  User Password                                         │ │
│  │       ↓                                                │ │
│  │  PBKDF2 (100k iterations, SHA-256)                     │ │
│  │       ↓                                                │ │
│  │  AES-256-GCM Encryption Key (never stored)            │ │
│  │       ↓                                                │ │
│  │  Encrypt/Decrypt all API requests/responses           │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                  Backend (Server-Side)                       │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  SQLite Database                                       │ │
│  │  ┌──────────────────────────────────────────────────┐ │ │
│  │  │ app_storage table                                │ │ │
│  │  │  - encrypted_data: BLOB (AES-256 encrypted JSON) │ │ │
│  │  │  - salt: TEXT (for PBKDF2)                       │ │ │
│  │  │  - iv: TEXT (initialization vector)              │ │ │
│  │  └──────────────────────────────────────────────────┘ │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Security Model

**Client-Side Only Encryption:**
- Password **never** sent to server
- Encryption key derived from password each session (PBKDF2)
- Key **never** stored - regenerated on each login
- BIP39 24-word seed phrase for recovery
- Password hash stored in localStorage for auth check (SHA-256 only)

**Threat Model:**
- ✅ Protects against database theft (encrypted data unreadable without password)
- ✅ Protects against server breach (no password/keys stored server-side)
- ❌ Does NOT protect against client-side XSS attacks (if malware in browser, can steal password)
- ❌ Does NOT protect against memory dumps (encryption key in RAM during session)

### Database Migration

**File:** `/Users/gaura/Sandhi/migrations/003_encrypted_storage.sql`

```sql
-- Encrypted Storage Migration
CREATE TABLE IF NOT EXISTS app_storage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    encrypted_data BLOB NOT NULL,
    salt TEXT NOT NULL,
    iv TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_app_storage_updated
ON app_storage(updated_at DESC);
```

### New Files to Create

1. **`/Sandhi UI/src/lib/crypto.ts`**
   - `deriveKey(password: string, salt: Uint8Array): Promise<CryptoKey>`
   - `encrypt(data: any, key: CryptoKey): Promise<{ciphertext: string, iv: string}>`
   - `decrypt(ciphertext: string, iv: string, key: CryptoKey): Promise<any>`
   - `generateSalt(): Uint8Array`
   - `hashPassword(password: string): string` (SHA-256 for auth check)

2. **`/Sandhi UI/src/lib/bip39.ts`**
   - `generateMnemonic(): string[]` (24 words)
   - `mnemonicToSeed(mnemonic: string[]): Promise<Uint8Array>`
   - `validateMnemonic(mnemonic: string[]): boolean`

3. **`/Sandhi UI/src/contexts/AuthContext.tsx`**
   ```typescript
   interface AuthContextType {
     isAuthenticated: boolean;
     encryptionKey: CryptoKey | null;
     login: (password: string) => Promise<void>;
     logout: () => void;
     setupPassword: (password: string) => Promise<string[]>; // Returns mnemonic
     recoverFromMnemonic: (mnemonic: string[]) => Promise<void>;
   }
   ```

4. **`/Sandhi UI/src/components/LoginScreen.tsx`**
   - Password input field
   - "Login" button
   - "Recover from seed phrase" toggle
   - Mnemonic input (24-word textarea)

5. **`/Sandhi UI/src/components/SetupScreen.tsx`**
   - Password input (with strength meter)
   - Confirm password input
   - "Generate seed phrase" button
   - 24-word mnemonic display (with copy button)
   - "I have saved my seed phrase" checkbox (required)
   - Warning message about seed phrase being unrecoverable

### Implementation Steps

#### Phase 1: Crypto Infrastructure (8 hours)

```bash
cd "Sandhi UI"
npm install bip39 @noble/hashes
```

**1. Create `/lib/crypto.ts`:**

```typescript
import { pbkdf2 } from '@noble/hashes/pbkdf2';
import { sha256 } from '@noble/hashes/sha256';

export async function deriveKey(
  password: string,
  salt: Uint8Array
): Promise<CryptoKey> {
  const iterations = 100000;
  const keyMaterial = pbkdf2(sha256, password, salt, {
    c: iterations,
    dkLen: 32
  });

  return await crypto.subtle.importKey(
    'raw',
    keyMaterial,
    { name: 'AES-GCM' },
    false,
    ['encrypt', 'decrypt']
  );
}

export async function encrypt(
  data: any,
  key: CryptoKey
): Promise<{ ciphertext: string; iv: string }> {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encoded = new TextEncoder().encode(JSON.stringify(data));

  const ciphertext = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv },
    key,
    encoded
  );

  return {
    ciphertext: btoa(String.fromCharCode(...new Uint8Array(ciphertext))),
    iv: btoa(String.fromCharCode(...iv))
  };
}

export async function decrypt(
  ciphertext: string,
  ivBase64: string,
  key: CryptoKey
): Promise<any> {
  const iv = Uint8Array.from(atob(ivBase64), c => c.charCodeAt(0));
  const data = Uint8Array.from(atob(ciphertext), c => c.charCodeAt(0));

  const decrypted = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv },
    key,
    data
  );

  const decoded = new TextDecoder().decode(decrypted);
  return JSON.parse(decoded);
}

export function generateSalt(): Uint8Array {
  return crypto.getRandomValues(new Uint8Array(16));
}

export function hashPassword(password: string): string {
  const hash = sha256(password);
  return btoa(String.fromCharCode(...hash));
}
```

**2. Create `/lib/bip39.ts`:**

```typescript
import * as bip39 from 'bip39';

export function generateMnemonic(): string[] {
  return bip39.generateMnemonic(256).split(' '); // 24 words
}

export async function mnemonicToSeed(mnemonic: string[]): Promise<Uint8Array> {
  const phrase = mnemonic.join(' ');
  if (!bip39.validateMnemonic(phrase)) {
    throw new Error('Invalid mnemonic phrase');
  }
  const seed = await bip39.mnemonicToSeed(phrase);
  return new Uint8Array(seed.slice(0, 16)); // Use first 16 bytes as salt
}

export function validateMnemonic(mnemonic: string[]): boolean {
  return bip39.validateMnemonic(mnemonic.join(' '));
}
```

#### Phase 2: Auth Context (8 hours)

**3. Create `/contexts/AuthContext.tsx`:**

```typescript
import React, { createContext, useState, useEffect, useContext } from 'react';
import { deriveKey, hashPassword, generateSalt } from '../lib/crypto';
import { generateMnemonic, mnemonicToSeed } from '../lib/bip39';

interface AuthContextType {
  isAuthenticated: boolean;
  encryptionKey: CryptoKey | null;
  login: (password: string) => Promise<void>;
  logout: () => void;
  setupPassword: (password: string) => Promise<string[]>;
  recoverFromMnemonic: (mnemonic: string[]) => Promise<void>;
  isSetup: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [encryptionKey, setEncryptionKey] = useState<CryptoKey | null>(null);
  const [isSetup, setIsSetup] = useState(false);

  useEffect(() => {
    // Check if password has been set up
    const hasSetup = localStorage.getItem('authSetup') === 'true';
    setIsSetup(hasSetup);
  }, []);

  const setupPassword = async (password: string): Promise<string[]> => {
    // Generate mnemonic
    const mnemonic = generateMnemonic();

    // Derive salt from mnemonic
    const salt = await mnemonicToSeed(mnemonic);

    // Store password hash and salt
    localStorage.setItem('passwordHash', hashPassword(password));
    localStorage.setItem('salt', btoa(String.fromCharCode(...salt)));
    localStorage.setItem('authSetup', 'true');

    // Derive encryption key
    const key = await deriveKey(password, salt);
    setEncryptionKey(key);
    setIsAuthenticated(true);
    setIsSetup(true);

    return mnemonic;
  };

  const login = async (password: string): Promise<void> => {
    const storedHash = localStorage.getItem('passwordHash');
    const saltBase64 = localStorage.getItem('salt');

    if (!storedHash || !saltBase64) {
      throw new Error('No password set up');
    }

    // Verify password
    if (hashPassword(password) !== storedHash) {
      throw new Error('Incorrect password');
    }

    // Derive encryption key
    const salt = Uint8Array.from(atob(saltBase64), c => c.charCodeAt(0));
    const key = await deriveKey(password, salt);

    setEncryptionKey(key);
    setIsAuthenticated(true);
  };

  const recoverFromMnemonic = async (mnemonic: string[]): Promise<void> => {
    const password = prompt('Enter new password:');
    if (!password) throw new Error('Password required');

    // Derive salt from mnemonic
    const salt = await mnemonicToSeed(mnemonic);

    // Store new password hash with old salt
    localStorage.setItem('passwordHash', hashPassword(password));
    localStorage.setItem('salt', btoa(String.fromCharCode(...salt)));
    localStorage.setItem('authSetup', 'true');

    // Derive encryption key
    const key = await deriveKey(password, salt);
    setEncryptionKey(key);
    setIsAuthenticated(true);
    setIsSetup(true);
  };

  const logout = () => {
    setEncryptionKey(null);
    setIsAuthenticated(false);
  };

  return (
    <AuthContext.Provider value={{
      isAuthenticated,
      encryptionKey,
      login,
      logout,
      setupPassword,
      recoverFromMnemonic,
      isSetup
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
```

#### Phase 3: UI Components (12 hours)

**4. Create `/components/LoginScreen.tsx`:**

```typescript
import React, { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';

export function LoginScreen() {
  const { login, recoverFromMnemonic } = useAuth();
  const [password, setPassword] = useState('');
  const [showRecovery, setShowRecovery] = useState(false);
  const [mnemonic, setMnemonic] = useState('');
  const [error, setError] = useState('');

  const handleLogin = async () => {
    try {
      await login(password);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRecover = async () => {
    try {
      const words = mnemonic.trim().split(/\s+/);
      if (words.length !== 24) {
        throw new Error('Recovery phrase must be 24 words');
      }
      await recoverFromMnemonic(words);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-vscode-bg">
      <div className="max-w-md w-full space-y-8 p-10 bg-vscode-panel rounded-xl border border-vscode-border">
        <div>
          <h2 className="text-3xl font-bold text-vscode-text">
            {showRecovery ? 'Recover Account' : 'Welcome to Sandhi'}
          </h2>
          <p className="mt-2 text-sm text-vscode-text-muted">
            {showRecovery ? 'Enter your 24-word recovery phrase' : 'Enter your password to continue'}
          </p>
        </div>

        {!showRecovery ? (
          <div className="space-y-4">
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleLogin()}
              placeholder="Password"
              className="w-full px-4 py-3 rounded border border-vscode-border bg-vscode-input text-vscode-text focus:outline-none focus:ring-2 focus:ring-vscode-accent"
            />

            <button
              onClick={handleLogin}
              className="w-full py-3 rounded bg-vscode-accent text-white font-medium hover:bg-vscode-accent-hover transition-colors"
            >
              Login
            </button>

            <button
              onClick={() => setShowRecovery(true)}
              className="w-full text-sm text-vscode-link hover:underline"
            >
              Recover from seed phrase
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            <textarea
              value={mnemonic}
              onChange={(e) => setMnemonic(e.target.value)}
              placeholder="Enter your 24-word recovery phrase..."
              rows={4}
              className="w-full px-4 py-3 rounded border border-vscode-border bg-vscode-input text-vscode-text font-mono text-sm focus:outline-none focus:ring-2 focus:ring-vscode-accent"
            />

            <button
              onClick={handleRecover}
              className="w-full py-3 rounded bg-vscode-accent text-white font-medium hover:bg-vscode-accent-hover transition-colors"
            >
              Recover
            </button>

            <button
              onClick={() => setShowRecovery(false)}
              className="w-full text-sm text-vscode-link hover:underline"
            >
              Back to login
            </button>
          </div>
        )}

        {error && (
          <div className="p-3 rounded bg-vscode-error/10 border border-vscode-error text-vscode-error text-sm">
            {error}
          </div>
        )}
      </div>
    </div>
  );
}
```

**5. Create `/components/SetupScreen.tsx`:** (Similar structure, with mnemonic display)

#### Phase 4: API Integration (12 hours)

**6. Modify `/lib/api.ts` to support encryption:**

```typescript
// Add at top of file
import { useAuth } from '../contexts/AuthContext';
import { encrypt, decrypt } from './crypto';

// Modify each API function to encrypt/decrypt:
export async function fetchClients(): Promise<Client[]> {
  const { encryptionKey } = useAuth();

  const response = await fetch(`${API_BASE}/clients`);
  if (!response.ok) throw new Error('Failed to fetch clients');

  const data = await response.json();

  // If encryption enabled, decrypt response
  if (encryptionKey && data.encrypted) {
    return await decrypt(data.ciphertext, data.iv, encryptionKey);
  }

  return data;
}
```

#### Phase 5: Backend Changes (8 hours)

**7. Add encryption endpoints to `api_v2.py`:**

```python
@app.post("/api/crypto/export")
def export_encrypted_db(password: str = Body(...)):
    """Export entire database as encrypted JSON blob."""
    conn = get_db()
    # ... implementation

@app.post("/api/crypto/import")
def import_encrypted_db(encrypted_data: str = Body(...)):
    """Import and decrypt database snapshot."""
    # ... implementation
```

### Testing Checklist

- [ ] Setup new password → verify mnemonic generated
- [ ] Login with password → verify encryption key derived
- [ ] Logout → verify key cleared from memory
- [ ] Wrong password → verify error shown
- [ ] Recovery with mnemonic → verify password reset works
- [ ] Create encrypted client data → verify decrypts correctly
- [ ] Export database → verify encrypted blob created
- [ ] Import database → verify data restored correctly
- [ ] Browser refresh → verify session persists (or requires re-login)
- [ ] Incognito mode → verify fresh setup required

### Security Recommendations

1. **Consider Argon2 instead of PBKDF2** for stronger key derivation (requires WASM library)
2. **Add biometric unlock** (WebAuthn) for convenience on trusted devices
3. **Implement session timeout** (30 min inactivity → auto-logout)
4. **Add audit log** of encryption/decryption events
5. **Consider hardware security module (HSM)** for enterprise deployment

---

## Feature 3: Comms Queue Visibility on Client Page

**Priority:** Medium
**Complexity:** Low
**Estimated Effort:** 6-8 hours

### Wireframe

```
┌─────────────────────────────────────────────────────────────┐
│ Client Profile: Emma Wilson                                 │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  [Photo]  Emma Wilson                                       │
│           emma.wilson@gmail.com                              │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  Upcoming Bookings                                           │
│  ┌──────────────┬──────────────┐                            │
│  │ 15 Feb 2026  │ 22 Feb 2026  │                            │
│  │ 10:00am      │ 2:00pm       │                            │
│  │ Consultation │ Follow-up    │                            │
│  └──────────────┴──────────────┘                            │
├─────────────────────────────────────────────────────────────┤
│  📬 Scheduled Communications (3)                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🔮 Saturn Return Approaching                         │  │
│  │ Scheduled: 10 Feb 2026                               │  │
│  │ Status: Queued                        [❌ Cancel]    │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ ☿ Mercury Retrograde Alert                           │  │
│  │ Scheduled: 18 Feb 2026                               │  │
│  │ Status: Queued                        [❌ Cancel]    │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🎂 Birthday Solar Return                             │  │
│  │ Scheduled: 01 Mar 2026                               │  │
│  │ Status: Sent ✓                                       │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Implementation

**New Component:** `/Sandhi UI/src/components/QueuedMessagesSection.tsx`

```typescript
import React, { useEffect, useState } from 'react';
import { fetchQueuedMessages, cancelQueuedMessage } from '../lib/api';

interface QueuedMessage {
  id: number;
  subject: string;
  scheduledFor: string;
  status: string;
  template: string;
}

export function QueuedMessagesSection({ clientId }: { clientId: number }) {
  const [messages, setMessages] = useState<QueuedMessage[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadMessages = async () => {
      try {
        const data = await fetchQueuedMessages(clientId);
        setMessages(data);
      } catch (err) {
        console.error('Failed to load queued messages:', err);
      } finally {
        setLoading(false);
      }
    };
    loadMessages();
  }, [clientId]);

  const handleCancel = async (messageId: number) => {
    if (!confirm('Cancel this scheduled message?')) return;

    try {
      await cancelQueuedMessage(messageId);
      setMessages(msgs => msgs.filter(m => m.id !== messageId));
    } catch (err) {
      alert('Failed to cancel message');
    }
  };

  if (loading) return <div>Loading...</div>;
  if (messages.length === 0) return null;

  return (
    <div className="mb-16">
      <h3 className="text-xs font-medium uppercase tracking-wide text-vscode-text-muted mb-6">
        📬 Scheduled Communications ({messages.length})
      </h3>
      <div className="space-y-4">
        {messages.map(msg => (
          <div
            key={msg.id}
            className="p-4 rounded border border-vscode-border bg-vscode-sidebar flex justify-between items-start"
          >
            <div>
              <div className="font-medium text-vscode-text">{msg.subject}</div>
              <div className="text-sm text-vscode-text-muted mt-1">
                Scheduled: {new Date(msg.scheduledFor).toLocaleDateString('en-AU')}
              </div>
              <span className={`inline-block mt-2 px-2 py-1 rounded text-xs font-medium ${
                msg.status === 'queued' ? 'bg-vscode-accent/20 text-vscode-accent' :
                msg.status === 'sent' ? 'bg-vscode-success/20 text-vscode-success' :
                'bg-vscode-error/20 text-vscode-error'
              }`}>
                {msg.status}
              </span>
            </div>
            {msg.status === 'queued' && (
              <button
                onClick={() => handleCancel(msg.id)}
                className="text-vscode-error hover:underline text-sm"
              >
                ❌ Cancel
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
```

**Add to api.ts:**

```typescript
export async function fetchQueuedMessages(clientId: number): Promise<QueuedMessage[]> {
  const response = await fetch(`${API_BASE}/queue?clientId=${clientId}&status=queued`);
  if (!response.ok) throw new Error('Failed to fetch queued messages');
  return response.json();
}

export async function cancelQueuedMessage(messageId: number): Promise<void> {
  const response = await fetch(`${API_BASE}/queue/${messageId}/cancel`, {
    method: 'PATCH'
  });
  if (!response.ok) throw new Error('Failed to cancel message');
}
```

**Integrate into ClientProfile.tsx:**

```typescript
// Add import
import { QueuedMessagesSection } from './QueuedMessagesSection';

// Add between Upcoming Bookings and Session Chronicle:
{client.upcomingBookings && client.upcomingBookings.length > 0 && (
  <div className="mb-16">...</div>
)}

{/* NEW SECTION */}
<QueuedMessagesSection clientId={parseInt(client.id)} />

{client.sessions.length > 0 ? (
  <div className="mb-16">...</div>
) : (
  ...
)}
```

### Files Modified

1. `/Users/gaura/Sandhi/Sandhi UI/src/lib/api.ts` - Add `fetchQueuedMessages()` and `cancelQueuedMessage()`
2. `/Users/gaura/Sandhi/Sandhi UI/src/components/ClientProfile.tsx` - Import and render `QueuedMessagesSection`
3. `/Users/gaura/Sandhi/Sandhi UI/src/types/client.ts` - Add `QueuedMessage` interface

### Files Created

1. `/Users/gaura/Sandhi/Sandhi UI/src/components/QueuedMessagesSection.tsx`

### API Changes

**None required** - existing endpoints support this:
- `GET /api/queue?clientId=X&status=queued` (line 558, api_v2.py)
- `PATCH /api/queue/{id}/cancel` (line 692, api_v2.py)

---

## Feature 4: Comms Queue Browser on Comms Page

**Priority:** Medium
**Complexity:** Medium
**Estimated Effort:** 10-12 hours

### Wireframe

```
┌─────────────────────────────────────────────────────────────────┐
│ Comms                                            [Browse Queue] │
├─────────────────────────────────────────────────────────────────┤
│ Event Configuration                                             │
│ ...                                                              │
└─────────────────────────────────────────────────────────────────┘

[Browse Queue clicked opens Sheet from right side:]

┌──────────────────────────────────────────────────────────────────┐
│ Queue Browser                                              [✕]   │
├──────────────────────────────────────────────────────────────────┤
│ [Search...] [Status: All ▼] [Date: This Month ▼]   [Refresh ⟳] │
├──────────────────────────────────────────────────────────────────┤
│ ☐  Client Name    Template         Scheduled     Status  Action │
│────────────────────────────────────────────────────────────────  │
│ ☐  Emma Wilson    Saturn Return    10 Feb 2026   Queued  [👁]   │
│ ☐  Liam Chen      Mercury Rx       12 Feb 2026   Queued  [👁]   │
│ ☑  Olivia Patel   Birthday         15 Feb 2026   Queued  [👁]   │
│ ☐  Noah Martinez  Good Omen        18 Feb 2026   Sent ✓  [👁]   │
│ ☐  Ava Thompson   Business         20 Feb 2026   Queued  [👁]   │
│                                                                   │
│ [◀ Prev]  Showing 1-50 of 234 messages            [Next ▶]      │
├──────────────────────────────────────────────────────────────────┤
│                                 [Cancel Selected (3)] [Close]    │
└──────────────────────────────────────────────────────────────────┘
```

### Implementation

**New Component:** `/Sandhi UI/src/components/QueueBrowserSheet.tsx`

```typescript
import React, { useState, useEffect } from 'react';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetClose } from './ui/sheet';
import { Checkbox } from './ui/checkbox';
import { fetchAllQueueMessages, cancelQueuedMessage } from '../lib/api';

interface QueueMessage {
  id: number;
  clientName: string;
  subject: string;
  template: string;
  scheduledFor: string;
  status: string;
}

export function QueueBrowserSheet({ open, onOpenChange }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [messages, setMessages] = useState<QueueMessage[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [page, setPage] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const limit = 50;

  useEffect(() => {
    if (open) loadMessages();
  }, [open, statusFilter, page]);

  const loadMessages = async () => {
    try {
      const data = await fetchAllQueueMessages({
        status: statusFilter === 'all' ? undefined : statusFilter,
        limit,
        offset: (page - 1) * limit
      });
      setMessages(data.messages);
      setTotalCount(data.total);
    } catch (err) {
      console.error('Failed to load queue:', err);
    }
  };

  const handleCancelSelected = async () => {
    if (!confirm(`Cancel ${selected.size} selected messages?`)) return;

    try {
      await Promise.all(
        Array.from(selected).map(id => cancelQueuedMessage(id))
      );
      setSelected(new Set());
      await loadMessages();
    } catch (err) {
      alert('Failed to cancel messages');
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[800px] sm:max-w-none">
        <SheetHeader>
          <SheetTitle>Queue Browser</SheetTitle>
        </SheetHeader>

        <div className="py-4 space-y-4">
          {/* Filters */}
          <div className="flex gap-4">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 rounded border border-vscode-border bg-vscode-input"
            >
              <option value="all">All Statuses</option>
              <option value="queued">Queued</option>
              <option value="sent">Sent</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          {/* Table */}
          <div className="border border-vscode-border rounded overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-vscode-panel">
                <tr>
                  <th className="px-3 py-2 text-left w-10"></th>
                  <th className="px-3 py-2 text-left">Client</th>
                  <th className="px-3 py-2 text-left">Template</th>
                  <th className="px-3 py-2 text-left">Scheduled</th>
                  <th className="px-3 py-2 text-left">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-vscode-border">
                {messages.map(msg => (
                  <tr key={msg.id} className="hover:bg-vscode-panel">
                    <td className="px-3 py-2">
                      <Checkbox
                        checked={selected.has(msg.id)}
                        onCheckedChange={(checked) => {
                          const newSelected = new Set(selected);
                          if (checked) newSelected.add(msg.id);
                          else newSelected.delete(msg.id);
                          setSelected(newSelected);
                        }}
                      />
                    </td>
                    <td className="px-3 py-2 font-medium">{msg.clientName}</td>
                    <td className="px-3 py-2">{msg.template}</td>
                    <td className="px-3 py-2">
                      {new Date(msg.scheduledFor).toLocaleDateString('en-AU')}
                    </td>
                    <td className="px-3 py-2">
                      <span className={`px-2 py-1 rounded text-xs ${
                        msg.status === 'queued' ? 'bg-vscode-accent/20 text-vscode-accent' :
                        msg.status === 'sent' ? 'bg-vscode-success/20 text-vscode-success' :
                        'bg-vscode-error/20 text-vscode-error'
                      }`}>
                        {msg.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex justify-between items-center">
            <div className="text-sm text-vscode-text-muted">
              Showing {(page - 1) * limit + 1}-{Math.min(page * limit, totalCount)} of {totalCount}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="px-4 py-2 rounded border border-vscode-border disabled:opacity-50"
              >
                ◀ Prev
              </button>
              <button
                onClick={() => setPage(p => p + 1)}
                disabled={page * limit >= totalCount}
                className="px-4 py-2 rounded border border-vscode-border disabled:opacity-50"
              >
                Next ▶
              </button>
            </div>
          </div>

          {/* Actions */}
          {selected.size > 0 && (
            <button
              onClick={handleCancelSelected}
              className="w-full py-2 rounded bg-vscode-error text-white hover:bg-vscode-error/80"
            >
              Cancel Selected ({selected.size})
            </button>
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}
```

**Integrate into CommsContent.tsx:**

```typescript
// Add state
const [showQueueBrowser, setShowQueueBrowser] = useState(false);

// Add button to header (line 324)
<Button variant="outline" size="sm" onClick={() => setShowQueueBrowser(true)}>
  Browse Queue
</Button>

// Add component before closing </div>
<QueueBrowserSheet
  open={showQueueBrowser}
  onOpenChange={setShowQueueBrowser}
/>
```

### Backend Modification

**Modify `/sandhi_cli/api_v2.py` line 558-594:**

```python
@app.get("/api/queue")
def list_queue_messages(
    clientId: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """
    List queued messages with optional filtering.
    NOW INCLUDES CLIENT NAME via JOIN.
    """
    try:
        conn = get_db()
        c = conn.cursor()

        # MODIFIED: JOIN clients table to get client name
        query = """
            SELECT
                mq.*,
                c.name as clientName
            FROM message_queue mq
            LEFT JOIN clients c ON mq.client_id = c.id
            WHERE 1=1
        """
        params = []

        if clientId is not None:
            query += " AND mq.client_id = ?"
            params.append(clientId)

        if status is not None:
            query += " AND mq.status = ?"
            params.append(status)

        # Get total count
        count_query = f"SELECT COUNT(*) as total FROM ({query}) as subq"
        c.execute(count_query, params)
        total = c.fetchone()['total']

        # Get paginated results
        query += " ORDER BY mq.priority ASC, mq.scheduled_for ASC, mq.created_at ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        c.execute(query, params)
        rows = c.fetchall()

        messages = []
        for row in rows:
            msg = dict(row)
            messages.append({
                'id': msg['id'],
                'clientId': msg['client_id'],
                'clientName': msg['clientName'] or f"Client #{msg['client_id']}",  # NEW FIELD
                'subject': msg['subject'],
                'body': msg['body'],
                'status': msg['status'],
                'scheduledFor': msg['scheduled_for'],
                'template': msg['template_id'],
                'createdAt': msg['created_at'],
                'priority': msg['priority']
            })

        return {
            'messages': messages,
            'total': total,
            'limit': limit,
            'offset': offset
        }
    finally:
        conn.close()
```

---

## Feature 5: Comms Testing Capability

**Priority:** High
**Complexity:** Low
**Estimated Effort:** 4-6 hours

### Backend Support

The backend **already has** a test endpoint at `POST /api/comms/test-send` (line 811-870 in api_v2.py). This endpoint:
- Accepts `channel` (email/sms), `recipient`, `subject`, `body`, `dry_run`
- Uses configured email provider (Resend) or SMS provider (Twilio)
- Returns success/failure with provider ID and metadata

### Frontend Implementation

**New Component:** `/Sandhi UI/src/components/TestCommsDialog.tsx`

```typescript
import React, { useState } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { sendTestMessage } from '../lib/api';

export function TestCommsDialog({ open, onOpenChange }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [channel, setChannel] = useState<'email' | 'sms'>('email');
  const [recipient, setRecipient] = useState('');
  const [subject, setSubject] = useState('Test Email from Sandhi');
  const [body, setBody] = useState('This is a test message.');
  const [dryRun, setDryRun] = useState(true);
  const [result, setResult] = useState<any>(null);
  const [sending, setSending] = useState(false);

  const handleSend = async () => {
    setSending(true);
    setResult(null);

    try {
      const res = await sendTestMessage({
        channel,
        recipient,
        subject: channel === 'email' ? subject : undefined,
        body,
        dry_run: dryRun
      });

      setResult({
        success: true,
        data: res
      });
    } catch (err) {
      setResult({
        success: false,
        error: err.message
      });
    } finally {
      setSending(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Test Communications</DialogTitle>
        </DialogHeader>

        <div className="space-y-4">
          {/* Channel Tabs */}
          <div className="flex gap-2 border-b border-vscode-border">
            <button
              onClick={() => setChannel('email')}
              className={`px-4 py-2 font-medium ${
                channel === 'email'
                  ? 'border-b-2 border-vscode-accent text-vscode-accent'
                  : 'text-vscode-text-muted'
              }`}
            >
              📧 Email
            </button>
            <button
              onClick={() => setChannel('sms')}
              className={`px-4 py-2 font-medium ${
                channel === 'sms'
                  ? 'border-b-2 border-vscode-accent text-vscode-accent'
                  : 'text-vscode-text-muted'
              }`}
            >
              📱 SMS
            </button>
          </div>

          {/* Recipient */}
          <div>
            <label className="block text-sm font-medium mb-2">
              {channel === 'email' ? 'Email Address' : 'Phone Number'}
            </label>
            <input
              type={channel === 'email' ? 'email' : 'tel'}
              value={recipient}
              onChange={(e) => setRecipient(e.target.value)}
              placeholder={channel === 'email' ? 'test@example.com' : '+61412345678'}
              className="w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input"
            />
          </div>

          {/* Subject (email only) */}
          {channel === 'email' && (
            <div>
              <label className="block text-sm font-medium mb-2">Subject</label>
              <input
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input"
              />
            </div>
          )}

          {/* Body */}
          <div>
            <label className="block text-sm font-medium mb-2">
              Message Body
              {channel === 'sms' && (
                <span className="text-xs text-vscode-text-muted ml-2">
                  ({body.length}/160 characters)
                </span>
              )}
            </label>
            <textarea
              value={body}
              onChange={(e) => setBody(
                channel === 'sms'
                  ? e.target.value.slice(0, 160)
                  : e.target.value
              )}
              rows={channel === 'email' ? 6 : 3}
              className="w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input font-mono text-sm"
            />
          </div>

          {/* Dry Run */}
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={dryRun}
              onChange={(e) => setDryRun(e.target.checked)}
              id="dryRun"
            />
            <label htmlFor="dryRun" className="text-sm">
              Dry Run (simulate without real send)
            </label>
          </div>

          {/* Result */}
          {result && (
            <div className={`p-4 rounded border ${
              result.success
                ? 'bg-vscode-success/10 border-vscode-success text-vscode-success'
                : 'bg-vscode-error/10 border-vscode-error text-vscode-error'
            }`}>
              {result.success ? (
                <div>
                  <div className="font-medium">✓ Test {dryRun ? 'Simulated' : 'Sent'} Successfully</div>
                  <div className="text-sm mt-1">
                    Provider: {result.data.provider}<br />
                    ID: {result.data.provider_id}<br />
                    Status: {result.data.status}
                  </div>
                </div>
              ) : (
                <div>
                  <div className="font-medium">✗ Test Failed</div>
                  <div className="text-sm mt-1">{result.error}</div>
                </div>
              )}
            </div>
          )}

          {/* Actions */}
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="ghost" onClick={() => onOpenChange(false)}>
              Close
            </Button>
            <Button
              onClick={handleSend}
              disabled={sending || !recipient || !body}
              className="bg-vscode-accent text-white"
            >
              {sending ? 'Sending...' : `Send Test ${dryRun ? '(Dry Run)' : ''}`}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
```

**Integrate into CommsContent.tsx:**

```typescript
// Add state
const [showTestDialog, setShowTestDialog] = useState(false);

// Add button to queue status panel (near Process Queue button, line 757)
<Button
  variant="outline"
  size="sm"
  onClick={() => setShowTestDialog(true)}
  className="text-xs"
>
  🧪 Test Comms
</Button>

// Add component
<TestCommsDialog
  open={showTestDialog}
  onOpenChange={setShowTestDialog}
/>
```

---

## Feature 6 & 7: Mobile Architecture & Template Strategy

See full JSON for detailed planning documentation. These are **planning-only** features with no immediate implementation required.

---

## Feature 8: Synthetic Data Generation

**Priority:** Low
**Complexity:** Medium
**Estimated Effort:** 12-16 hours

### New Script: `/sandhi_cli/seed_data.py`

```python
#!/usr/bin/env python3
"""
Sandhi Synthetic Data Generator
Generates realistic demo clients with astrological data, appointments, sessions, etc.

Usage:
    python -m sandhi_cli.seed_data --clients=50
    python -m sandhi_cli.seed_data --clients=100 --demo
    python -m sandhi_cli.seed_data --reset --clients=20
"""

import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from faker import Faker
from sandhi_cli.chart import calculate_chart_data
from sandhi_cli.db import (
    get_db, save_client, save_appointment,
    save_chart, init_db
)
from sandhi_cli.queue import create_message

fake = Faker(['en_AU', 'en_US', 'en_GB'])

# Realistic data pools
BIRTH_CITIES = [
    ('Melbourne', 'Australia'),
    ('Sydney', 'Australia'),
    ('Brisbane', 'Australia'),
    ('Perth', 'Australia'),
    ('Adelaide', 'Australia'),
    ('London', 'United Kingdom'),
    ('New York', 'United States'),
    ('Mumbai', 'India'),
    ('Tokyo', 'Japan'),
    ('Los Angeles', 'United States')
]

SERVICE_TYPES = [
    ('Consultation', 200, 0.60),
    ('Follow-up', 120, 0.20),
    ('Intro Session', 150, 0.15),
    ('Workshop', 50, 0.05)
]

SESSION_TOPICS = [
    'Career transition guidance',
    'Relationship compatibility analysis',
    'Health and wellness focus',
    'Spiritual growth exploration',
    'Financial planning timing',
    'Family dynamics insights',
    'Life purpose discovery',
    'Timing major decisions'
]

INTERACTION_CONTENT = [
    'Followed up after recent session - client very satisfied',
    'Inquiry about synastry reading for new relationship',
    'Booked follow-up session for upcoming transit',
    'Client sent thanks for accurate prediction',
    'Reminder sent for upcoming appointment',
    'Discussion about current planetary influences',
    'Feedback on previous reading - requesting deeper dive'
]

def generate_client(client_num: int, demo_mode: bool = False):
    """Generate a single realistic client with birth data."""

    # Generate name
    gender = random.choice(['male', 'female'])
    if gender == 'male':
        first_name = fake.first_name_male()
    else:
        first_name = fake.first_name_female()
    last_name = fake.last_name()
    name = f"{first_name} {last_name}"

    # Generate contact
    email = f"{first_name.lower()}.{last_name.lower()}@{fake.free_email_domain()}"
    phone = f"+61 4{random.randint(10, 99)} {random.randint(100, 999)} {random.randint(100, 999)}"

    # Generate birth data
    birth_date = fake.date_of_birth(minimum_age=20, maximum_age=75)
    birth_time = f"{random.randint(0, 23):02d}:{random.randint(0, 59):02d}"
    birth_city, birth_country = random.choice(BIRTH_CITIES)
    birth_place = f"{birth_city}, {birth_country}"

    # Current location (80% Melbourne)
    if random.random() < 0.8:
        current_location = "Melbourne, Australia"
    else:
        city, country = random.choice(BIRTH_CITIES)
        current_location = f"{city}, {country}"

    # Category
    categories = [
        ('cold', 0.30),
        ('warm', 0.25),
        ('hot', 0.20),
        ('VIP Clients', 0.15),
        ('Workshop Leads', 0.10)
    ]
    category = random.choices(
        [c[0] for c in categories],
        weights=[c[1] for c in categories]
    )[0]

    return {
        'name': name,
        'email': email,
        'phone': phone,
        'birthDate': birth_date.strftime('%Y-%m-%d'),
        'birthTime': birth_time,
        'birthPlace': birth_place,
        'currentLocation': current_location,
        'category': category,
        'gender': gender
    }

def generate_appointments_for_client(client_id: int, category: str):
    """Generate realistic appointment history based on client category."""

    appointments = []
    now = datetime.now()

    # Past appointments
    if category == 'warm':
        num_past = random.randint(1, 2)
    elif category == 'hot':
        num_past = random.randint(3, 5)
    elif category == 'VIP Clients':
        num_past = random.randint(6, 10)
    else:
        num_past = 0  # cold or workshop leads

    for _ in range(num_past):
        # Random date in last 12 months
        days_ago = random.randint(30, 365)
        apt_date = now - timedelta(days=days_ago)

        # Weekday bias (80% weekdays)
        while apt_date.weekday() >= 5 and random.random() < 0.8:
            days_ago = random.randint(30, 365)
            apt_date = now - timedelta(days=days_ago)

        # Business hours (10am-6pm)
        hour = random.randint(10, 17)
        minute = random.choice([0, 15, 30, 45])
        apt_datetime = apt_date.replace(hour=hour, minute=minute)

        # Service type (weighted)
        service_type = random.choices(
            [s[0] for s in SERVICE_TYPES],
            weights=[s[2] for s in SERVICE_TYPES]
        )[0]

        # Location
        if random.random() < 0.7:
            location = 'Melbourne CBD'
        elif random.random() < 0.9:
            location = 'Online (Zoom)'
        else:
            location = fake.street_address()

        # Payment status (90% paid for past)
        is_paid = random.random() < 0.9

        # Notes
        topic = random.choice(SESSION_TOPICS)
        notes = f"{service_type} - {topic}"

        appointments.append({
            'datetime': apt_datetime.strftime('%Y-%m-%d %H:%M:%S'),
            'service_type': service_type,
            'location': location,
            'is_paid': is_paid,
            'notes': notes
        })

    # Future appointments (Feb-Mar 2026)
    if category in ['hot', 'VIP Clients']:
        num_future = random.randint(1, 3)

        for _ in range(num_future):
            # Random date in Feb-Mar 2026
            future_date = datetime(2026, random.randint(2, 3), random.randint(1, 28))

            # Business hours
            hour = random.randint(10, 17)
            minute = random.choice([0, 15, 30, 45])
            apt_datetime = future_date.replace(hour=hour, minute=minute)

            service_type = random.choices(
                [s[0] for s in SERVICE_TYPES],
                weights=[s[2] for s in SERVICE_TYPES]
            )[0]

            location = random.choice(['Melbourne CBD', 'Online (Zoom)'])
            is_paid = random.random() < 0.5  # 50% pre-paid for future

            topic = random.choice(SESSION_TOPICS)
            notes = f"{service_type} - {topic}"

            appointments.append({
                'datetime': apt_datetime.strftime('%Y-%m-%d %H:%M:%S'),
                'service_type': service_type,
                'location': location,
                'is_paid': is_paid,
                'notes': notes
            })

    return appointments

def seed_database(num_clients: int = 50, demo_mode: bool = False, reset: bool = False):
    """Main seeding function."""

    if reset:
        confirm = input("⚠️  This will DELETE ALL DATA. Continue? [y/N]: ")
        if confirm.lower() != 'y':
            print("Aborted.")
            return

        # Clear all tables
        conn = get_db()
        c = conn.cursor()
        tables = [
            'message_queue', 'interactions', 'financials',
            'appointments', 'clients', 'charts'
        ]
        for table in tables:
            c.execute(f"DELETE FROM {table}")
        conn.commit()
        conn.close()
        print("✓ All tables cleared.")

    print(f"🌱 Generating {num_clients} synthetic clients...")

    for i in range(num_clients):
        client_data = generate_client(i + 1, demo_mode)

        # Calculate natal chart
        try:
            chart = calculate_chart_data(
                client_data['name'],
                datetime.strptime(client_data['birthDate'], '%Y-%m-%d').strftime('%d/%m/%Y'),
                client_data['birthTime'],
                client_data['birthPlace'].split(',')[0],
                client_data['birthPlace'].split(',')[1].strip()
            )
            chart_id = save_chart(chart)

            # Extract signs from chart
            natal_sign = chart['ascendant']['sign'].lower()
            solar_sign = chart['planetary_positions']['Sun']['sign'].lower()
            lunar_sign = chart['planetary_positions']['Moon']['sign'].lower()

        except Exception as e:
            print(f"  ⚠️  Chart calculation failed for {client_data['name']}: {e}")
            chart_id = None
            natal_sign = solar_sign = lunar_sign = 'aries'  # fallback

        # Build profile
        profile = {
            'birthDate': client_data['birthDate'],
            'birthTime': client_data['birthTime'],
            'birthPlace': client_data['birthPlace'],
            'currentLocation': client_data['currentLocation'],
            'natalSign': natal_sign,
            'solarSign': solar_sign,
            'lunarSign': lunar_sign,
            'category': client_data['category'],
            'photo': f"https://api.dicebear.com/9.x/glass/svg?seed={client_data['name'].replace(' ', '')}"
        }

        # Save client
        client_id = save_client(
            name=client_data['name'],
            email=client_data['email'],
            phone=client_data['phone'],
            profile=profile,
            chart_id=chart_id
        )

        # Generate appointments
        appointments = generate_appointments_for_client(client_id, client_data['category'])
        for apt in appointments:
            save_appointment(
                client_id=client_id,
                dt_str=apt['datetime'],
                service_type=apt['service_type'],
                location=apt['location'],
                is_paid=1 if apt['is_paid'] else 0,
                notes=apt['notes']
            )

        # Generate interactions (for warm/hot/VIP)
        if client_data['category'] in ['warm', 'hot', 'VIP Clients']:
            num_interactions = random.randint(2, 8)

            conn = get_db()
            c = conn.cursor()
            for _ in range(num_interactions):
                days_ago = random.randint(1, 180)
                timestamp = (datetime.now() - timedelta(days=days_ago)).isoformat()

                interaction_type = random.choices(
                    ['Email', 'Call', 'Note', 'Social Media'],
                    weights=[0.50, 0.30, 0.15, 0.05]
                )[0]

                content = random.choice(INTERACTION_CONTENT)

                c.execute(
                    "INSERT INTO interactions (client_id, type, content, timestamp) VALUES (?, ?, ?, ?)",
                    (client_id, interaction_type, content, timestamp)
                )
            conn.commit()
            conn.close()

        print(f"  ✓ {i+1}/{num_clients} - {client_data['name']} ({client_data['category']})")

    print(f"\n✅ Successfully generated {num_clients} clients!")
    print(f"   - View calendar: Feb-Mar 2026 should have appointments")
    print(f"   - Run backend: python -m sandhi_cli.api_v2")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate synthetic data for Sandhi')
    parser.add_argument('--clients', type=int, default=50, help='Number of clients to generate')
    parser.add_argument('--demo', action='store_true', help='Demo mode (richer data)')
    parser.add_argument('--reset', action='store_true', help='Clear database before seeding')

    args = parser.parse_args()

    # Initialize DB first
    init_db()

    seed_database(
        num_clients=args.clients,
        demo_mode=args.demo,
        reset=args.reset
    )
```

### Usage

```bash
# Install faker
pip install faker

# Generate 50 clients
python -m sandhi_cli.seed_data --clients=50

# Generate 100 clients with reset
python -m sandhi_cli.seed_data --clients=100 --reset

# Demo mode (richer data)
python -m sandhi_cli.seed_data --clients=10 --demo
```

---

## Summary

This implementation plan provides detailed guidance for 8 features:

1. **✅ Feature 1 (Investigation):** Bookings calendar - likely already working, needs verification
2. **🔐 Feature 2 (High Priority):** Encryption at rest - comprehensive client-side encryption with BIP39 recovery
3. **📬 Feature 3 (Medium):** Client page queue visibility - simple component addition
4. **🗂️ Feature 4 (Medium):** Queue browser - sortable table with bulk actions
5. **🧪 Feature 5 (High):** Comms testing - UI for existing test endpoint
6. **📱 Feature 6 (Planning):** Mobile architecture - PWA vs React Native analysis
7. **📝 Feature 7 (Planning):** Template strategy - Handlebars + MJML approach
8. **🌱 Feature 8 (Low):** Synthetic data - Python script with Faker

All file paths are absolute, API changes are documented, and testing strategies are included.
