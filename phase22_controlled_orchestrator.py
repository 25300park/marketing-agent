from phase22_preflight_reservation import preflight_delivery, reserve_delivery_slot


class ControlledDeliveryOrchestrator:
    def __init__(self, adapters: dict, credential_boundary, reservation_store):
        self.adapters = dict(adapters or {})
        self.credential_boundary = credential_boundary
        self.reservation_store = reservation_store

    def execute(self, window: dict, delivery: dict, existing_idempotency=None) -> dict:
        delivery = dict(delivery or {})
        window = dict(window or {})

        adapter = self.adapters.get(
            (delivery.get("provider"), delivery.get("channel"))
        )
        if adapter is None:
            return {
                "status": "PREFLIGHT_BLOCKED",
                "reason": "PROVIDER_CHANNEL_NOT_REGISTERED",
                "execution_authority": "NONE",
            }

        preflight = preflight_delivery(
            window=window,
            delivery=delivery,
            existing_idempotency=existing_idempotency,
        )

        if not preflight["ready"]:
            if preflight["reason"] == "IDEMPOTENT_SUCCESS_EXISTS":
                return {
                    "status": "SUCCEEDED",
                    "reason": "IDEMPOTENT_SUCCESS_REUSED",
                    "provider_reference": preflight.get("provider_reference"),
                    "execution_authority": "NONE",
                }

            return {
                "status": "PREFLIGHT_BLOCKED",
                "reason": preflight["reason"],
                "execution_authority": "NONE",
            }

        scope_result = self.credential_boundary.validate_scope(
            delivery.get("credential_ref"),
            delivery,
        )
        if not scope_result.get("allowed"):
            return {
                "status": "PREFLIGHT_BLOCKED",
                "reason": scope_result.get(
                    "reason",
                    "CREDENTIAL_SCOPE_NOT_ALLOWED",
                ),
                "execution_authority": "NONE",
            }

        reservation = reserve_delivery_slot(
            self.reservation_store,
            window,
            delivery,
        )
        if not reservation.get("reserved"):
            return {
                "status": "PREFLIGHT_BLOCKED",
                "reason": reservation.get("reason", "RESERVATION_FAILED"),
                "execution_authority": "NONE",
            }

        prepared = adapter.prepare_delivery(delivery)
        secret = self.credential_boundary.resolve(delivery.get("credential_ref"))
        result = dict(adapter.execute_delivery(prepared, secret) or {})
        result.setdefault("execution_authority", "NONE")

        if result.get("status") == "UNKNOWN_EXTERNAL_OUTCOME":
            result["requires_reconciliation"] = True
            result["blind_repost_allowed"] = False

        return result
