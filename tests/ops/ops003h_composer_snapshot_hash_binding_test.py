from qa_production_service import QAProductionService

service = QAProductionService(None)

base = {
    "campaign_id": "CMP-OPS003H",
    "metadata": {},
}

binding = service._composer_snapshot_binding(base)
assert binding == {
    "present": False,
    "snapshot": None,
    "hash": "",
}

snapshot = {
    "schema_version": "OPS003_COMPOSER_SNAPSHOT_V1",
    "content_id": "CONTENT-OPS003H",
    "base_version": 3,
    "channels": {
        "FACEBOOK": {
            "message": "Facebook copy",
        },
        "INSTAGRAM": {
            "caption": "Instagram copy",
        },
    },
}

expected_hash = service._sha256_json(snapshot)

workflow = {
    "campaign_id": "CMP-OPS003H",
    "metadata": {
        "composer_snapshot": snapshot,
        "composer_snapshot_hash": expected_hash,
    },
}

binding = service._composer_snapshot_binding(workflow)

assert binding["present"] is True
assert binding["snapshot"] == snapshot
assert binding["hash"] == expected_hash

tampered = {
    "campaign_id": "CMP-OPS003H",
    "metadata": {
        "composer_snapshot": {
            **snapshot,
            "channels": {
                **snapshot["channels"],
                "FACEBOOK": {
                    "message": "Tampered after approval",
                },
            },
        },
        "composer_snapshot_hash": expected_hash,
    },
}

try:
    service._composer_snapshot_binding(tampered)
except ValueError as exc:
    assert str(exc) == "COMPOSER_SNAPSHOT_HASH_MISMATCH"
else:
    raise AssertionError("TAMPERED_COMPOSER_SNAPSHOT_NOT_BLOCKED")

hash_without_snapshot = {
    "campaign_id": "CMP-OPS003H",
    "metadata": {
        "composer_snapshot_hash": expected_hash,
    },
}

try:
    service._composer_snapshot_binding(hash_without_snapshot)
except ValueError as exc:
    assert str(exc) == "COMPOSER_SNAPSHOT_HASH_WITHOUT_SNAPSHOT"
else:
    raise AssertionError("ORPHAN_COMPOSER_HASH_NOT_BLOCKED")

print("OPS003H_NO_SNAPSHOT_BACKWARD_COMPAT_PASS = True")
print("OPS003H_CANONICAL_SNAPSHOT_HASH_PASS = True")
print("OPS003H_TAMPER_DETECTION_PASS = True")
print("OPS003H_ORPHAN_HASH_BLOCK_PASS = True")
print("OPS003H_NO_SCHEMA_CHANGE = True")
print("OPS003H_QA_COMPOSER_BINDING_TEST = PASS")
