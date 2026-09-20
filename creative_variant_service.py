import copy
import hashlib
import json
import re

CREATIVE_VARIANT_CONTRACT_VERSION = "OPS005_CREATIVE_VARIANT_CONTRACT_V1"
SUPPORTED_VARIANT_DIMENSIONS = ("HOOK", "HEADLINE", "BODY", "CTA", "HASHTAG")
DEFERRED_VARIANT_DIMENSIONS = ("IMAGE_PROMPT", "VIDEO_PROMPT", "THUMBNAIL")
VARIANT_LABELS = ("A", "B", "C", "D", "E")

DIMENSION_CHANGED_FIELDS = {
    "HOOK": ("body",),
    "HEADLINE": ("title",),
    "BODY": ("body",),
    "CTA": ("cta",),
    "HASHTAG": ("hashtags",),
}

DIMENSION_EXPERIMENT_MAPPING = {
    "HOOK": "CAPTION",
    "HEADLINE": "HEADLINE",
    "BODY": "CAPTION",
    "CTA": "CTA",
    "HASHTAG": "CAPTION",
}


class CreativeVariantService:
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
        return "\n".join(line for line in lines if line)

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

    @classmethod
    def _normalize_master_content(cls, value):
        if not isinstance(value, dict):
            raise ValueError("CREATIVE_VARIANT_MASTER_CONTENT_REQUIRED")

        return {
            "title": cls._clean_text(value.get("title")),
            "body": cls._clean_multiline(value.get("body")),
            "cta": cls._clean_text(value.get("cta")),
            "url": cls._clean_text(value.get("url")),
            "hashtags": cls._normalize_hashtags(value.get("hashtags")),
        }

    @classmethod
    def _normalize_source_binding(cls, value):
        if not isinstance(value, dict):
            raise ValueError("CREATIVE_VARIANT_SOURCE_BINDING_REQUIRED")

        content_id = cls._clean_text(value.get("content_id"))
        source_version = int(value.get("source_content_version") or 0)
        source_hash = cls._clean_text(value.get("source_content_hash"))

        if not content_id:
            raise ValueError("CREATIVE_VARIANT_SOURCE_CONTENT_ID_REQUIRED")
        if source_version < 1:
            raise ValueError("CREATIVE_VARIANT_SOURCE_VERSION_REQUIRED")
        if not source_hash:
            raise ValueError("CREATIVE_VARIANT_SOURCE_HASH_REQUIRED")

        return {
            "content_id": content_id,
            "source_content_version": source_version,
            "source_content_hash": source_hash,
        }

    @staticmethod
    def supported_dimensions():
        return list(SUPPORTED_VARIANT_DIMENSIONS)

    @staticmethod
    def deferred_dimensions():
        return list(DEFERRED_VARIANT_DIMENSIONS)

    @staticmethod
    def _validate_variant_count(variant_count):
        count = int(variant_count or 3)
        if count < 2 or count > 5:
            raise ValueError("CREATIVE_VARIANT_COUNT_OUT_OF_RANGE")
        return count

    @classmethod
    def _sentences(cls, value):
        text = cls._clean_multiline(value)
        if not text:
            return []
        parts = re.split(r"(?<=[.!?])\s+|\n+", text)
        return [
            cls._clean_text(part)
            for part in parts
            if cls._clean_text(part)
        ]

    @classmethod
    def _hook_body(cls, master, index):
        hooks = (
            "Looking for a clearer way to compare this opportunity?",
            "Here is the key point to know before you decide.",
            "Start with the facts that matter most.",
            "A better decision starts with verified information.",
        )
        hook = hooks[index % len(hooks)]
        body = master["body"]
        return hook if not body else hook + "\n\n" + body

    @classmethod
    def _headline_title(cls, master, index):
        title = master["title"] or "Property Update"
        templates = (
            "{title}: Key Facts",
            "What to Know About {title}",
            "{title} — Quick Guide",
            "{title}: Before You Decide",
        )
        return templates[index % len(templates)].format(title=title)

    @classmethod
    def _body_copy(cls, master, index):
        body = master["body"]
        sentences = cls._sentences(body)

        if len(sentences) <= 1:
            templates = (
                "Key point: {body}",
                "Overview: {body}",
                "What matters: {body}",
                "Summary: {body}",
            )
            return templates[index % len(templates)].format(body=body).strip()

        mode = index % 4
        if mode == 0:
            return "\n".join(f"• {sentence}" for sentence in sentences)
        if mode == 1:
            return sentences[0] + "\n\n" + " ".join(sentences[1:])
        if mode == 2:
            return "\n\n".join(sentences)
        return " ".join(sentences[:-1]) + "\n\n" + sentences[-1]

    @classmethod
    def _cta_text(cls, master, index):
        current = master["cta"] or "Contact MRHOMES"
        variants = (
            "Contact MRHOMES for current availability",
            "Ask MRHOMES for verified options",
            "Request current listings from MRHOMES",
            "Talk to MRHOMES before you decide",
        )
        candidate = variants[index % len(variants)]
        if candidate.casefold() == current.casefold():
            candidate = current + " today"
        return candidate

    @classmethod
    def _hashtag_set(cls, master, index):
        current = list(master["hashtags"])
        additions = (
            "#MRHOMES",
            "#PhilippinesRealEstate",
            "#PropertySearch",
            "#RealEstatePH",
        )
        candidate = list(current)
        addition = additions[index % len(additions)]
        existing = {item.casefold() for item in candidate}

        if addition.casefold() not in existing:
            candidate.append(addition)
        elif candidate:
            candidate = candidate[1:] + candidate[:1]
        else:
            candidate = [addition]

        return candidate

    @classmethod
    def _build_treatment_master(cls, master, dimension, index):
        variant = copy.deepcopy(master)

        if dimension == "HOOK":
            variant["body"] = cls._hook_body(master, index)
        elif dimension == "HEADLINE":
            variant["title"] = cls._headline_title(master, index)
        elif dimension == "BODY":
            variant["body"] = cls._body_copy(master, index)
        elif dimension == "CTA":
            variant["cta"] = cls._cta_text(master, index)
        elif dimension == "HASHTAG":
            variant["hashtags"] = cls._hashtag_set(master, index)
        else:
            raise ValueError(
                "CREATIVE_VARIANT_DIMENSION_UNSUPPORTED:" + dimension
            )

        return variant

    @staticmethod
    def _changed_fields(control, candidate):
        fields = ("title", "body", "cta", "url", "hashtags")
        return [
            field
            for field in fields
            if control.get(field) != candidate.get(field)
        ]

    @classmethod
    def generate_variant_set(
        cls,
        master_content,
        *,
        dimension,
        source_binding,
        variant_count=3,
    ):
        dimension = cls._clean_text(dimension).upper()

        if dimension not in SUPPORTED_VARIANT_DIMENSIONS:
            raise ValueError(
                "CREATIVE_VARIANT_DIMENSION_UNSUPPORTED:" + dimension
            )

        count = cls._validate_variant_count(variant_count)
        master = cls._normalize_master_content(master_content)
        binding = cls._normalize_source_binding(source_binding)
        changed_field = DIMENSION_CHANGED_FIELDS[dimension][0]

        control = {
            "variant_id": "variant-A",
            "label": "A",
            "role": "CONTROL",
            "changed_fields": [],
            "master_content": copy.deepcopy(master),
        }
        control["variant_hash"] = cls._stable_hash(control)

        variants = [control]

        for offset in range(1, count):
            label = VARIANT_LABELS[offset]
            candidate = cls._build_treatment_master(
                master,
                dimension,
                offset - 1,
            )
            changed = cls._changed_fields(master, candidate)

            if changed != [changed_field]:
                raise ValueError(
                    "CREATIVE_VARIANT_SINGLE_VARIABLE_GUARD_FAILED:"
                    + ",".join(changed)
                )

            payload = {
                "variant_id": f"variant-{label}",
                "label": label,
                "role": "TREATMENT",
                "changed_fields": changed,
                "master_content": candidate,
            }
            payload["variant_hash"] = cls._stable_hash(payload)
            variants.append(payload)

        base = {
            "contract_version": CREATIVE_VARIANT_CONTRACT_VERSION,
            "dimension": dimension,
            "experiment_mapping": DIMENSION_EXPERIMENT_MAPPING[dimension],
            "source_binding": binding,
            "control": "variant-A",
            "variants": variants,
            "governance": {
                "requires_qa": True,
                "requires_ceo_approval": True,
                "publisher_gate_required": True,
                "provider_write_allowed": False,
                "publication_authority": False,
                "experiment_authority": False,
                "auto_qa": False,
                "auto_ceo_approval": False,
                "auto_publisher_job": False,
                "auto_experiment_creation": False,
                "auto_experiment_approval": False,
                "auto_experiment_start": False,
                "winner_auto_deployment": False,
            },
        }

        seed = {
            "dimension": dimension,
            "source_binding": binding,
            "variant_hashes": [
                item["variant_hash"]
                for item in variants
            ],
        }

        base["variant_set_id"] = (
            "cvs-" + cls._stable_hash(seed)[:16]
        )

        base["variant_set_hash"] = cls._stable_hash(
            {
                **base,
                "variant_set_id": base["variant_set_id"],
            }
        )

        return base


