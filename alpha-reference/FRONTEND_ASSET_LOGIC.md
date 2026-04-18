# Sandhi Frontend Asset Logic Trace

This document traces how the Sandhi UI (React/Vite) resolves and displays visual assets like client photos and astrological charts.

## 1. Client Photos (Avatars)
The logic for selecting a client's photo follows a fallback chain:

1.  **Database Override:** If the `clients` table's `profile` JSON contains a `photo` key, that URL is used.
2.  **API Standardization:** In `sandhi_cli/api_v2.py`, if a `dicebear.com` URL is detected, the backend enforces the `9.x/glass` theme using the client's name as a seed.
3.  **Frontend Fallback:** In `ClientProfile.tsx`, if no photo is provided by the API:
    ```tsx
    client.photo || `https://api.dicebear.com/7.x/avataaars/svg?seed=${client.name.replace(' ', '')}`
    ```
4.  **Error Handling:** The `ImageWithFallback.tsx` component (used in Figma-exported parts) catches 404s/errors and displays a base64-encoded SVG placeholder.

## 2. Astrological Charts & Dashas
Currently, high-fidelity chart assets are hardcoded for specific demonstration identities:

*   **Identity ID '1' (Griffyn Hancock / Demo Client):**
    *   **Main Chart:** Uses an imported asset mapped via Vite alias `figma:asset/a14...`.
    *   **Dasha Tables:** Uses two additional PNG assets (`dasha1Img`, `dasha2Img`).
*   **Other Clients:**
    *   If the ID is not '1', the system displays a generic Unsplash placeholder:
    ```
    https://images.unsplash.com/photo-1545320222-9b9bbf26430b (Astrology Natal Chart)
    ```

## 3. Astrological Sign Icons
*   **Source:** The `AstroSignIcon.tsx` component.
*   **Logic:** It receives a lowercase sign name (e.g., `'gemini'`) and maps it to a Unicode zodiac symbol (e.g., `♊`).
*   **Styling:** Icons are rendered inside a `zinc-100` (light) or `zinc-800` (dark) circle.

## 4. Communication Templates
In `CommsContent.tsx`, different transit types are associated with specific Unsplash visual vibes:
*   **Saturn Return:** Moody/dark (ID: 1516534775068)
*   **Yoga Retreat:** Calm/zen (ID: 1506126613408)
*   **Business +:** Professional (ID: 1507679799987)

---
*Note: The frontend expects the API to provide signs in lowercase. If the backend provides 'Aries', the frontend fallback defaults the icon to Aries as well due to a key mismatch in the mapping object.*
