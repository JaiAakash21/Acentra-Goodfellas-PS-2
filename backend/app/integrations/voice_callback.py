"""
Voice Callback & Telephony Integration.
Maintained by Member 4.
Handles initiating automated check-ins and processing inbound voice callback webhooks.

Real provider: Vapi (https://api.vapi.ai)
Outbound calls are delegated to VoiceCallService.trigger_readiness_call().
"""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class VoiceCallbackService:
    """
    Service client for triggering automated follow-up voice calls
    and dispatching callbacks to clinical coordinators if escalations are flagged.

    Outbound call execution is handled by VoiceCallService (backend/app/services/voice_call_service.py),
    which makes real HTTP requests to the Vapi provider API.
    This class is preserved as the integration boundary used by Member 1 orchestration.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def initiate_followup_call(
        self,
        case_id: str,
        patient_phone: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Initiates a real outbound CareBridge AI voice follow-up call via Vapi.

        Delegates to VoiceCallService.trigger_readiness_call(), which:
          - Validates the task is active
          - Constructs the Vapi payload with assistant overrides and context
          - POSTs to https://api.vapi.ai/call/phone
          - Returns the real provider call ID (never a mock ID in live mode)
          - Records audit + Firestore execution events

        Raises HTTPException on provider rejection (e.g. 400, 401, 502).
        Never silently falls back to mock call IDs in live mode.
        """
        from backend.app.services.voice_call_service import VoiceCallService

        task_id = context.get("task_id") or case_id
        phone_override = patient_phone or context.get("patient_phone")

        logger.info(
            f"[VoiceCallbackService] Delegating real outbound call: "
            f"case={case_id} task={task_id} phone={phone_override}"
        )

        result = VoiceCallService.trigger_readiness_call(
            task_id=task_id,
            phone_override=phone_override,
            dry_run=False,  # LIVE MODE: never mock
            current_user=None,
        )

        # result contains real provider call ID from Vapi response
        return {
            "call_id": result["call_id"],
            "status": result["status"],
            "case_id": case_id,
            "provider": "vapi",
            "phone": result["phone"],
        }

    def process_incoming_callback(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process webhook payload from voice service."""
        logger.info(
            f"[VoiceCallbackService] Processing voice callback: {payload.get('call_id')}"
        )
        return {
            "processed": True,
            "escalation_required": payload.get("needs_coordinator_escalation", False),
        }


voice_service = VoiceCallbackService()
