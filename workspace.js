async function sendMessage() {
    const inputEl = document.getElementById('user-input');
    const text = inputEl.value.trim();
    if (!text) return;

    const streamEl = document.getElementById('chat-stream');
    streamEl.innerHTML += `
        <div class="flex gap-3 justify-end">
            <div class="bg-blue-600 text-white rounded-xl p-3 text-xs leading-relaxed max-w-lg shadow-md">
                ${text}
            </div>
        </div>
    `;
    inputEl.value = '';
    streamEl.scrollTop = streamEl.scrollHeight;

    // 백엔드 Gemini API 호출
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_id: currentAgentId, message: text })
        });
        const data = await response.json();

        const agent = agents.find(a => a.id === currentAgentId);
        streamEl.innerHTML += `
            <div class="flex gap-3">
                <div class="w-8 h-8 rounded-full bg-blue-600/20 text-blue-400 flex items-center justify-center font-bold text-xs border border-blue-500/30">${agent.id}</div>
                <div class="flex-1 bg-gray-900 border border-gray-800 rounded-xl p-3 text-xs leading-relaxed text-gray-200 shadow-md">
                    <p class="font-semibold text-blue-400 mb-1">${agent.name}</p>
                    ${data.reply.replace(/\n/g, '<br>')}
                </div>
            </div>
        `;
        streamEl.scrollTop = streamEl.scrollHeight;
    } catch (err) {
        console.error("Chat API Error:", err);
    }
}

// Phase 3-FINAL-A: LIVE Publishing Safety UI is implemented in workspace.html.
// This file intentionally contains no direct publish / force-execution command.

// Phase 4-A read-only operations helpers. No force-complete / force-QA / LIVE bypass.
async function loadPhase4aOperations(campaignId) {
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/operations`);
  return response.json();
}
async function loadPhase4aActions() {
  const response = await fetch('/api/phase4a/action-required');
  return response.json();
}

// Phase 4-B CEO operations helpers. All channel delivery remains MOCK/SIMULATED/NO_EXTERNAL_DELIVERY.
async function loadPhase4bTemplates() {
  const response = await fetch('/api/phase4b/templates');
  return response.json();
}
async function loadPhase4bActions() {
  const response = await fetch('/api/phase4b/action-required');
  return response.json();
}
async function loadPhase4bCampaignActions(campaignId) {
  const response = await fetch(`/api/phase4b/campaigns/${encodeURIComponent(campaignId)}/actions`);
  return response.json();
}
async function loadPhase4bWordpressDrafts() {
  const response = await fetch('/api/phase4a/wordpress-drafts');
  return response.json();
}
async function loadPhase4bCampaignWordpressDraft(campaignId) {
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/wordpress-draft`);
  return response.json();
}
async function publishPhase5WordpressDraft(campaignId) {
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/wordpress-publish`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  });
  return response.json();
}
async function loadPhase6aFacebookPosts(includeEmpty = false) {
  const qs = includeEmpty ? '?include_empty=true' : '';
  const response = await fetch(`/api/phase4a/facebook-posts${qs}`);
  return response.json();
}
async function publishPhase6aFacebookPost(campaignId, message = '') {
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/facebook-publish`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(message ? { message } : {}),
  });
  return response.json();
}
async function loadPhase6bInstagramPosts(includeEmpty = false) {
  const qs = includeEmpty ? '?include_empty=true' : '';
  const response = await fetch(`/api/phase4a/instagram-posts${qs}`);
  return response.json();
}
async function publishPhase6bInstagramPost(campaignId, { mediaUrl = '', caption = '' } = {}) {
  const payload = {};
  if (mediaUrl) payload.media_url = mediaUrl;
  if (caption) payload.caption = caption;
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/instagram-publish`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return response.json();
}
async function loadPhase7Schedules(campaignId = '') {
  const qs = campaignId ? `?campaign_id=${encodeURIComponent(campaignId)}` : '';
  const response = await fetch(`/api/phase4a/schedules${qs}`);
  return response.json();
}
async function schedulePhase7Publish(campaignId, { channel, scheduledAt, options = {} }) {
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/schedules`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ channel, scheduled_at: scheduledAt, options }),
  });
  return response.json();
}
async function runDuePhase7Schedules(now = null) {
  const response = await fetch('/api/phase4a/schedules/run-due', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(now ? { now } : {}),
  });
  return response.json();
}
async function loadPhase8AnalyticsOverview() {
  const response = await fetch('/api/phase4a/analytics');
  return response.json();
}
async function recordPhase8CampaignAnalytics(campaignId, metrics) {
  const response = await fetch(`/api/phase4a/campaigns/${encodeURIComponent(campaignId)}/analytics`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(metrics || {}),
  });
  return response.json();
}
async function loadPhase9AutomationRules() {
  const response = await fetch('/api/phase4a/automation/rules');
  return response.json();
}
async function runPhase9AutomationTick(now = null) {
  const response = await fetch('/api/phase4a/automation/tick', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(now ? { now } : {}),
  });
  return response.json();
}



