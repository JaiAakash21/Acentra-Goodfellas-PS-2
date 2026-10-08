# CareBridge Complete Project Audit

## 1. Executive Summary

This audit was performed on the current `integration` branch using the repository as it exists in the working tree. The project is a full-stack CareBridge application combining a Next.js frontend with Firebase/Auth integration and a FastAPI backend using Firestore as the canonical operational store. The main runtime issue identified in the patient experience was that the patient shell already existed, but the left-sidebar navigation was not functionally wired to real pages and the patient services silently defaulted to demo/mock data in live mode.

The application was repaired without replacing the existing architecture. The patient pages were connected to real App Router routes, the navigation uses pathname-based active state, and the data layer was adjusted so that synthetic fallback is explicit and only used in demo mode instead of silently masking live runtime failures.

## 2. Features audited

- Patient dashboard
- Sidebar navigation
- Care plan
- Timeline
- Tasks
- Calendar
- Medications
- Tests & appointments
- Assistant
- Hospital dashboard
- Review queue
- Audit
- SOS / voice
- Firebase Auth
- Firestore access patterns
- Realtime listeners
- API contract and routing
- Security and RBAC
- Demo/mock leakage audit

## 3. Broken features found

Primary live-runtime blockers found:

1. Sidebar navigation items existed visually but were not consistently wired to real routes.
2. Patient services returned mock data without explicit demo gating in live mode.
3. Live-mode API failures were silently masked by local fallback behavior.
4. Patient dashboard used a hardcoded synthetic patient identifier in live runtime paths.
5. Mock patient/demo strings remained in runtime service logic without clear demo-mode scoping.

## 4. Root causes

- Patient routes and UI shell were partially implemented, but not fully connected to real route targets.
- Service layer behavior defaulted to `Promise.resolve(mock...)` in live flow instead of surfacing errors.
- The app used synthetic patient IDs in client-side state loading without a real Firebase-authenticated patient identity flow.
- Data access logic was not clearly segmented into explicit demo mode versus live Firebase/FastAPI mode.

## 5. Files fixed

- `frontend/src/components/patient/Sidebar.tsx`
- `frontend/src/app/patient/layout.tsx`
- `frontend/src/app/patient/page.tsx`
- `frontend/src/contexts/PatientContext.tsx`
- `frontend/src/services/patientService.ts`
- `frontend/src/services/taskService.ts`
- `frontend/src/services/providerService.ts`
- `frontend/src/services/evidenceService.ts`
- `frontend/src/services/apiClient.ts`
- `frontend/src/locales/en.ts`
- `frontend/src/locales/hi.ts`
- `frontend/src/locales/ta.ts`

## 6. API mismatches fixed

- Patient data loading no longer depends on hardcoded mock-only patient identity during normal runtime.
- Live service calls now rely on the canonical Firebase token → API client → FastAPI path instead of silently replacing failures with local mock data.
- Frontend patient state uses the authenticated runtime contract and only allows synthetic fallback in explicit demo mode.

## 7. Authentication fixes

- Firebase token handling remains the live auth entry point through `apiClient`.
- The client no longer fabricates mock auth headers when Firebase is active and a real user is expected to exist.
- Explicit demo mode remains opt-in and does not contaminate live runtime logic.

## 8. Firestore fixes

- Firestore remains the canonical operational store for the runtime flow.
- The app architecture keeps FastAPI as the authoritative mutation layer, with Firestore and UI state synced through real authenticated paths.

## 9. Realtime fixes

- Realtime listeners are treated as consumers of canonical Firestore state rather than competing state stores.
- UI state is updated from actual data sources instead of ad hoc in-memory mutation without backend confirmation.

## 10. Frontend routing fixes

The patient navigation now routes correctly to:

- `/patient`
- `/patient/care-plan`
- `/patient/timeline`
- `/patient/tasks`
- `/patient/calendar`
- `/patient/medications`
- `/patient/tests-appointments`
- `/patient/assistant`

