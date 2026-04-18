# Sandhi - Astrological CRM & Appointment System

A modern, full-stack astrological CRM with real-time appointment calendaring, client management, and communication pipeline for astrology practitioners.

**Status**: Active development (Sandhi-Alpha-0.2 branch)  
**Last Updated**: 2026-02-10

## System Overview

Sandhi consists of:
- **Backend API**: FastAPI (Python) running on port 8001
- **Frontend UI**: React + Vite running on port 3000 (dev) / 3000 (served)
- **Database**: SQLite3 (`sandhi.db`)
- **Timezone**: Australia/East (mock date: Feb 10, 2026)

### Key Features
✅ Client Management with astrological sign tracking  
✅ Appointment Calendar with real-time date synchronization  
✅ Communication Pipeline for broadcast scheduling  
✅ **Astrological Routines**: Save & reuse message trigger logic  
✅ Session Timeline and interaction history  
✅ RESTful API with system time endpoint  
✅ Controlled form components with state management  

## Quick Start

### Prerequisites
- Python 3.13+ with virtual environment (`.venv`)
- Node.js 18+ (for frontend)
- SQLite3 (included in Python)

### Clone & Setup

```bash
git clone https://github.com/GriffynHancock/Sandhi.git
cd Sandhi
```

### Backend Setup

```bash
# Activate virtual environment
source .venv/bin/activate

# Install dependencies (if needed)
pip install -r requirements.txt

# Verify database exists
ls -la sandhi.db

# Start API server on port 8001
python -m sandhi_cli.api_v2
```

**Backend endpoints:**
- `GET /api/clients` - List all clients with upcoming bookings
- `GET /api/clients/search?q=name` - Search clients
- `GET /api/appointments?month=2&year=2026` - Calendar data
- `GET /api/locations?q=city` - Location search
- `GET /api/now` - System time (returns day, month, year, timestamp)
- `POST /api/bookings` - Create appointment
- `PATCH /api/clients/{id}` - Update client

### Frontend Setup

```bash
cd "Sandhi UI"

# Install dependencies (one-time)
npm install

# Start dev server on port 3000
npm run dev

# Build production bundle
npm run build
```

**Frontend structure:**
- `/src/components/` - React components (ClientProfile, BookingsContent, CommsContent, etc.)
- `/src/lib/api.ts` - API client with type-safe endpoints
- `/src/contexts/SessionContext.tsx` - Global client/session state
- `/src/types/client.ts` - TypeScript types and interfaces
- `/build/` - Production build output

### Full Local Development (Both servers)

```bash
# Terminal 1: Backend
source .venv/bin/activate
python -m sandhi_cli.api_v2

# Terminal 2: Frontend
cd "Sandhi UI"
npm run dev
```

Then open browser to `http://localhost:3000`

---

## Recent Changes (Version Alpha-0.2)

### 🐛 Bug Fixes
- **Form Field Warnings**: Added missing `onChange` handlers to all form inputs in `CommsContent.tsx`
  - Fixed controlled select elements for planet1, eventType, template
  - Fixed textarea customContent field
  - Resolved React warnings about read-only fields

### 📅 Calendar & Date Handling
- **System Time API**: Added `/api/now` endpoint to query server's actual date/time
  - Supports AU-East timezone
  - Returns structured date/time data (day, month, year, dayOfWeek, ISO format)
  - Eliminates browser timezone mismatches

- **Calendar Highlighting**: Fixed hardcoded date (Feb 9) to dynamic system date
  - Calendar now correctly highlights current day (Feb 10)
  - Frontend queries backend for accurate date context

### 📊 Future Appointments
- **Data Seeding**: Added 158 future appointments for Feb-Mar 2026
  - Distributed across 20+ clients
  - Includes varied service types, locations, payment statuses
  - Created `seed_future_appointments.py` for reproducible seeding

- **Upcoming Bookings Display**: 
  - Clients page now shows "Manifesting Schedule" with future appointments
  - Bookings calendar displays month view with appointment indicators
  - Shows booking details (date, time, service type, location, payment status)

### ✨ Frontend Enhancements
- All form fields now properly handle state changes
- Calendar navigation (February ↔ March)
- Client filtering by astrological signs (Natal, Sun, Moon)
- Category-based client filtering
- Real-time API refresh

---

## Architecture

