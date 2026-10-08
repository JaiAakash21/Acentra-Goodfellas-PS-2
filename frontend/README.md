# CareBridge Frontend (Next.js + React + TypeScript)

This directory is owned by **Member 3** for the CareBridge hackathon prototype.

## Member 3 Responsibilities
- Next.js UI (App Router recommended)
- Patient Dashboard
- Admin / Coordinator Dashboard
- Human-in-the-Loop Review UI (clinical approvals / adjustments)
- Realtime Discharge & Follow-up Timeline UI

## Recommended Tech Stack
- Framework: Next.js (TypeScript)
- Styling: Modern CSS / UI components
- API Client: Fetch against `http://localhost:8000/api/v1`
- Realtime feed: Firebase Firestore client SDK (projected from backend by Member 4)

## Initialization Instructions (for Member 3)
To initialize Next.js in this directory:
```bash
cd frontend
npx create-next-app@latest . --typescript --eslint --no-tailwind --app --src-dir --import-alias "@/*"
npm install
npm run dev
```

## Backend API Endpoints to Consume
- `GET /health` - Health check
- `GET /api/v1/cases` - List discharge cases
- `GET /api/v1/cases/:id` - Case details
- `GET /api/v1/tasks/case/:case_id` - Tasks for a case
- `GET /api/v1/reviews/pending` - Review queue for clinicians/coordinators
- `POST /api/v1/reviews/:id/decision` - Approve, reject, or modify clinical action
- `GET /api/v1/execution-summary/:case_id` - Progress summary
- `GET /api/v1/providers` - Provider directory / matching
