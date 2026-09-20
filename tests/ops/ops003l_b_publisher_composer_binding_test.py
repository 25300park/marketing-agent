from publisher_job_service import PublisherJobService

service = object.__new__(PublisherJobService)


def fake_base(
    channel,
    target_ref,
    workflow,
    content,
    assets,
):
    return {
        "adapter": "BASE",
        "target_ref": target_ref,
        "message": "Base content",
        "asset_ids": [],
    }


service._preview_payload_base = fake_base

workflow = {
    "metadata": {
        "composer_snapshot_hash": "snapshot-hash",
        "composer_snapshot": {
            "channels": {
                "FACEBOOK": {
                    "message": "Facebook override",
                    "hashtags": [
                        "#BGC",
                        "#MRHOMES",
                    ],
                },
                "INSTAGRAM": {
                    "caption": "Instagram override",
                },
            }
        },
    }
}

facebook = service._preview_payload(
    "FACEBOOK",
    "PAGE-1",
    workflow,
    {
        "content_body": "Base content"
    },
    [],
)

assert (
    facebook["message"]
    == "Facebook override"
)
assert (
    facebook["hashtags"]
    == ["#BGC", "#MRHOMES"]
)
assert (
    facebook["composer_snapshot_hash"]
    == "snapshot-hash"
)
assert (
    facebook["composer_snapshot_bound"]
    is True
)

wordpress = service._preview_payload(
    "WORDPRESS",
    "SITE-1",
    workflow,
    {
        "content_body": "Base content"
    },
    [],
)

assert wordpress == {
    "adapter": "BASE",
    "target_ref": "SITE-1",
    "message": "Base content",
    "asset_ids": [],
}

print("OPS003L_B_FACEBOOK_OVERRIDE_BINDING_PASS = True")
print("OPS003L_B_SNAPSHOT_HASH_IN_PREVIEW_PASS = True")
print("OPS003L_B_NON_COMPOSER_CHANNEL_BACKWARD_COMPAT_PASS = True")
print("OPS003L_B_PUBLISHER_BINDING_TEST = PASS")