### Project Structure
```
Sandhi/
├── README.md                          # This file
├── TECHNICAL_DOCS.md                  # Detailed architecture & schema
├── FRONTEND_ASSET_LOGIC.md            # Frontend asset resolution logic
├── README_AZURE.md                    # Azure deployment guide
├── sandhi.db                          # SQLite database
├── requirements.txt                   # Python dependencies
│
├── sandhi_cli/                        # Backend Python package
│   ├── api_v2.py                      # FastAPI server (port 8001)
│   ├── db.py                          # Database schema & queries
│   ├── main.py                        # CLI entry point
│   ├── api.py                         # Legacy API (reference)
│   ├── chart.py                       # Astrological calculations
│   ├── scheduler.py                   # Event scheduling logic
│   ├── config.py                      # Configuration
│   ├── seed_data.py                   # Database initialization
│   ├── seed_locations.py              # Location data
│   └── __pycache__/                   # Compiled Python
│
├── Sandhi UI/                         # Frontend React project
│   ├── package.json                   # NPM dependencies
│   ├── vite.config.ts                 # Vite build config
│   ├── tsconfig.json                  # TypeScript config
│   ├── index.html                     # Entry HTML
│   ├── src/
│   │   ├── main.tsx                   # React entry point
│   │   ├── App.tsx                    # Main app component
│   │   ├── index.css                  # Global styles
│   │   ├── lib/
│   │   │   └── api.ts                 # API client (includes getSystemTime())
│   │   ├── types/
│   │   │   └── client.ts              # TypeScript interfaces
│   │   ├── contexts/
│   │   │   └── SessionContext.tsx     # Global state management
│   │   ├── components/
│   │   │   ├── App.tsx                # Layout & tab manager
│   │   │   ├── ClientProfile.tsx      # Client detail view
│   │   │   ├── ClientSidebar.tsx      # Client list & filters
│   │   │   ├── BookingsContent.tsx    # Calendar view (**dynamic date highlighting**)
│   │   │   ├── BookingsSidebar.tsx    # Booking form
│   │   │   ├── CommsContent.tsx       # Message pipeline (**fixed form handlers**)
│   │   │   ├── CommsSidebar.tsx       # Broadcast recipient filter
│   │   │   ├── AstroSignIcon.tsx      # Zodiac symbol renderer
│   │   │   └── ui/                    # shadcn/ui components
│   │   └── assets/                    # Static images
│   ├── build/                         # Production build (regenerated by npm run build)
│   └── node_modules/                  # NPM packages
│
├── ephe/                              # Ephemeris data (optional, for chart calculations)
├── Photos/                            # Client photos directory
└── scripts/
    ├── stage.sh                       # Local development launcher
    ├── azure_setup_and_deploy.sh      # Azure deployment
    ├── azure_start_stop.sh            # Azure start/stop control
    └── seed_future_appointments.py    # Generate test appointments
```

### Database Schema

**Core CRM Tables:**
- `clients` - Client profiles, birth data, current location
- `appointments` - Bookings with date/time, service type, payment status
- `interactions` - Call logs, emails, notes with timestamps
- `financials` - Revenue tracking and invoice status

**Astrological Tables:**
- `charts` - Natal chart calculations (JSON blob of planetary positions)
- `locations` - Geographic data (city, country, latitude, longitude, timezone)
- `routines` - Reusable astrological event templates

### API Response Types

**Client Object:**
```typescript
{
  id: string
  name: string
  email?: string
  phone?: string
  birthDate: string
  birthTime: string
  birthPlace: string
  currentLocation: string
  natalSign: string       // e.g., "aries"
  solarSign: string
  lunarSign: string
  photo?: string          // Avatar URL
  upcomingBookings: Booking[]
  sessions: Session[]
  interactions: Interaction[]
  financialSummary: {
    totalRevenue: number
    pendingInvoices: number
  }
}
```

**Booking Object:**
```typescript
{
  date: string            // e.g., "12 Feb 2026"
  time: string            // e.g., "1:45pm"
  daysAway: number
  location: string
  paid: boolean
  notes: string
  service_type: string
}
```

**System Time Object:**
```typescript
{
  iso: string             // "2026-02-10T12:06:49.372068"
  date: string            // "2026-02-10"
  time: string            // "12:06:49"
  day: number             // 10
  month: number           // 2
  year: number            // 2026
  dayOfWeek: string       // "Tuesday"
}
```

---

## Frontend UI Tabs

