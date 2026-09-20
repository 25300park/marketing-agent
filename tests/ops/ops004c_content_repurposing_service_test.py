from content_repurposing_service import (
    ContentRepurposingService,
    SUPPORTED_REPURPOSE_MODES,
)

master = {
    "title":
        "BGC Office Leasing Guide",
    "body": (
        "BGC has multiple office clusters. "
        "Lease terms vary by building and landlord. "
        "Tenants should verify availability before signing. "
        "MRHOMES can coordinate current listings."
    ),
    "cta":
        "Contact MRHOMES",
    "url":
        "https://rbs-homes.com/",
    "hashtags":
        ["BGC", "#Office", "BGC"],
}

binding = {
    "content_id":
        "CONTENT-OPS004C",
    "source_content_version":
        7,
    "source_content_hash":
        "hash-v7",
}

results = {}

for mode in SUPPORTED_REPURPOSE_MODES:
    result = (
        ContentRepurposingService
        .repurpose(
            master,
            mode,
            binding,
        )
    )

    results[mode] = result

    assert (
        result["mode"]
        == mode
    )

    assert (
        result[
            "source_binding"
        ]
        == binding
    )

    assert (
        result["cta"]
        == "Contact MRHOMES"
    )

    assert (
        result["url"]
        == "https://rbs-homes.com/"
    )

    assert (
        result["hashtags"]
        == [
            "#BGC",
            "#Office",
        ]
    )

    assert (
        len(
            result[
                "repurpose_hash"
            ]
        )
        == 64
    )

    assert (
        result[
            "governance"
        ][
            "publication_authority"
        ]
        is False
    )

    assert (
        result[
            "governance"
        ][
            "provider_write_allowed"
        ]
        is False
    )

assert (
    results[
        "SHORT_FORM"
    ]["body"]
)

assert (
    "1/4"
    in results[
        "THREAD"
    ]["body"]
)

assert (
    "[Scene 1]"
    in results[
        "VIDEO_SCRIPT"
    ]["body"]
)

assert (
    results[
        "SUMMARY"
    ]["body"].count(
        "."
    )
    <= 3
)

repeat = (
    ContentRepurposingService
    .repurpose(
        master,
        "SUMMARY",
        binding,
    )
)

assert (
    repeat[
        "repurpose_hash"
    ]
    == results[
        "SUMMARY"
    ][
        "repurpose_hash"
    ]
)

try:
    ContentRepurposingService.repurpose(
        master,
        "CAROUSEL",
        binding,
    )
except ValueError as exc:
    assert str(exc).startswith(
        "REPURPOSING_MODE_UNSUPPORTED"
    )
else:
    raise AssertionError(
        "DEFERRED_MODE_NOT_BLOCKED"
    )

print(
    "OPS004C_MODE_COUNT =",
    len(
        SUPPORTED_REPURPOSE_MODES
    ),
)
print(
    "OPS004C_ALL_MVP_MODES_PASS = True"
)
print(
    "OPS004C_SOURCE_BINDING_PASS = True"
)
print(
    "OPS004C_HASH_DETERMINISM_PASS = True"
)
print(
    "OPS004C_DEFERRED_MODE_BLOCK_PASS = True"
)
print(
    "OPS004C_PROVIDER_WRITE = False"
)
print(
    "OPS004C_PUBLICATION_AUTHORITY = False"
)
print(
    "OPS004C_SERVICE_TEST = PASS"
)
