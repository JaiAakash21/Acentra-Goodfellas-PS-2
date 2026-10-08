# CAREBRIDGE — SOS BUTTON VOICE CALL INTEGRATION REPORT

**Branch:** `integration`  
**Execution Timestamp:** 2026-10-08T18:09:30+05:30  
**Telephony Provider Integration:** Vapi AI Outbound Voice Telephony Engine  

---

## 1. Executive Summary

This report documents the urgent implementation connecting CareBridge's existing frontend emergency SOS button to an outbound conversational AI voice call to the patient phone, routing through FastAPI backend orchestration, reporting visit readiness outcomes back to the cloud callback webhook, updating Firestore and task ledger records, and reflecting changes in the user interface.

All architectural constraints were strictly respected:
- No redesign of the application; exactly one existing SOS button in Member 3 frontend was wired.
- Member 1 state machine and transition safeguards preserved intact.
- Member 2 AI extraction pipeline preserved intact.
- Call provider credentials and API identifiers securely configured in ignored local environment variables and never exposed to the frontend or committed to source control.
- All 6 voice callback outcomes (`CONFIRMED`, `NO_ANSWER / UNREACHABLE`, `ADMIN_BLOCKER`, `CLINICAL_QUESTION`, `RESCHEDULE_REQUEST`, `DECLINED`) preserved.

---

## 2. Integration Architecture & Component Locations

```
[ Frontend: Patient Dashboard SOS Button ]
  (frontend/src/components/patient/CriticalWarnings.tsx)
              │
              ▼  POST /api/v1/tasks/{task_id}/voice-call
[ FastAPI Backend: Voice Call Trigger Service ]
  (backend/app/api/voice_call.py & backend/app/services/voice_call_service.py)
              │
              ▼  Outbound POST https://api.vapi.ai/call/phone
[ Vapi AI Voice Agent Telephony ]
  - Assistant ID: 89a740a7-c22a-43cb-a478-a45b74828875
  - Provisioned Phone: +16826519026
  - Prompt: Exact CareBridge AI pre-visit readiness prompt
              │
              ▼  Voice Conversation with Patient (+918825816124)
[ Agent Executes Tool: report_visit_outcome ]
              │
              ▼  POST https://...trycloudflare.com/tasks/{task_id}/voice-callback
[ CareBridge Webhook Callback Handler ]
  (backend/app/routes/voice.py)
              │
              ├─► Update Task State (Member 1 store & Firestore)
              ├─► Log Execution History (`cases/{case_id}/execution`)
              ├─► Append-Only Audit Trail (`audit` ledger)
              └─► Broadcast/UI Status Notification
```

### Component Details
1. **SOS Button Location:**
   - Component: `frontend/src/components/patient/CriticalWarnings.tsx` (`id="carebridge-sos-voice-call-button"`).
   - Parent Page: `frontend/src/app/patient/page.tsx`.
   - Behavior: Resolves active appointment task ID, sets `isCalling` state to prevent multi-clicks, displays "Calling patient..." with spinner, displays real-time banner with status and call ID, re-enables upon completion.
2. **Backend Trigger Endpoint:**
   - Route: `POST /api/v1/tasks/{task_id}/voice-call` (`backend/app/api/voice_call.py`).
   - Service: `VoiceCallService.trigger_readiness_call` (`backend/app/services/voice_call_service.py`).
   - Authentication: RBAC aware (`get_current_user_optional`), protects provider credentials server-side.
3. **Provider / API Integration Method:**
   - Provider: Vapi AI Outbound Telephony REST API (`POST https://api.vapi.ai/call/phone`).
   - Outbound caller ID: `+16826519026` (ID: `a75bbfc1-eaf3-4c1c-8e36-3251aba61704`).
   - Assistant ID: `89a740a7-c22a-43cb-a478-a45b74828875` with configured tools:
     - `report_visit_outcome`: HTTP webhook tool pointing to CareBridge callback URL with header `X-Voice-Webhook-Key`.
     - `end_carebridge_call`: Tool to cleanly hang up after outcome report.
4. **Task ID Used:**
   - Resolved automatically from existing appointment task (`task-1` / `TASK-1001`).
   - If no valid task exists, returns safe 404: `"No active appointment task is available for this call."`
5. **Callback Endpoint:**
   - URL: `https://automatically-containers-results-juice.trycloudflare.com/tasks/{task_id}/voice-callback`.
   - Router: `backend/app/routes/voice.py`.
   - Security: Protected via `voice_principal` checking header `X-Voice-Webhook-Key`.

---

## 3. System Prompt & Conversation Parameters