### 1. Clients Tab
- Left sidebar: Client list with search & filtering
  - Filter by astrological signs (Natal/Sun/Moon)
  - Filter by category (cold, warm, hot, VIP, etc.)
  - Resizable divider
- Main view: Client profile with:
  - Identity card (photo + zodiac signs)
  - Natal chart & dasha visualizations
  - **Manifesting Schedule** - Future appointments grid
  - Session chronicle (past interactions timeline)
  - CRM interaction history

### 2. Bookings Tab
- Left sidebar: New booking form with:
  - Client search & selection
  - Natal data entry (birth date/time/place/location)
  - Booking logistics (date, time, type)
  - Contact preferences (SMS/Email reminders)
- Main view: Month calendar (Feb/Mar 2026) showing:
  - Appointment indicators with client names
  - Color-coded by service type
  - Today's date highlighted

### 3. Comms Tab (Communication Pipeline)
- Left sidebar: Broadcast recipient filter
- Main view: Event-based messaging template builder
  - Define astrological triggers (transits, conjunctions, etc.)
  - Select recipient cohorts
  - Compose broadcast payload

### 4. Insights Tab (Placeholder)

---

## Development Workflow

### Adding a New API Endpoint

1. Define model in `sandhi_cli/api_v2.py`
2. Implement route with `@app.get()` or `@app.post()`
3. Add client function in `Sandhi UI/src/lib/api.ts`
4. Use in component via `const data = await fetchData()`

### Adding a New Component

```bash
cd "Sandhi UI"
# Create component in src/components/
touch src/components/MyComponent.tsx
```

Use TypeScript and import from UI primitives:
```tsx
import { Client } from '../types/client';
import { Button } from './ui/button';

export function MyComponent({ client }: { client: Client }) {
  return <div>{client.name}</div>;
}
```

### Running Tests

#### Astrological Accuracy & Verification
New tooling has been added to verify the accuracy of astrological calculations (Mercury Retrograde, Jupiter-Moon transits, etc.) against gold standard dates or manual JHora verification.

- **`verify_astro_logic.py`**: Simulates frontend requests (message pipeline previews) and compares results against expected astronomical dates.
- **`generate_confirmation_data.py`**: Generates a detailed report (`CONFIRMATION.md`) for manual verification. It outputs dates, times, and signs for planetary events with ~30 minute precision.

To run the verification report:
```bash
source .venv/bin/activate
python generate_confirmation_data.py
# Check CONFIRMATION.md for results
```

**Known Issues & TODOs (Astro Logic):**
- [ ] **Natal Planet Checks**: Currently, calculations focus on transiting planet-to-planet and transiting planet-to-sign/house. Integration with natal planet positions for specific client charts (e.g. "Transit Jupiter conjunct Natal Moon") needs further testing and verification.
- [ ] No automated test suite for API endpoints.
- [ ] Astrological calculations not fully integrated with the UI charts (chart.py is a stub for some features).

- [ ] `Guidelines.md` is empty - remove or repurpose
- [ ] Azure deployment scripts need testing with current API
- [ ] No automated test suite
- [ ] Astrological calculations not fully integrated (chart.py is stub)
- [ ] Message queue system not yet implemented
- [ ] No authentication/authorization layer
- [ ] Frontend timezone handling could be more robust

---

## Deployment

### Local Development
Use `stage.sh` script to launch both servers:
```bash
chmod +x stage.sh
bash stage.sh
```

### Azure Deployment
See [README_AZURE.md](README_AZURE.md) for step-by-step instructions.

Requirements:
- Azure CLI installed and configured
- Azure subscription with credits
- Globally unique app name

---

## Contributing

When making changes:
1. Update relevant markdown docs
2. Test both backend and frontend
3. Verify no console errors in browser DevTools
4. Commit with descriptive message referencing what was fixed

---

## License & Attribution

- Frontend UI components from [shadcn/ui](https://ui.shadcn.com/) (MIT)
- Icons from [Lucide React](https://lucide.dev/) (ISC)
- Photos from [Unsplash](https://unsplash.com) (free commercial use)
- See [Attributions.md](Sandhi%20UI/src/Attributions.md)

---

## Support

For issues or questions:
- Check [TECHNICAL_DOCS.md](TECHNICAL_DOCS.md) for architecture details
- Review [FRONTEND_ASSET_LOGIC.md](FRONTEND_ASSET_LOGIC.md) for asset resolution
- Check browser console for frontend errors
- Check backend logs: `curl http://localhost:8001/api/now`
