# -*- coding: utf-8 -*-
from __future__ import annotations
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ=ZoneInfo('Asia/Manila')
class CampaignScheduleService:
    @staticmethod
    def _dt(value):
        d=datetime.fromisoformat(str(value))
        if d.tzinfo is None: d=d.replace(tzinfo=TZ)
        return d.astimezone(TZ)
    @staticmethod
    def _window_times(day, windows):
        vals=[]
        for w in windows:
            h,m=map(int,str(w[0]).split(':')); vals.append(day.replace(hour=h,minute=m,second=0,microsecond=0))
        return vals
    def build_schedule(self,*,campaign,channel_plans):
        start=self._dt(campaign['start_at']); end=self._dt(campaign['due_at']); out=[]
        for plan in sorted(channel_plans,key=lambda x:x['channel']):
            per_week=max(0,int((plan.get('frequency') or {}).get('per_week',0)))
            if per_week<=0: continue
            windows=plan.get('windows') or [['09:00','18:00']]
            total_days=max(1,(end.date()-start.date()).days+1)
            total=max(1,(total_days*per_week)//7)
            if total_days>=14 and per_week>0: total=(total_days//7)*per_week
            for i in range(total):
                offset=min(total_days-1, int(i*total_days/total))
                day=(start+timedelta(days=offset))
                candidates=[x for x in self._window_times(day,windows) if x>=start and x<=end]
                if not candidates:
                    for delta in range(total_days):
                        d=start+timedelta(days=min(total_days-1,offset+delta))
                        candidates=[x for x in self._window_times(d,windows) if x>=start and x<=end]
                        if candidates: break
                if not candidates: raise ValueError('SCHEDULE_WINDOW_UNAVAILABLE')
                chosen=candidates[0]
                out.append({'campaign_id':campaign.get('campaign_id'),'channel':plan['channel'],'scheduled_at':chosen.isoformat(),'window':windows[0],'timezone':'Asia/Manila'})
        out.sort(key=lambda x:(x['scheduled_at'],x['channel']))
        return out

    def shift_to_approved_window(self, *, scheduled_at, shift_seconds, windows, due_at):
        dt=self._dt(scheduled_at)+timedelta(seconds=int(shift_seconds))
        due=self._dt(due_at)
        normalized=[]
        for w in windows or [['09:00','18:00']]:
            sh,sm=map(int,str(w[0]).split(':')); eh,em=map(int,str(w[1]).split(':'))
            normalized.append((sh,sm,eh,em))
        for day_offset in range(0, 370):
            day=dt+timedelta(days=day_offset)
            for sh,sm,eh,em in normalized:
                start=day.replace(hour=sh,minute=sm,second=0,microsecond=0)
                end=day.replace(hour=eh,minute=em,second=0,microsecond=0)
                candidate=dt if day_offset==0 and start<=dt<=end else start
                if candidate < dt: continue
                if candidate <= due: return candidate.isoformat()
        raise ValueError('SCHEDULE_WINDOW_UNAVAILABLE')
    def reschedule_within_constraints(self,*,campaign,schedules,now=None):
        end=self._dt(campaign['due_at']); shifted=[]
        current=self._dt(now or datetime.now(TZ).isoformat())
        for item in schedules:
            dt=self._dt(item['scheduled_at'])
            if dt<current:
                dt=current
            if dt>end: return {'ok':False,'schedules':shifted,'reason':'CAMPAIGN_END_RISK'}
            n=dict(item); n['scheduled_at']=dt.isoformat(); shifted.append(n)
        return {'ok':True,'schedules':shifted}
