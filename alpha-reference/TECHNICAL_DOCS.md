# Sandhi Technical Documentation

**Version**: Alpha-0.2  
**Last Updated**: 2026-02-10

## 1. Architecture Overview

Sandhi is a full-stack astrological CRM with the following architecture:

```
┌─────────────────────────────────────────────────────────────┐
│                      Browser (localhost:3000)               │
│  ┌─────────────────────────────────────────────────────────┐
│  │                   React UI (Vite)                        │
│  │  - ClientProfile, BookingsContent, CommsContent, etc.   │
│  │  - SessionContext (global state)                        │
│  └─────────────────┬───────────────────────────────────────┘
└────────────────────┼────────────────────────────────────────┘
                     │ HTTP REST (fetch)
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              Backend API (localhost:8001)                    │
│  ┌─────────────────────────────────────────────────────────┐
│  │          FastAPI (uvicorn)                              │
│  │  - /api/clients (with upcomingBookings) ✅              │
│  │  - /api/appointments (month/year calendar) ✅           │
│  │  - /api/now (system time) ✅ NEW                        │
│  │  - /api/bookings, /api/locations, etc.                  │
│  └─────────────────┬───────────────────────────────────────┘
└────────────────────┼────────────────────────────────────────┘
                     │ SQL queries
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                   SQLite (sandhi.db)                         │
│  - clients, appointments, interactions, financials          │
│  - charts, locations, routines                              │
│  - 158 future appointments seeded (Feb-Mar 2026) ✅         │
└─────────────────────────────────────────────────────────────┘
```

## 2. Tech Stack

### Backend
- **Language**: Python 3.13+
- **Framework**: FastAPI (async/await ready)
- **Server**: Uvicorn ASGI server
- **Database**: SQLite3 with sqlite3 module
- **Port**: 8001
- **Key Dependencies**:
  - `pydantic` (v2) - Data validation & models
  - `fastapi` - Web framework
  - `uvicorn` - ASGI application server

### Frontend
- **Language**: TypeScript 5+
- **Framework**: React 18.2+
- **Build Tool**: Vite 6.3+
- **Package Manager**: npm
- **Port**: 3000 (dev/prod)
- **Styling**: Tailwind CSS v4
- **UI Components**: shadcn/ui (Radix primitives)
- **Icons**: Lucide React
- **HTTP**: Fetch API

### Database
- **Type**: SQLite3 (file-based, `sandhi.db`)
- **Schema**: 8+ tables (clients, appointments, interactions, financials, charts, locations, routines)
- **Data**: 20+ client profiles, 158 future appointments (Feb-Mar 2026)

## 3. Database Schema

### CRM Tables

#### `clients`
```sql
CREATE TABLE clients (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    birthDate TEXT,
    birthTime TEXT,
    birthPlace TEXT,
    currentLocation TEXT,
    chart_id INTEGER,
    profile TEXT,  -- JSON: {photo, natalSign, solarSign, lunarSign, category}
    created_at TIMESTAMP
);
```

#### `appointments` ✅ (158 seeded for Feb-Mar 2026)
```sql
CREATE TABLE appointments (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL,
    datetime TEXT NOT NULL,  -- "2026-02-12 14:45:00"
    service_type TEXT,       -- "Consultation", "Follow-up", "Intro Session", "Workshop"
    location TEXT,           -- "Melbourne CBD", "Online", etc.
    is_paid INTEGER,         -- 0 or 1
    notes TEXT,
    sms TEXT,
    email TEXT,
    created_at TIMESTAMP
);
```

#### `interactions`
```sql
CREATE TABLE interactions (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL,
    type TEXT,              -- "Email", "Call", "Note", "Social Media"
    content TEXT,
    timestamp TEXT,
    created_at TIMESTAMP
);
```

#### `financials`
```sql
CREATE TABLE financials (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL,
    appointment_id INTEGER,
    amount REAL,
    status TEXT,            -- "paid", "pending", "overdue"
    created_at TIMESTAMP
);
```

#### `charts`
```sql
CREATE TABLE charts (
    id INTEGER PRIMARY KEY,
    client_id INTEGER,
    calculation_date TEXT,
    data TEXT,              -- JSON blob of planetary positions
    created_at TIMESTAMP
);
```

#### `locations`
```sql
CREATE TABLE locations (
    id INTEGER PRIMARY KEY,
    city TEXT,
    country TEXT,
    latitude REAL,
    longitude REAL,
    timezone TEXT
);
```

