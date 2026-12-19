# CloudOpt AI – Frontend Prototype

A React + Vite dashboard prototype for the Intelligent Cloud Cost and Resource Optimization Agent hackathon project.

## Requirements
- Node.js 18+ (recommended)
- npm

## Run locally

```bash
npm install
npm run dev
```

Open the local URL printed by Vite (usually http://localhost:5173).

## Build

```bash
npm run build
```

## Included screens
- Overview dashboard
- Billing analytics
- Resource monitoring
- Cost forecasting
- AI agent center
- Optimization recommendations (detail modal)
- Approval center (demo approve/reject interactions)
- Reports
- Settings

## Important prototype notes
- All displayed cloud metrics, resource records, agent traces and savings are illustrative mock data. They are not live AWS/Azure/GCP data.
- Buttons and approval interactions are frontend demonstrations only. No cloud resources are modified and no real approval is persisted.
- Replace `src/data/mockData.js` with API calls through a service layer when the FastAPI backend is ready.
- Suggested backend API contracts are documented in `API_CONTRACT.md`.
