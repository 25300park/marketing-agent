import hashlib
import json
import re


REPURPOSING_CONTRACT_VERSION = "OPS004_REPURPOSING_CONTRACT_V1"

SUPPORTED_REPURPOSE_MODES = (
    "SHORT_FORM",
    "LONG_FORM",
    "SOCIAL_CAPTION",
    "THREAD",
    "VIDEO_SCRIPT",
    "SUMMARY",
)

MODE_MAX_LENGTH = {
    "SHORT_FORM": 900,
    "LONG_FORM": 5000,
    "SOCIAL_CAPTION": 2200,
    "THREAD": 2500,
    "VIDEO_SCRIPT": 2500,
    "SUMMARY": 1200,
}


class ContentRepurposingService:
    def __init__(self, store=None):
        self.store = store

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @classmethod
    def _stable_hash(cls, value):
        return hashlib.sha256(
            cls._canonical_json(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _clean_text(value):
        return str(value or "").strip()

    @classmethod
    def _clean_multiline(cls, value):
        lines = [
            cls._clean_text(line)
            for line in str(value or "").splitlines()
        ]
        return "\n".join(
            line
            for line in lines
            if line
        )

    @classmethod
    def _normalize_hashtags(cls, value):
        if value is None:
            return []

        if isinstance(value, str):
            raw = re.split(r"[\s,]+", value)
        elif isinstance(value, (list, tuple, set)):
            raw = list(value)
        else:
            raw = [value]

        output = []
        seen = set()

        for item in raw:
            token = cls._clean_text(item)
            if not token:
                continue

            if not token.startswith("#"):
                token = "#" + token.lstrip("#")

            key = token.casefold()
            if key in seen:
                continue

            seen.add(key)
            output.append(token)

        return output

    @staticmethod
    def _truncate(value, limit):
        text = str(value or "").strip()

        if len(text) <= limit:
            return text

        if limit <= 1:
            return text[:limit]

        candidate = text[: limit - 1].rstrip()

        # Prefer a natural boundary when one exists near the end.
        for marker in ("\n", ". ", "! ", "? ", " "):
            idx = candidate.rfind(marker)
            if idx >= int(limit * 0.65):
                candidate = candidate[: idx + (1 if marker != " " else 0)].rstrip()
                break

        return candidate + "…"

    @classmethod
    def _sentences(cls, value):
        text = cls._clean_multiline(value)
        if not text:
            return []

        parts = re.split(
            r"(?<=[.!?])\s+|\n+",
            text,
        )

        return [
            cls._clean_text(part)
            for part in parts
            if cls._clean_text(part)
        ]

    @classmethod
    def _normalize_master_content(cls, value):
        if not isinstance(value, dict):
            raise ValueError(
                "REPURPOSING_MASTER_CONTENT_REQUIRED"
            )

        return {
            "title": cls._clean_text(
                value.get("title")
            ),
            "body": cls._clean_multiline(
                value.get("body")
            ),
            "cta": cls._clean_text(
                value.get("cta")
            ),
            "url": cls._clean_text(
                value.get("url")
            ),
            "hashtags": cls._normalize_hashtags(
                value.get("hashtags")
            ),
        }

    @classmethod
    def _normalize_source_binding(cls, value):
        if not isinstance(value, dict):
            raise ValueError(
                "REPURPOSING_SOURCE_BINDING_REQUIRED"
            )

        content_id = cls._clean_text(
            value.get("content_id")
        )
        source_version = int(
            value.get("source_content_version")
            or 0
        )
        source_hash = cls._clean_text(
            value.get("source_content_hash")
        )

        if not content_id:
            raise ValueError(
                "REPURPOSING_SOURCE_CONTENT_ID_REQUIRED"
            )

        if source_version < 1:
            raise ValueError(
                "REPURPOSING_SOURCE_VERSION_REQUIRED"
            )

        if not source_hash:
            raise ValueError(
                "REPURPOSING_SOURCE_HASH_REQUIRED"
            )

        return {
            "content_id": content_id,
            "source_content_version":
                source_version,
            "source_content_hash":
                source_hash,
        }

    @staticmethod
    def supported_modes():
        return list(
            SUPPORTED_REPURPOSE_MODES
        )

    @classmethod
    def _short_form(cls, master):
        return cls._truncate(
            master["body"],
            MODE_MAX_LENGTH["SHORT_FORM"],
        )

    @classmethod
    def _long_form(cls, master):
        # Deterministic/no-provider MVP: preserve source facts and
        # normalize paragraph structure without inventing material.
        body = cls._clean_multiline(
            master["body"]
        )
        return cls._truncate(
            body,
            MODE_MAX_LENGTH["LONG_FORM"],
        )

    @classmethod
    def _social_caption(cls, master):
        return cls._truncate(
            master["body"],
            MODE_MAX_LENGTH[
                "SOCIAL_CAPTION"
            ],
        )

    @classmethod
    def _thread(cls, master):
        sentences = cls._sentences(
            master["body"]
        )

        if not sentences:
            return ""

        numbered = "\n\n".join(
            f"{index + 1}/{len(sentences)} {sentence}"
            for index, sentence
            in enumerate(sentences)
        )

        return cls._truncate(
            numbered,
            MODE_MAX_LENGTH["THREAD"],
        )

    @classmethod
    def _video_script(cls, master):
        sentences = cls._sentences(
            master["body"]
        )

        if not sentences:
            return ""

        script = "\n".join(
            f"[Scene {index + 1}] {sentence}"
            for index, sentence
            in enumerate(sentences)
        )

        return cls._truncate(
            script,
            MODE_MAX_LENGTH[
                "VIDEO_SCRIPT"
            ],
        )

    @classmethod
    def _summary(cls, master):
        sentences = cls._sentences(
            master["body"]
        )

        summary = " ".join(
            sentences[:3]
        )

        if not summary:
            summary = master["body"]

        return cls._truncate(
            summary,
            MODE_MAX_LENGTH["SUMMARY"],
        )

    @classmethod
    def _repurpose_body(
        cls,
        master,
        mode,
    ):
        builders = {
            "SHORT_FORM":
                cls._short_form,
            "LONG_FORM":
                cls._long_form,
            "SOCIAL_CAPTION":
                cls._social_caption,
            "THREAD":
                cls._thread,
            "VIDEO_SCRIPT":
                cls._video_script,
            "SUMMARY":
                cls._summary,
        }

        return builders[mode](master)

    @classmethod
    def repurpose(
        cls,
        master_content,
        mode,
        source_binding,
    ):
        mode = cls._clean_text(
            mode
        ).upper()

        if (
            mode
            not in SUPPORTED_REPURPOSE_MODES
        ):
            raise ValueError(
                "REPURPOSING_MODE_UNSUPPORTED:"
                + mode
            )

        master = cls._normalize_master_content(
            master_content
        )
        binding = cls._normalize_source_binding(
            source_binding
        )

        output = {
            "contract_version":
                REPURPOSING_CONTRACT_VERSION,
            "mode":
                mode,
            "title":
                master["title"],
            "body":
                cls._repurpose_body(
                    master,
                    mode,
                ),
            "cta":
                master["cta"],
            "url":
                master["url"],
            "hashtags":
                list(master["hashtags"]),
            "source_binding":
                binding,
            "governance": {
                "requires_qa": True,
                "requires_ceo_approval":
                    True,
                "publisher_gate_required":
                    True,
                "publication_authority":
                    False,
                "provider_write_allowed":
                    False,
                "auto_qa":
                    False,
                "auto_ceo_approval":
                    False,
                "auto_publisher_job":
                    False,
            },
        }

        output["repurpose_hash"] = (
            cls._stable_hash({
                "contract_version":
                    output[
                        "contract_version"
                    ],
                "mode":
                    output["mode"],
                "title":
                    output["title"],
                "body":
                    output["body"],
                "cta":
                    output["cta"],
                "url":
                    output["url"],
                "hashtags":
                    output["hashtags"],
                "source_binding":
                    output[
                        "source_binding"
                    ],
            })
        )

        return output


class ContentRepurposingWorkflowService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _metadata(workflow):
        metadata = (
            workflow.get("metadata")
            or {}
        )

        return (
            metadata
            if isinstance(
                metadata,
                dict,
            )
            else {}
        )

    def _master_content(
        self,
        workflow,
        content,
    ):
        metadata = self._metadata(
            workflow
        )

        composer = metadata.get(
            "composer_snapshot"
        )

        master = None

        if isinstance(
            composer,
            dict,
        ):
            saved_version = int(
                composer.get(
                    "saved_version",
                    0,
                )
                or 0
            )

            if (
                saved_version
                == int(
                    content[
                        "content_version"
                    ]
                )
                and isinstance(
                    composer.get(
                        "master_content"
                    ),
                    dict,
                )
            ):
                master = dict(
                    composer[
                        "master_content"
                    ]
                )

        if master is None:
            master = {
                "title":
                    workflow.get(
                        "title",
                        "",
                    ),
                "body":
                    content.get(
                        "content_body",
                        "",
                    ),
                "cta":
                    "",
                "url":
                    "",
                "hashtags":
                    [],
            }

        master["body"] = content.get(
            "content_body",
            master.get(
                "body",
                "",
            ),
        )

        return master

    def preview(
        self,
        content_id,
        *,
        mode,
        source_content_version=None,
    ):
        content_id = str(
            content_id
            or ""
        ).strip()

        if not content_id:
            raise ValueError(
                "CONTENT_ID_REQUIRED"
            )

        workflow = (
            self.store
            .get_content_workflow(
                content_id
            )
        )

        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        current_version = int(
            workflow.get(
                "current_version",
                0,
            )
            or 0
        )

        if current_version < 1:
            raise ValueError(
                "CONTENT_VERSION_REQUIRED"
            )

        if (
            source_content_version
            is not None
        ):
            requested = int(
                source_content_version
            )

            if (
                requested
                != current_version
            ):
                raise ValueError(
                    "STALE_REPURPOSING_SOURCE_VERSION:"
                    f"requested={requested},"
                    f"current={current_version}"
                )

        content = (
            self.store
            .get_content_object(
                content_id,
                current_version,
            )
        )

        if content is None:
            raise ValueError(
                "CONTENT_VERSION_NOT_FOUND"
            )

        source_hash = str(
            content.get(
                "content_hash",
                "",
            )
            or ""
        ).strip()

        if not source_hash:
            raise ValueError(
                "CONTENT_HASH_REQUIRED"
            )

        master = self._master_content(
            workflow,
            content,
        )

        result = (
            ContentRepurposingService
            .repurpose(
                master,
                mode,
                {
                    "content_id":
                        content_id,
                    "source_content_version":
                        current_version,
                    "source_content_hash":
                        source_hash,
                },
            )
        )

        result["preview_only"] = True
        result["persistence_write"] = False

        return result