#### `routines`
```sql
CREATE TABLE routines (
    id INTEGER PRIMARY KEY,
    name TEXT,
    description TEXT,
    template TEXT,          -- JSON: astrological trigger + message
    created_at TIMESTAMP
);
```

## 4. API Specification

### Base URL
`http://localhost:8001/api`

### Key Endpoints

#### `GET /api/now` ✅ NEW
Returns server's actual system time.

**Response:**
```json
{
  "iso": "2026-02-10T12:06:49.372068",
  "date": "2026-02-10",
  "time": "12:06:49",
  "day": 10,
  "month": 2,
  "year": 2026,
  "dayOfWeek": "Tuesday"
}
```

**Use Case**: Frontend queries this to synchronize calendar highlighting and date comparisons.

---

#### `GET /api/clients` ✅ (Returns upcomingBookings)
List all clients with computed summary data (incoming bookings computed from appointments).

**Response** (abbreviated):
```json
[
  {
    "id": "225",
    "name": "Sarah Mitchell",
    "email": "sarah.mitchell@gmail.com",
    "phone": "+61 412 345 678",
    "birthDate": "1987-06-15",
    "birthTime": "14:30",
    "birthPlace": "Melbourne, Australia",
    "currentLocation": "Melbourne, Australia",
    "natalSign": "gemini",
    "solarSign": "cancer",
    "lunarSign": "leo",
    "photo": "https://api.dicebear.com/...",
    "chart_id": 141,
    "upcomingBookings": [
      {
        "date": "12 Feb 2026",
        "time": "1:45pm",
        "daysAway": 2,
        "location": "Fitzroy",
        "paid": true,
        "notes": "Test appointment - Workshop",
        "service_type": "Workshop"
      },
      ...
    ],
    "sessions": [],
    "interactions": [ ... ],
    "financialSummary": {
      "totalRevenue": 300.0,
      "pendingInvoices": 1
    }
  }
]
```

**Logic**: Backend compares `appointments.datetime > datetime.now()` (server time) to populate `upcomingBookings`.

---

#### `GET /api/appointments?month=<month>&year=<year>` ✅
Fetch appointments for a specific month/year (calendar data).

**Response:**
```json
{
  "10": [
    {
      "clientId": "225",
      "clientName": "Sarah Mitchell",
      "time": "1:45pm",
      "color": "orange",
      "serviceType": "Workshop"
    },
    ...
  ],
  "11": [ ... ],
  "12": [ ... ]
}
```

**Color Mapping**: `"Consultation" → "orange"`, `"Follow-up" → "blue"`, `"Intro Session" → "green"`, `"Workshop" → "purple"`.

---

#### `POST /api/bookings`
Create a new appointment.

#### `PATCH /api/clients/{id}`
Update client details.

#### `GET /api/locations?q=<query>`
Search locations (cities/countries).

## 5. Frontend Components

### Tab Structure

```
App (port 3000)
├── TabNavigation (selects tab)
└── [Active Tab]
    ├── CLIENTS TAB
    │   ├── ClientSidebar (search + filters)
    │   └── ClientProfile (detail + manifesting schedule)
    │
    ├── BOOKINGS TAB
    │   ├── BookingsSidebar (new booking form)
    │   └── BookingsContent (Feb/Mar calendar with dynamic highlighting ✅)
    │
    ├── COMMS TAB
    │   ├── CommsSidebar (broadcast filter)
    │   └── CommsContent (message pipeline - all form handlers fixed ✅)
    │
    └── INSIGHTS TAB (placeholder)
```

### Global State (SessionContext)

```tsx
interface SessionContextType {
  clients: Client[]
  loading: boolean
  refreshKey: number
  refreshData: () => void  // Increment refreshKey to refetch
}
```

### Key Components

#### ClientProfile.tsx ✅
- Displays "Manifesting Schedule" section with upcoming bookings
- Fetches from `client.upcomingBookings` array
- Shows date, time, daysAway, service_type, location, paid status
- No longer shows empty schedules for clients with future bookings

#### BookingsContent.tsx ✅
- Queries `/api/now` on mount to get current day
- Highlights correct day in calendar (now Feb 10, not hardcoded 9)
- Displays month view with appointment indicators
- Colors appointments by service type

#### CommsContent.tsx ✅ (FIXED)
- All form fields now have proper `onChange` handlers:
  - `<select value={planet1} onChange={(e) => updateRow(...)}>`
  - `<select value={eventType} onChange={(e) => updateRow(...)}>`
  - `<select value={template} onChange={(e) => updateRow(...)}>`
  - `<textarea value={customContent} onChange={(e) => updateRow(...)}>`
