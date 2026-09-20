from composer_draft_service import (
    ComposerDraftService,
)
from tests.ops.ops004e_repurposing_provenance_save_binding_test import (
    FakeStore,
)

channels = {
    "FACEBOOK": {
        "message": "copy"
    }
}

master = {
    "title": "title",
    "body": "body",
    "cta": "",
    "url": "",
    "hashtags": [],
}

store = FakeStore()
service = ComposerDraftService(
    store
)

base = {
    "contract_version":
        "OPS004_REPURPOSING_CONTRACT_V1",
    "mode":
        "SUMMARY",
    "repurpose_hash":
        "hash",
    "source_binding": {
        "content_id":
            "CONTENT-OPS004E",
        "source_content_version":
            1,
        "source_content_hash":
            store.source_hash,
    },
}

bad_version = {
    **base,
    "source_binding": {
        **base[
            "source_binding"
        ],
        "source_content_version":
            99,
    },
}

try:
    service.save_draft(
        "CONTENT-OPS004E",
        base_version=1,
        master_content=master,
        channels=channels,
        repurposing_provenance=
            bad_version,
    )
except ValueError as exc:
    assert str(exc) == (
        "REPURPOSING_SOURCE_VERSION_MISMATCH"
    )
else:
    raise AssertionError(
        "REPURPOSING_SOURCE_VERSION_GUARD_MISSING"
    )

bad_hash = {
    **base,
    "source_binding": {
        **base[
            "source_binding"
        ],
        "source_content_hash":
            "wrong-hash",
    },
}

try:
    service.save_draft(
        "CONTENT-OPS004E",
        base_version=1,
        master_content=master,
        channels=channels,
        repurposing_provenance=
            bad_hash,
    )
except ValueError as exc:
    assert str(exc) == (
        "REPURPOSING_SOURCE_HASH_MISMATCH"
    )
else:
    raise AssertionError(
        "REPURPOSING_SOURCE_HASH_GUARD_MISSING"
    )

print(
    "OPS004E_SOURCE_VERSION_GUARD_PASS = True"
)
print(
    "OPS004E_SOURCE_HASH_GUARD_PASS = True"
)
print(
    "OPS004E_PROVENANCE_GUARD_TEST = PASS"
)
