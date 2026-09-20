from tests.ops.ops005e_creative_variant_provenance_save_binding_test import (
    FakeStore,
)
from composer_draft_service import (
    ComposerDraftService,
)


def base_provenance(store):
    return {
        "contract_version":
            "OPS005_CREATIVE_VARIANT_CONTRACT_V1",
        "variant_set_id":
            "cvs-test",
        "variant_set_hash":
            "set-hash",
        "dimension":
            "CTA",
        "experiment_mapping":
            "CTA",
        "selected_variant_id":
            "variant-B",
        "selected_variant_hash":
            "variant-hash",
        "selected_label":
            "B",
        "selected_role":
            "TREATMENT",
        "changed_fields":
            ["cta"],
        "source_binding": {
            "content_id":
                "CONTENT-OPS005E",
            "source_content_version":
                1,
            "source_content_hash":
                store.source_hash,
        },
    }


def save_with(provenance):
    store = FakeStore()
    service = ComposerDraftService(
        store
    )

    return service.save_draft(
        "CONTENT-OPS005E",
        base_version=1,
        master_content={
            "title": "Title",
            "body": "Body",
            "cta": "CTA",
            "url": "",
            "hashtags": [],
        },
        channels={
            "FACEBOOK": {
                "message": "copy",
            },
        },
        creative_variant_provenance=
            provenance,
    )


store = FakeStore()
bad_version = base_provenance(
    store
)
bad_version[
    "source_binding"
][
    "source_content_version"
] = 99

try:
    save_with(
        bad_version
    )
except ValueError as exc:
    assert str(exc) == (
        "CREATIVE_VARIANT_SOURCE_VERSION_MISMATCH"
    )
else:
    raise AssertionError(
        "SOURCE_VERSION_GUARD_MISSING"
    )

store = FakeStore()
bad_hash = base_provenance(
    store
)
bad_hash[
    "source_binding"
][
    "source_content_hash"
] = "wrong"

try:
    save_with(
        bad_hash
    )
except ValueError as exc:
    assert str(exc) == (
        "CREATIVE_VARIANT_SOURCE_HASH_MISMATCH"
    )
else:
    raise AssertionError(
        "SOURCE_HASH_GUARD_MISSING"
    )

store = FakeStore()
bad_multi = base_provenance(
    store
)
bad_multi[
    "changed_fields"
] = [
    "cta",
    "title",
]

try:
    save_with(
        bad_multi
    )
except ValueError as exc:
    assert str(exc).startswith(
        "CREATIVE_VARIANT_SINGLE_VARIABLE_GUARD_FAILED"
    )
else:
    raise AssertionError(
        "SINGLE_VARIABLE_GUARD_MISSING"
    )

store = FakeStore()
bad_control = base_provenance(
    store
)
bad_control[
    "selected_role"
] = "CONTROL"
bad_control[
    "changed_fields"
] = ["cta"]

try:
    save_with(
        bad_control
    )
except ValueError as exc:
    assert str(exc) == (
        "CREATIVE_VARIANT_CONTROL_CHANGED_FIELDS_INVALID"
    )
else:
    raise AssertionError(
        "CONTROL_GUARD_MISSING"
    )

print(
    "OPS005E_SOURCE_VERSION_GUARD_PASS = True"
)
print(
    "OPS005E_SOURCE_HASH_GUARD_PASS = True"
)
print(
    "OPS005E_SINGLE_VARIABLE_SAVE_GUARD_PASS = True"
)
print(
    "OPS005E_CONTROL_SAVE_GUARD_PASS = True"
)
print(
    "OPS005E_PROVENANCE_GUARD_TEST = PASS"
)
