# -*- coding: utf-8 -*-
"""Phase 8: Marketing Analytics (post views, reactions, clicks, traffic analysis).

Aggregates performance metrics per campaign and per channel (WORDPRESS, FACEBOOK, INSTAGRAM)
using existing CampaignOperationsStore audit events and channel publish receipts.
No DB schema changes.
"""
from __future__ import annotations

from campaign_facebook_bridge import CampaignFacebookBridge
from campaign_instagram_bridge import CampaignInstagramBridge
from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge

EVENT_ANALYTICS_RECORDED = "ANALYTICS_METRIC_RECORDED"
ALLOWED_CHANNELS = ("WORDPRESS", "FACEBOOK", "INSTAGRAM")


def _non_neg_int(value, field):
    try:
        n = int(value or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"ANALYTICS_INVALID_{field.upper()}") from exc
    if n < 0:
        raise ValueError(f"ANALYTICS_INVALID_{field.upper()}")
    return n


def _rates(views, reactions, clicks, traffic):
    return {
        "ctr": round(clicks / views, 4) if views > 0 else 0.0,
        "engagement_rate": round(reactions / views, 4) if views > 0 else 0.0,
        "conversion_rate": round(traffic / clicks, 4) if clicks > 0 else 0.0,
    }


class CampaignAnalyticsService:
    def __init__(self, base_store, ops_store):
        self.base_store = base_store
        self.ops_store = ops_store

    def _published_channel_refs(self, campaign_id):
        wp = CampaignWordPressDraftBridge(self.base_store, self.ops_store, None).publish_summary(campaign_id)
        fb = CampaignFacebookBridge(self.base_store, self.ops_store, None).facebook_summary(campaign_id)
        ig = CampaignInstagramBridge(self.base_store, self.ops_store, None).instagram_summary(campaign_id)
        return {
            "WORDPRESS": {"published": wp["state"] == "PUBLISHED", "post_id": wp.get("post_id"), "link": wp.get("link")},
            "FACEBOOK": {"published": fb["state"] == "PUBLISHED", "post_id": fb.get("post_id"), "link": fb.get("link")},
            "INSTAGRAM": {"published": ig["state"] == "PUBLISHED", "post_id": ig.get("provider_reference"), "link": ig.get("media_url")},
        }

    def record_metrics(
        self,
        campaign_id,
        *,
        channel,
        views=0,
        reactions=0,
        clicks=0,
        traffic=0,
        post_id=None,
        source="MANUAL",
        actor_id="CEO",
    ):
        if self.base_store.get_campaign(campaign_id) is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        ch = str(channel or "").strip().upper()
        if ch not in ALLOWED_CHANNELS:
            raise ValueError("ANALYTICS_CHANNEL_INVALID")
        v = _non_neg_int(views, "views")
        r = _non_neg_int(reactions, "reactions")
        c = _non_neg_int(clicks, "clicks")
        t = _non_neg_int(traffic, "traffic")

        refs = self._published_channel_refs(campaign_id)
        resolved_post_id = str(post_id or refs.get(ch, {}).get("post_id") or "").strip() or None
        payload = {
            "channel": ch,
            "post_id": resolved_post_id,
            "views": v,
            "reactions": r,
            "clicks": c,
            "traffic": t,
            "source": str(source or "MANUAL").strip().upper(),
        }
        ev = self.ops_store.append_audit_event(campaign_id, EVENT_ANALYTICS_RECORDED, "CEO", actor_id, payload)
        return {"ok": True, "event": {**payload, "audit_event_id": ev["audit_event_id"], "created_at": ev["created_at"]}}

    def campaign_analytics(self, campaign_id, *, campaign=None):
        events = [
            e for e in self.ops_store.list_audit_events(campaign_id)
            if e["event_type"] == EVENT_ANALYTICS_RECORDED
        ]
        by_channel = {
            ch: {"channel": ch, "views": 0, "reactions": 0, "clicks": 0, "traffic": 0, "events": 0}
            for ch in ALLOWED_CHANNELS
        }
        for e in events:
            p = e.get("payload") or {}
            ch = str(p.get("channel") or "").upper()
            if ch not in by_channel:
                continue
            row = by_channel[ch]
            row["views"] += int(p.get("views") or 0)
            row["reactions"] += int(p.get("reactions") or 0)
            row["clicks"] += int(p.get("clicks") or 0)
            row["traffic"] += int(p.get("traffic") or 0)
            row["events"] += 1

        refs = self._published_channel_refs(campaign_id)
        for ch, row in by_channel.items():
            row.update(_rates(row["views"], row["reactions"], row["clicks"], row["traffic"]))
            row["published"] = refs[ch]["published"]
            row["post_id"] = refs[ch]["post_id"]
            row["link"] = refs[ch]["link"]

        tv = sum(r["views"] for r in by_channel.values())
        tr = sum(r["reactions"] for r in by_channel.values())
        tc = sum(r["clicks"] for r in by_channel.values())
        tt = sum(r["traffic"] for r in by_channel.values())
        return {
            "campaign_id": str(campaign_id),
            "campaign_title": str((campaign or {}).get("title") or (campaign or {}).get("name") or ""),
            "totals": {"views": tv, "reactions": tr, "clicks": tc, "traffic": tt, **_rates(tv, tr, tc, tt)},
            "by_channel": by_channel,
            "event_count": len(events),
        }

    def overview(self, *, limit=100):
        campaigns = self.base_store.list_campaigns(limit=limit)
        by_channel = {
            ch: {"channel": ch, "views": 0, "reactions": 0, "clicks": 0, "traffic": 0}
            for ch in ALLOWED_CHANNELS
        }
        items = []
        with_analytics = 0
        for c in campaigns:
            cid = str(c.get("campaign_id") or "")
            if not cid:
                continue
            snap = self.campaign_analytics(cid, campaign=c)
            if snap["event_count"] > 0 or any(v["published"] for v in snap["by_channel"].values()):
                items.append(snap)
            if snap["event_count"] > 0:
                with_analytics += 1
            for ch in ALLOWED_CHANNELS:
                by_channel[ch]["views"] += snap["by_channel"][ch]["views"]
                by_channel[ch]["reactions"] += snap["by_channel"][ch]["reactions"]
                by_channel[ch]["clicks"] += snap["by_channel"][ch]["clicks"]
                by_channel[ch]["traffic"] += snap["by_channel"][ch]["traffic"]

        for ch, row in by_channel.items():
            row.update(_rates(row["views"], row["reactions"], row["clicks"], row["traffic"]))

        tv = sum(r["views"] for r in by_channel.values())
        tr = sum(r["reactions"] for r in by_channel.values())
        tc = sum(r["clicks"] for r in by_channel.values())
        tt = sum(r["traffic"] for r in by_channel.values())
        items.sort(key=lambda x: (x["totals"]["traffic"], x["totals"]["views"]), reverse=True)
        return {
            "total_campaigns": len(campaigns),
            "campaigns_with_analytics": with_analytics,
            "totals": {"views": tv, "reactions": tr, "clicks": tc, "traffic": tt, **_rates(tv, tr, tc, tt)},
            "by_channel": by_channel,
            "campaigns": items,
        }
