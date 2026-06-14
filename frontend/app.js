const api = '/api';
let jobsCache = [];
const qs = (s) => document.querySelector(s);
const qsa = (s) => [...document.querySelectorAll(s)];

async function getJson(path, options={}) {
  const res = await fetch(api + path, options);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return await res.json();
}

function showPage(id){
  qsa('.page').forEach(p=>p.classList.remove('active'));
  qsa('.nav-link').forEach(b=>b.classList.remove('active'));
  qs('#'+id).classList.add('active');
  qs(`[data-page="${id}"]`).classList.add('active');
}

function renderBars(el, rows, labelKey, valueKey){
  const max = Math.max(...rows.map(r=>Number(r[valueKey]||0)),1);
  el.innerHTML = rows.map(r=>{
    const val = Number(r[valueKey]||0); const pct = Math.max(6, Math.round((val/max)*100));
    return `<div class="grid grid-cols-[170px_1fr_48px] items-center gap-3"><span class="text-sm font-semibold text-on-surface-variant truncate" title="${r[labelKey]||'Unknown'}">${r[labelKey]||'Unknown'}</span><div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div><b class="text-right">${val}</b></div>`;
  }).join('') || '<p class="text-outline">No data found.</p>';
}

function renderTable(el, rows, cols){
  if(!rows.length){ el.innerHTML = '<tr><td>No data found.</td></tr>'; return; }
  el.innerHTML = `<thead><tr>${cols.map(c=>`<th>${c.label}</th>`).join('')}</tr></thead><tbody>` +
    rows.map(r=>`<tr>${cols.map(c=>`<td>${c.render?c.render(r):(r[c.key]??'')}</td>`).join('')}</tr>`).join('') + '</tbody>';
}

async function refreshStartupStatus(){
  try{
    const status = await getJson('/startup/status');
    const el = qs('#startupStatus');
    el.textContent = status.running ? 'Startup automation running' : (status.finished ? 'Startup automation complete' : 'Startup automation pending');
    el.className = 'pill ' + (status.running ? 'warn' : status.finished ? 'ok' : 'warn');
    if(status.last_message){
      qs('#automationLog').textContent = JSON.stringify(status,null,2);
    }
  }catch(e){}
}

async function loadAll(){
  try{
    const health = await getJson('/health');
    qs('#apiStatus').textContent = 'API Connected'; qs('#apiStatus').className = 'pill ok';
  }catch(e){ qs('#apiStatus').textContent = 'API Not Connected'; qs('#apiStatus').className = 'pill bad'; }

  const summary = await getJson('/dashboard/summary');
  qs('#totalJobs').textContent = summary.total_jobs ?? 0;
  qs('#totalCompanies').textContent = summary.total_companies ?? 0;
  qs('#remoteJobs').textContent = summary.remote_jobs ?? 0;
  qs('#nearDeadline').textContent = summary.near_deadline_jobs ?? 0;
  qs('#avgSalary').textContent = summary.avg_salary ? 'PKR '+Number(summary.avg_salary).toLocaleString() : 'N/A';

  jobsCache = await getJson('/jobs');
  renderJobs(jobsCache);
  renderBars(qs('#categoryBars'), await getJson('/analytics/categories'), 'category', 'job_count');
  renderBars(qs('#locationBars'), await getJson('/analytics/locations'), 'city', 'job_count');
  renderBars(qs('#skillBars'), await getJson('/skills/top'), 'skill', 'count');
  const deadlines = await getJson('/deadline-alerts');
  renderDeadlines(deadlines);
  if(deadlines.length){
    qs('#startupReminder').classList.remove('hidden');
    qs('#startupReminder').innerHTML = `<div class="flex items-start gap-3"><span class="material-symbols-outlined text-error">notification_important</span><div><h3 class="font-headline text-xl font-bold">Deadline Reminder</h3><p>${deadlines.length} job application deadline(s) are near. Open Deadline Alerts page to review. Email will be sent automatically only when SMTP/Gmail app password is configured in .env.</p></div></div>`;
  }
}

function renderJobs(rows){
  renderTable(qs('#jobsTable'), rows, [
    {label:'Title', key:'job_title'}, {label:'Company', key:'company_name'}, {label:'City', key:'city'},
    {label:'Category', key:'category'}, {label:'Skills', key:'skills'}, {label:'Deadline', key:'application_deadline'},
    {label:'Source', key:'source_site'}, {label:'Link', render:r=>`<a class="text-primary font-bold" href="${r.job_url}" target="_blank">Open</a>`}
  ]);
}
function renderDeadlines(rows){
  renderTable(qs('#deadlineTable'), rows, [
    {label:'Title', key:'job_title'}, {label:'Company', key:'company_name'},
    {label:'Deadline', render:r=>`<span class="pill bad">${r.application_deadline}</span>`},
    {label:'Apply Link', render:r=>`<a class="text-primary font-bold" href="${r.job_url}" target="_blank">Open</a>`}
  ]);
}

qsa('.nav-link').forEach(btn=>btn.addEventListener('click',()=>showPage(btn.dataset.page)));
qs('#jobSearch').addEventListener('input', e=>{
  const t = e.target.value.toLowerCase();
  renderJobs(jobsCache.filter(r => Object.values(r).join(' ').toLowerCase().includes(t)));
});

async function postAction(path, body){
  qs('#automationLog').textContent = 'Running...';
  try{
    const data = await getJson(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});
    qs('#automationLog').textContent = JSON.stringify(data,null,2);
    await loadAll();
  }catch(e){ qs('#automationLog').textContent = 'Error: '+e.message; }
}
qs('#runScraperBtn').onclick=()=>postAction('/scraper/run',{source:'rozee',min_records:100});
qs('#runIndeedBtn').onclick=()=>postAction('/scraper/run',{source:'indeed',min_records:100});
qs('#runEtlBtn').onclick=()=>postAction('/etl/run',{});
qs('#sendReminderBtn').onclick=async()=>{
  qs('#reminderResult').innerHTML = '<p class="text-outline">Checking reminder...</p>';
  try{
    const data = await getJson('/reminder/send',{method:'POST'});
    qs('#reminderResult').innerHTML = `<pre class="bg-surface-container rounded-xl p-4 overflow-auto max-h-80">${JSON.stringify(data,null,2)}</pre>`;
    await loadAll();
  }catch(e){ qs('#reminderResult').innerHTML = `<pre class="bg-error-container rounded-xl p-4">Error: ${e.message}</pre>`; }
};

loadAll().catch(e=>{ qs('#apiStatus').textContent='Load Error'; qs('#apiStatus').className='pill bad'; qs('#automationLog').textContent=e.message; });
refreshStartupStatus();
setInterval(refreshStartupStatus, 4000);
setInterval(loadAll, 20000);
