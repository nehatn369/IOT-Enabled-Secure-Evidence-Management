# Secure Evidence Dashboard Frontend

This is the React frontend for the Secure Evidence Management Dashboard.

## Setup

1. Install node dependencies:
   ```bash
   cd SecureEvidenceDashboard/frontend
   npm install
   ```

2. Start the development server:
   ```bash
   npm run dev
   ```

3. Open the URL shown in the terminal (usually `http://127.0.0.1:4173`).

The frontend proxies API calls to `http://127.0.0.1:5000`.

## Notes

- The backend must be running from `SecureEvidenceDashboard/app.py`.
- The React app uses `/api/*` endpoints via Vite proxy.
- For production, you can build the frontend with `npm run build`.