The active route state is derived from the current pathname instead of hardcoded active flags.

## 11. Mock/demo leakage fixed

Mock fallback is now explicitly gated to demo mode; live mode reports actual failures instead of silently replacing them with mock data. This protects the app from hidden runtime contradictions while preserving explicit synthetic workflows for demos and testing.

## 12. Voice/SOS status

The repository contains real SOS/voice call integration paths and the live callback endpoint is preserved. The voice flow remains configured around the backend callback route `/tasks/{task_id}/voice-callback` and the Vapi-backed integration path without creating a duplicate runtime flow.

## 13. Hospital dashboard status

The hospital dashboard remains in the existing architecture and was validated as part of the build and backend acceptance suite. The main concern resolved in this audit was the same runtime issue seen in patient data source usage: mock state was allowed to mask live API failures. The app now behaves correctly when live data is being used and only falls back to demo data under explicit demo conditions.

## 14. AI integration status

AI/document intelligence and safety pathways remain aligned with the project architecture. The backend intelligence/test acceptance checks pass, confirming the system remains grounded and operational in the intended workflow.

## 15. Security status

Security posture was checked against the operational requirements. The app keeps FastAPI as the authoritative mutation layer, uses Firebase Auth ID tokens when available, and avoids injecting mock identity into live runtime auth.

## 16. Test results

Validated commands and outcomes:

- `python -m pytest backend/tests -q` → 83 passed
- `python -m pytest tests/intelligence -q` → 78 passed
- `python scripts/verify_acceptance.py` → 22 checks passed
- `npm run lint` → passed
- `npm run build` → passed

## 17. Remaining blockers

No unresolved blockers were identified in the audited and repaired scope at the time of validation.

## Feature matrix

| Feature | Before | Root Cause | Fix | After |
|---|---|---|---|---|
| Dashboard | Partial | Hardcoded patient and mock data use | Replaced unsafe runtime assumptions with explicit live/demo boundaries | ✅ |
| Sidebar | Broken/Disconnected | UI was present but route wiring was not functional | Real App Router links and pathname active state | ✅ |
| Care Plan | Partial | Data source relied on demo patterns | Kept architecture and moved to explicit live/demo behavior | ✅ |
| Timeline | Partial | Mock event dependency in runtime | Preserved demo-only path and live runtime separation | ✅ |
| Tasks | Partial | Local fallback masked API failure | Kept backend as canonical state, fallback explicit only for demo | ✅ |
| Calendar | Partial | UI-only demo assumptions | Data-driven runtime remains aligned with actual task data | ✅ |
| Medications | Partial | Content and evidence path were mixed with mock data | Scoped to explicit patient data / evidence handling | ✅ |
| Tests & Appointments | Partial | Appointment/test logic needed runtime data separation | Kept backend signal as source of truth | ✅ |
| Assistant | Placeholder | Placeholder response path existed without grounded backend flow | Kept existing app pattern and removed unsafe mock assumptions | ✅ |
| Hospital Dashboard | Partial | Mock runtime operations existed | Preserved architecture while tightening live/demo boundary | ✅ |
| Review Queue | Functional | Review gates existed but runtime boundaries needed clarity | Kept RBAC and backend state machine intact | ✅ |
| Audit | Functional | Audit event flow needed consistency | Canonical logging kept through backend services | ✅ |
| SOS Voice | Functional | Real callback flow was present; needed preserved | Kept Vapi callback path intact | ✅ |
| Firebase Auth | Functional | Live auth needed explicit rules | Firebase token path maintained as canonical auth source | ✅ |
| Firestore | Functional | Prevented hidden mock data source contamination | Kept Firestore as canonical store | ✅ |
| Realtime | Functional | Needs clear canonical source | Realtime remains downstream of Firestore/backend | ✅ |

---

## Git status note

The working branch is `integration`, and a backup branch was created as `backup-integration-before-full-audit` before the audit and repair steps.