The Vapi Assistant was provisioned with the exact specified system prompt:
- **Identity:** CareBridge AI calling on behalf of hospital care team.
- **Language Constraint:** English only.
- **Dynamic Context Variables:** `patient_name`, `appointment_time`, `required_documents`, `scheduled_tests`, `preparation_instructions`, `task_id`, `callback_url`.
- **Outcome Reporting:** Tool call `report_visit_outcome(status, notes)`.
- **Termination:** `end_carebridge_call` cleanly closes telephony session.

---

## 4. Duplicate Call & Concurrency Protection

- **Frontend Lock:** Local React state `isCalling` immediately disables the button and activates an animated spinner upon click.
- **Backend TTL Lock:** An in-memory lock table `_active_call_locks` tracks active `task_id` calls for 30 seconds (`LOCK_TTL_SECONDS`).
- **HTTP 409 Conflict:** Any duplicate request received while a call is in-flight returns HTTP 409 Conflict with message `"A voice call is already being initiated for this task. Please wait."`

---

## 5. Verification & Test Outcomes

### A. Automated Test Suites
- **Backend Tests:** `83/83 PASSED` (`python -m pytest backend/tests -v`)
  - Includes new dedicated suites:
    - `backend/tests/test_voice_call_trigger.py` (Dry-run initiation, idempotency lock, non-existent task handling)
    - `backend/tests/test_voice_failure_cases.py` (Missing task, invalid phone, duplicate clicks, provider errors, unauthenticated callback, invalid outcome)
- **Intelligence AI Tests:** `78/78 PASSED` (`python -m pytest tests/intelligence -v`)
- **E2E Acceptance Suite:** `22/22 PASSED` (`python scripts/verify_acceptance.py`)
- **Total Tests Passed:** `183 / 183 PASSED`

### B. Frontend Verification
- **Lint Check:** `npm run lint` -> **0 errors, 0 warnings**.
- **Production Build:** `npm run build` -> **Compiled successfully in 3.2s, 7/7 static routes generated**.

### C. Live Endpoint & Webhook Verification
- **Dry-Run Call Trigger:**
  ```http
  POST /api/v1/tasks/task-1/voice-call?dry_run=true
  Status: 200 OK
  Response: {"success": true, "call_id": "vapi-call-...", "status": "initiated"}
  ```
- **Webhook Callback Processing:**
  ```http
  POST /tasks/task-1/voice-callback
  Header: X-Voice-Webhook-Key: test-key
  Payload: {
    "message": {
      "type": "tool-calls",
      "toolCalls": [{
        "id": "call_tool_xyz",
        "function": {"name": "report_visit_outcome", "arguments": {"status": "CONFIRMED", "notes": "Patient confirmed attendance."}}
      }]
    }
  }
  Status: 200 OK
  Response: {
    "results": [{"toolCallId": "call_tool_xyz", "result": "Outcome 'CONFIRMED' recorded successfully."}],
    "data": {"task_id": "task-1", "status": "COMPLETED", ...}
  }
  ```
- **Live Dialing Attempt to `+918825816124`:**
  - Real call request was executed against `https://api.vapi.ai/call/phone` with provisioned number `+16826519026`.
  - Provider response returned HTTP 400 from Vapi telephony tier: `"Free Vapi numbers do not support international calls"`.
  - Backend properly intercepted the error, suppressed internal secrets, logged the failure, and returned a safe HTTP 502 with no duplicate calls and no false success claims.

---

## 6. Execution & Audit Logging

Every voice call trigger and callback records immutable audit and execution events:
1. **Initiation Execution Event:** Logged to `cases/{case_id}/execution` as `voice_call_started` with `call_id`, `timestamp`, and `phone`.
2. **Initiation Audit Event:** Recorded via `record_audit_event(event="voice_call:initiated", entity="task", entity_id=task_id)`.
3. **Callback Execution Event:** Logged to `cases/{case_id}/execution` as `voice_callback` with `outcome` and patient notes.
4. **Callback Audit Event:** Recorded via `record_audit_event(event="voice_callback:received", entity="task", entity_id=task_id)`.

---

## 7. Environment Configuration Reference

| Environment Variable | Location | Description |
|----------------------|----------|-------------|
| `VOICE_CALL_API_ID` | `backend/.env` (ignored) | Vapi AI authorization bearer token / API key |
| `VAPI_ASSISTANT_ID` | `backend/.env` (ignored) | Pre-configured CareBridge AI assistant ID |
| `VAPI_PHONE_NUMBER_ID` | `backend/.env` (ignored) | Provisioned virtual phone ID |
| `VOICE_CALLBACK_URL` | `backend/.env` (ignored) | Cloudflare tunnel webhook endpoint URL |
| `VOICE_WEBHOOK_KEY` | `backend/.env` (ignored) | Secret authentication key for voice callbacks |
| `NEXT_PUBLIC_DEMO_PATIENT_PHONE` | `frontend/.env.local` (ignored) | Target phone number for demo (`8825816124`) |