- No more React warnings about controlled inputs

## 6. Recent Changes (Alpha-0.2)

### Backend (`sandhi_cli/api_v2.py`)
✅ **Added `/api/now` endpoint** (lines 115-130)
- Returns server's actual system time with ISO format
- Supports AU-East timezone context
- Frontend uses this for calendar date synchronization

### Frontend (`Sandhi UI/src/`)

✅ **Added Comms Routines System** (`components/CommsContent.tsx`)
- **Routines Library**:
  - New "Routines" button opens a large, dark-themed dialog
  - View and import pre-configured astrological rule sets
  - Collapsible routine details with rule previews
- **Group Linking**:
  - Ability to select multiple events and "Link" them into a named group
  - Groups are displayed as distinct, collapsible cards with blue accents
  - "Ungroup" functionality to flatten groups without deleting rules
- **State Persistence**:
  - Implemented `CommsContext` to persist event configurations and routines across tab switches
  - Wrapped `AppContent` in `CommsProvider`
- **UI/UX Improvements**:
  - "Preview & Send" button (renamed from "Accept Pipeline")
  - Natural language previews for rules (e.g., "Jupiter transits 6th from Moon")
  - Checkboxes for active event selection

✅ **Fixed form field warnings** (`components/CommsContent.tsx`)
- Added `onChange` handlers to all controlled form components
- Select elements: planet1, eventType, template
- Textarea: customContent
- Resolved React warning: "You provided a `value` prop ... without an `onChange` handler"

✅ **Fixed calendar date highlighting** (`components/BookingsContent.tsx`)
- Changed hardcoded `day === 9` to dynamic `currentDay` state
- Fetches current day from `/api/now` on component mount
- Calendar now correctly highlights February 10 (not 9)

✅ **Added system time API integration** (`lib/api.ts`)
- New `getSystemTime()` function
- Returns `SystemTime` interface
- Used by frontend for date sync

### Database (`sandhi.db`)
✅ **Seeded 158 future appointments** (Feb 10 - Mar 31, 2026)
- Created `seed_future_appointments.py` script
- Distributed 2-4 appointments per day
- Service types: Consultation, Follow-up, Intro Session, Workshop
- Locations: Melbourne CBD, Brunswick, Fitzroy, South Yarra, Online
- Payment variation: 50% paid, 50% unpaid

**Result:**
- Clients now display "Manifesting Schedule" with real booking data
- Calendar shows appointment distribution across February/March
- Both `/api/clients` and `/api/appointments` return populated data

## 7. Development Patterns

### Adding an API Endpoint

1. Define Pydantic model in `api_v2.py`
2. Implement route with `@app.get()` or `@app.post()`
3. Add client function in `lib/api.ts`
4. Use in component with `useEffect` + `then()`

### Adding a Form Field

All form inputs must have:
- Controlled value: `value={formData.field}`
- Change handler: `onChange={(e) => handleChange('field', e.target.value)}`
- Optional: Disabled state during submission

Example:
```tsx
<input 
  value={formData.myField}
  onChange={(e) => handleChange('myField', e.target.value)}
  disabled={isSubmitting}
  className={inputClass}
/>
```

## 8. Debugging

**Backend not responding?**
```bash
curl http://localhost:8001/api/now
```

**No future appointments?**
```bash
sqlite3 sandhi.db "SELECT COUNT(*) FROM appointments WHERE datetime >= '2026-02-10';"
```

**Calendar showing wrong date?**
```bash
# Open browser DevTools Network tab
# Check GET /api/now response has correct "day": 10
```

**Form warnings in console?**
```bash
# Inspect element in React DevTools
# Verify all <select> and <textarea> have onChange handlers
```

## 9. Known Issues & TODOs

- [ ] Astrological calculations not fully integrated
- [ ] Message queue system not implemented
- [ ] No authentication layer
- [ ] No automated test suite
- [ ] Chart data hardcoded for demo client only
- [ ] Real ephemeris data not loaded

## 10. Future Improvements

- Implement real ephemeris integration
- Add message queue + email/SMS delivery
- Build user authentication & multi-tenant support
- Create analytics dashboard
- Add automated test suite (pytest + vitest)
- Implement calendar sync (Google Calendar, Calendly)
- Mobile-responsive UI