// Phase 5-1 Marketing Intelligence: read-only/simulation UI. No live delivery.
async function loadMarketingIntelligenceOverview() {
  const target = document.getElementById('intelligence-overview');
  if (!target) return;
  try {
    const response = await fetch('/api/marketing-intelligence/metrics');
    const data = await response.json();
    const item = data.intelligence || {};
    target.textContent = `Campaigns: ${item.campaigns_with_metrics || 0} | Metric events: ${item.metric_events || 0} | SIMULATED`;
  } catch (error) {
    target.textContent = 'Marketing Intelligence unavailable';
  }
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', loadMarketingIntelligenceOverview);
else loadMarketingIntelligenceOverview();

// Phase 5-2 Campaign Performance Analytics — analysis only.
async function loadCampaignPerformanceOverview() {
  const target = document.getElementById('performance-overview');
  if (!target) return;
  try {
    const response = await fetch('/api/marketing-intelligence/performance/overview');
    const data = await response.json();
    const item = data.performance || {};
    const counts = item.classification_counts || {};
    target.textContent = `Analyzed: ${item.total_analyzed_campaigns || 0} | EXCEEDING ${counts.EXCEEDING || 0} | ON_TRACK ${counts.ON_TRACK || 0} | WATCH ${counts.WATCH || 0} | UNDERPERFORMING ${counts.UNDERPERFORMING || 0} | SIMULATED`;
  } catch (error) { target.textContent = 'Campaign Performance unavailable'; }
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', loadCampaignPerformanceOverview);
else loadCampaignPerformanceOverview();


// Phase 5-3 Channel Intelligence — analysis only, no optimization authority.
async function loadChannelIntelligenceOverview() {
  const body = document.getElementById('channel-intelligence-matrix-body');
  if (!body) return;
  const channels = ['WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK'];
  body.innerHTML = channels.map((channel) => `<tr><td>${channel}</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td><td>SIMULATED INTERNAL CHANNEL BASELINE</td><td>—</td></tr>`).join('');
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', loadChannelIntelligenceOverview);
else loadChannelIntelligenceOverview();

async function loadContentIntelligenceOverview() {
  const body=document.getElementById('content-intelligence-body'); if (!body) return;
  try {
    const res=await fetch('/api/marketing-intelligence/content/overview'); const data=await res.json(); const items=(data.overview&&data.overview.items)||[];
    body.innerHTML=items.length?items.map(x=>`<tr><td>${x.content_ref||'-'}</td><td>${x.channel||'-'}</td><td>${x.channel_contribution==null?'N/A':(x.channel_contribution*100).toFixed(1)+'%'}</td><td>${x.effectiveness_score==null?'N/A':x.effectiveness_score}</td><td>${x.classification||'-'}</td><td>${x.trend||'-'}</td><td>${x.longevity||'-'}</td><td>${x.consistency||'-'}</td><td>${x.data_quality&&x.data_quality.valid_ratio!=null?(x.data_quality.valid_ratio*100).toFixed(0)+'%':'N/A'}</td></tr>`).join(''):'<tr><td colspan="9">No simulated content intelligence yet.</td></tr>';
  } catch (_) { body.innerHTML='<tr><td colspan="9">Content intelligence unavailable.</td></tr>'; }
}
if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',loadContentIntelligenceOverview); else loadContentIntelligenceOverview();


async function loadLeadConversionIntelligenceOverview() {
  const body=document.getElementById('lead-conversion-scope-body'); if (!body) return;
  try {
    const res=await fetch('/api/marketing-intelligence/funnel/overview'); const data=await res.json(); const items=(data.overview&&data.overview.items)||[];
    body.innerHTML=items.length?items.map(x=>`<tr><td>${x.scope_type||'-'} ${x.scope_ref||''}</td><td>${x.leads==null?'N/A':x.leads}</td><td>${x.qualified_leads==null?'N/A':x.qualified_leads}</td><td>${x.appointments==null?'N/A':x.appointments}</td><td>${x.conversions==null?'N/A':x.conversions}</td><td>${x.funnel_health_score==null?'N/A':x.funnel_health_score}</td><td>${x.bottleneck_stage||x.bottleneck_state||'-'}</td><td>${x.trend||'-'}</td><td>${x.data_quality&&x.data_quality.valid_ratio!=null?(x.data_quality.valid_ratio*100).toFixed(0)+'%':'N/A'}</td></tr>`).join(''):'<tr><td colspan="9">No simulated funnel intelligence yet.</td></tr>';
  } catch (_) { body.innerHTML='<tr><td colspan="9">Lead & Conversion intelligence unavailable.</td></tr>'; }
}
if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',loadLeadConversionIntelligenceOverview); else loadLeadConversionIntelligenceOverview();