class CreativeVariantWorkflowService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _metadata(workflow):
        raw = workflow.get("metadata_json")

        if isinstance(raw, dict):
            return dict(raw)

        if isinstance(raw, str):
            try:
                parsed = json.loads(raw or "{}")
            except Exception:
                parsed = {}
            return parsed if isinstance(parsed, dict) else {}

        metadata = workflow.get("metadata")
        return dict(metadata) if isinstance(metadata, dict) else {}

    def _master_content(self, workflow, content):
        metadata = self._metadata(workflow)
        composer = metadata.get("composer_snapshot")
        master = None

        if isinstance(composer, dict):
            saved_version = int(composer.get("saved_version", 0) or 0)
            master_content = composer.get("master_content")

            if (
                saved_version == int(content["content_version"])
                and isinstance(master_content, dict)
            ):
                master = dict(master_content)

        if master is None:
            master = {
                "title": workflow.get("title", ""),
                "body": content.get("content_body", ""),
                "cta": "",
                "url": "",
                "hashtags": [],
            }

        master["body"] = content.get(
            "content_body",
            master.get("body", ""),
        )

        return master

    def preview(
        self,
        content_id,
        *,
        dimension,
        variant_count=3,
        source_content_version=None,
    ):
        content_id = str(content_id or "").strip()

        if not content_id:
            raise ValueError("CONTENT_ID_REQUIRED")

        workflow = self.store.get_content_workflow(content_id)

        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

        current_version = int(
            workflow.get("current_version", 0) or 0
        )

        if current_version < 1:
            raise ValueError("CONTENT_VERSION_REQUIRED")

        if source_content_version is not None:
            requested = int(source_content_version)
            if requested != current_version:
                raise ValueError(
                    "STALE_CREATIVE_VARIANT_SOURCE_VERSION:"
                    f"requested={requested},"
                    f"current={current_version}"
                )

        content = self.store.get_content_object(
            content_id,
            current_version,
        )

        if content is None:
            raise ValueError("CONTENT_VERSION_NOT_FOUND")

        source_hash = str(
            content.get("content_hash", "") or ""
        ).strip()

        if not source_hash:
            raise ValueError("CONTENT_HASH_REQUIRED")

        master = self._master_content(workflow, content)

        result = CreativeVariantService.generate_variant_set(
            master,
            dimension=dimension,
            variant_count=variant_count,
            source_binding={
                "content_id": content_id,
                "source_content_version": current_version,
                "source_content_hash": source_hash,
            },
        )

        result["preview_only"] = True
        result["persistence_write"] = False

        metadata = self._metadata(workflow)
        repurposing = metadata.get("repurposing")

        if isinstance(repurposing, dict):
            result["repurposing_provenance"] = copy.deepcopy(
                repurposing
            )

        return result
