# -*- coding: utf-8 -*-
from __future__ import annotations

DEFAULT_TEMPLATES = (
    ('BGC_RENTAL','BGC Rental',{'goal':'Increase BGC rental inquiries','channels':['FACEBOOK','INSTAGRAM','TIKTOK'],'duration_days':14}),
    ('SALE_PROMOTION','Sale Promotion',{'goal':'Promote property sale','channels':['FACEBOOK','INSTAGRAM','WORDPRESS'],'duration_days':21}),
    ('NEW_LISTING_LAUNCH','New Listing Launch',{'goal':'Launch a new listing','channels':['FACEBOOK','INSTAGRAM','TELEGRAM','TIKTOK'],'duration_days':7}),
    ('BRAND_AWARENESS','Brand Awareness',{'goal':'Increase brand awareness','channels':['FACEBOOK','INSTAGRAM','YOUTUBE','TIKTOK'],'duration_days':30}),
    ('LEAD_GENERATION','Lead Generation',{'goal':'Generate qualified leads','channels':['FACEBOOK','INSTAGRAM','TELEGRAM'],'duration_days':14}),
    ('PROJECT_PROMOTION','Project Promotion',{'goal':'Promote a real-estate project','channels':['WORDPRESS','FACEBOOK','INSTAGRAM','YOUTUBE','TIKTOK'],'duration_days':30}),
)

class CampaignTemplateService:
    def __init__(self, ops_store): self.store=ops_store
    def seed_default_templates(self):
        out=[]
        existing={x['template_id']:x for x in self.store.list_templates()}
        for tid,title,defaults in DEFAULT_TEMPLATES:
            if tid not in existing:
                self.store.create_template(tid,title,'SYSTEM')
                v=self.store.create_template_version(tid,defaults,'SYSTEM')
                self.store.append_template_audit_event(tid,'TEMPLATE_CREATED','SYSTEM',{'template_version_id':v['template_version_id']})
            out.append(self.store.get_template(tid))
        return out
    def create_draft(self, *, title, defaults, created_by):
        import hashlib
        tid='TMP-'+hashlib.sha256(str(title).encode()).hexdigest()[:12].upper()
        t=self.store.create_template(tid,title,created_by); v=self.store.create_template_version(tid,defaults,created_by); self.store.append_template_audit_event(tid,'TEMPLATE_CREATED',created_by,{'template_version_id':v['template_version_id']}); return t
    def create_new_version(self, template_id, *, defaults, created_by):
        row=self.store.create_template_version(template_id,defaults,created_by); self.store.append_template_audit_event(template_id,'TEMPLATE_VERSION_CREATED',created_by,{'template_version_id':row['template_version_id']}); return row
    @staticmethod
    def _ceo(actor_id):
        if str(actor_id).upper()!='CEO': raise ValueError('TEMPLATE_ACTIVATION_CEO_REQUIRED')
    def activate(self, template_id, *, actor_id, note=None):
        self._ceo(actor_id); row=self.store.set_template_status(template_id,'ACTIVE',actor_id,note); self.store.append_template_audit_event(template_id,'TEMPLATE_ACTIVATED',actor_id,{'note':note or ''}); return row
    def inactivate(self, template_id, *, actor_id, note=None):
        self._ceo(actor_id); row=self.store.set_template_status(template_id,'INACTIVE',actor_id,note); self.store.append_template_audit_event(template_id,'TEMPLATE_INACTIVATED',actor_id,{'note':note or ''}); return row

    EDITABLE_DEFAULT_FIELDS={'goal','target_audience','region','product','property_type','channels','channel_plans','duration_days','key_message','messaging'}
    def update_marketing_defaults(self,template_id,*,changes,actor_id):
        self._ceo(actor_id)
        if not isinstance(changes,dict) or not changes: raise ValueError('TEMPLATE_CHANGES_REQUIRED')
        invalid=sorted(set(changes)-self.EDITABLE_DEFAULT_FIELDS)
        if invalid: raise ValueError('TEMPLATE_FIELD_NOT_EDITABLE')
        template=self.store.get_template(template_id)
        if template is None: raise ValueError('TEMPLATE_NOT_FOUND')
        with self.store._connect() as conn:
            row=conn.execute('SELECT template_version_id FROM marketing_campaign_template_versions WHERE template_id=? ORDER BY version DESC LIMIT 1',(str(template_id),)).fetchone()
        current=self.store.get_template_version(row['template_version_id']) if row else None
        defaults=dict((current or {}).get('defaults') or {})
        defaults.update(changes)
        return self.create_new_version(template_id,defaults=defaults,created_by=actor_id)
    def get_latest_active_version(self,template_id): return self.store.get_latest_active_version(template_id)
    def list_templates(self,status=None): return self.store.list_templates(status)
