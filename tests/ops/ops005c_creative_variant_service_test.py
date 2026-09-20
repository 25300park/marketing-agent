from creative_variant_service import (
    CreativeVariantService,
    SUPPORTED_VARIANT_DIMENSIONS,
)

master = {
    "title": "BGC Office Leasing Guide",
    "body": (
        "BGC has multiple office clusters. "
        "Lease terms vary by building and landlord. "
        "Tenants should verify availability before signing."
    ),
    "cta": "Contact MRHOMES",
    "url": "https://rbs-homes.com/",
    "hashtags": ["BGC", "#Office", "BGC"],
}

binding = {
    "content_id": "CONTENT-OPS005C",
    "source_content_version": 9,
    "source_content_hash": "hash-v9",
}

expected_field = {
    "HOOK": "body",
    "HEADLINE": "title",
    "BODY": "body",
    "CTA": "cta",
    "HASHTAG": "hashtags",
}

for dimension in SUPPORTED_VARIANT_DIMENSIONS:
    result = CreativeVariantService.generate_variant_set(
        master,
        dimension=dimension,
        variant_count=4,
        source_binding=binding,
    )

    assert result["dimension"] == dimension
    assert result["source_binding"] == binding
    assert result["control"] == "variant-A"
    assert len(result["variants"]) == 4

    control = result["variants"][0]
    assert control["label"] == "A"
    assert control["role"] == "CONTROL"
    assert control["changed_fields"] == []

    for treatment in result["variants"][1:]:
        assert treatment["role"] == "TREATMENT"
        assert treatment["changed_fields"] == [
            expected_field[dimension]
        ]

        for field in (
            "title",
            "body",
            "cta",
            "url",
            "hashtags",
        ):
            if field != expected_field[dimension]:
                assert (
                    treatment["master_content"][field]
                    == control["master_content"][field]
                )

    governance = result["governance"]
    assert governance["provider_write_allowed"] is False
    assert governance["publication_authority"] is False
    assert governance["experiment_authority"] is False
    assert governance["auto_experiment_creation"] is False

    repeat = CreativeVariantService.generate_variant_set(
        master,
        dimension=dimension,
        variant_count=4,
        source_binding=binding,
    )

    assert (
        repeat["variant_set_hash"]
        == result["variant_set_hash"]
    )

try:
    CreativeVariantService.generate_variant_set(
        master,
        dimension="THUMBNAIL",
        variant_count=3,
        source_binding=binding,
    )
except ValueError as exc:
    assert str(exc).startswith(
        "CREATIVE_VARIANT_DIMENSION_UNSUPPORTED"
    )
else:
    raise AssertionError(
        "DEFERRED_DIMENSION_NOT_BLOCKED"
    )

for invalid_count in (1, 6):
    try:
        CreativeVariantService.generate_variant_set(
            master,
            dimension="CTA",
            variant_count=invalid_count,
            source_binding=binding,
        )
    except ValueError as exc:
        assert str(exc) == (
            "CREATIVE_VARIANT_COUNT_OUT_OF_RANGE"
        )
    else:
        raise AssertionError(
            "VARIANT_COUNT_GUARD_MISSING"
        )

print(
    "OPS005C_DIMENSION_COUNT =",
    len(SUPPORTED_VARIANT_DIMENSIONS),
)
print("OPS005C_ALL_MVP_DIMENSIONS_PASS = True")
print("OPS005C_CONTROL_A_REQUIRED_PASS = True")
print("OPS005C_SINGLE_VARIABLE_GUARD_PASS = True")
print("OPS005C_VARIANT_COUNT_GUARD_PASS = True")
print("OPS005C_HASH_DETERMINISM_PASS = True")
print("OPS005C_DEFERRED_DIMENSION_BLOCK_PASS = True")
print("OPS005C_PROVIDER_WRITE = False")
print("OPS005C_PUBLICATION_AUTHORITY = False")
print("OPS005C_EXPERIMENT_AUTHORITY = False")
print("OPS005C_SERVICE_TEST = PASS")
