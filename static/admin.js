// Pharmadesk super admin panel: pharmacies, plans, subscription payments and platform settings.
const paths = {
  logo:'<path d="M9 4h6v5h5v6h-5v5H9v-5H4V9h5z"/>',
  dashboard:'<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  store:'<path d="M4 10v10h16V10M3 10l2-6h14l2 6M3 10a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M10 20v-5h4v5"/>',
  wallet:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M16 10h5v4h-5a2 2 0 0 1 0-4Z"/>',
  stack:'<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  settings:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', search:'<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 5 5"/>',
  close:'<path d="m6 6 12 12M18 6 6 18"/>', menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
  edit:'<path d="m4 16-1 5 5-1L20 8l-4-4L4 16ZM13 7l4 4"/>', chevron:'<path d="m9 18 6-6-6-6"/>',
  alert:'<path d="M10.3 4.2 2.8 17a1.4 1.4 0 0 0 1.2 2h16a1.4 1.4 0 0 0 1.2-2L13.7 4.2a2 2 0 0 0-3.4 0ZM12 9v4m0 3h.01"/>',
  trend:'<path d="m3 17 6-6 4 4 7-8m-6 0h6v6"/>', check:'<path d="m5 12 4 4L19 6"/>',
  logout:'<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4m7 14 5-5-5-5m5 5H9"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon:'<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/>',
  receipt:'<path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3Zm3 5h6m-6 4h6"/>',
  print:'<path d="M6 9V3h12v6M6 17H3v-7h18v7h-3M6 14h12v7H6z"/>'
};
const icon = (name,size=20) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]||''}</svg>`;
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const local = new Intl.NumberFormat('en-PK',{maximumFractionDigits:2});
const rs = paisa => 'Rs ' + local.format((paisa||0)/100);
const toPaisa = value => Math.round(Number(String(value).replace(/,/g,''))*100);
const day = (value,options={day:'numeric',month:'short',year:'numeric'}) => value?new Date(value.slice(0,10)+'T12:00:00Z').toLocaleDateString('en-PK',{...options,timeZone:'UTC'}):'—';
const stamp = value => {
  if (!value) return '—';
  const iso = value.replace(' ','T');
  return new Date(/([+-]\d\d:\d\d|Z)$/.test(iso)?iso:iso+'Z').toLocaleString('en-PK',{day:'numeric',month:'short',year:'numeric',hour:'numeric',minute:'2-digit'});
};
const field = (name,label,value='',options='') => `<label>${label}<input name="${name}" value="${esc(value)}" ${options}></label>`;
const area = (name,label,value='',options='') => `<label>${label}<textarea name="${name}" ${options}>${esc(value)}</textarea></label>`;
const select = (name,label,choices,value='',options='') => `<label>${label}<select name="${name}" ${options}>${choices.map(([key,text])=>`<option value="${esc(key)}" ${String(key)===String(value??'')?'selected':''}>${esc(text)}</option>`).join('')}</select></label>`;
const btn = (label,img,attrs='',style='') => `<button type="button" class="btn ${style}" ${attrs}>${img?icon(img,16):''}${label}</button>`;
const act = (name,id) => `data-action="${name}"${id==null?'':` data-id="${id}"`}`;
const badge = subscription => `<span class="badge ${subscription.state}"><i></i>${esc(subscription.label)}</span>`;
const main = document.querySelector('#main');
const dialog = document.querySelector('#dialog');
let data, page = 'overview', detail, detailId, busy = false, toastTimer, pharmacyFilter = 'all', pharmacyQuery = '', paymentQuery = '';
let invoiceFilter = 'unpaid', invoiceQuery = '';

const pages = [['overview','Overview','dashboard'],['pharmacies','Pharmacies','store'],['invoices','Invoices','receipt'],['payments','Payments','wallet'],
               ['plans','Plans','stack'],['activity','Activity','clock'],['settings','Settings','settings']];
const stateTabs = [['all','All'],['trial','Trial'],['active','Active'],['grace','Payment due'],['expired','Expired'],['suspended','Suspended']];

// ------------------------------------------------------------ theme
const currentTheme = () => document.documentElement.dataset.theme==='dark'?'dark':'light';
const themeButton = () => {
  const dark=currentTheme()==='dark';
  return `<button type="button" class="icon-btn theme-toggle" data-action="theme" aria-label="${dark?'Switch to light theme':'Switch to dark theme'}" title="${dark?'Light theme':'Dark theme'}">${icon(dark?'sun':'moon',18)}</button>`;
};
function toggleTheme() {
  const next=currentTheme()==='dark'?'light':'dark';
  document.documentElement.dataset.theme=next;
  try { localStorage.setItem('pharmadesk-theme',next); } catch {}
  document.querySelectorAll('.theme-toggle').forEach(button=>{button.outerHTML=themeButton();});
}

// ------------------------------------------------------------ requests
async function get(path) {
  const response = await fetch('/api/platform/'+path);
  const result = await response.json();
  if (response.status===401) { await boot(); throw Object.assign(new Error(result.error),{status:401,quiet:true}); }
  if (!response.ok) throw Object.assign(new Error(result.error||'Something went wrong.'),{status:response.status});
  return result;
}
async function post(path,payload={}) {
  const response = await fetch('/api/platform/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const result = await response.json().catch(()=>({}));
  if (!response.ok) throw Object.assign(new Error(result.error||'Something went wrong.'),{status:response.status});
  return result;
}
function toast(message) {
  const slot=document.querySelector('#toast');
  slot.textContent=message; slot.classList.add('visible');
  clearTimeout(toastTimer); toastTimer=setTimeout(()=>slot.classList.remove('visible'),4200);
}

// ------------------------------------------------------------ sign in
async function boot() {
  const session = await fetch('/api/platform/session').then(r=>r.json());
  if (session.admin) { await load(); return; }
  renderSignIn(session.setup_required,session.setup_code_required);
}

function renderSignIn(setup, codeRequired) {
  data=undefined;
  document.body.classList.add('signed-out');
  document.querySelector('#sidebar').replaceChildren();
  document.querySelector('#topbar').replaceChildren();
  main.innerHTML = `<section class="auth-card panel">
    <div class="auth-brand"><span class="brand-mark">${icon('logo',23)}</span><strong>Pharmadesk super admin</strong>${themeButton()}</div>
    <h1>${setup?'Create the super admin account':'Sign in'}</h1>
    <p>${setup?'This account manages every pharmacy, plan and payment.':'For the Pharmadesk owner only. Pharmacy staff sign in on the main page.'}</p>
    <form class="auth-form">
      ${setup?field('name','Full name','','required maxlength="80" autocomplete="name"'):''}
      ${field('username','Username','','required minlength="3" maxlength="32" autocomplete="username" autocapitalize="none" spellcheck="false"')}
      ${field('password','Password','','required maxlength="128" type="password" '+(setup?'minlength="10" autocomplete="new-password"':'autocomplete="current-password"'))}
      ${setup?'<small>Use at least 10 characters.</small>':''}
      ${setup&&codeRequired?field('setup_code','Setup code','','required maxlength="100" autocomplete="off" spellcheck="false"'):''}
      ${setup&&!codeRequired?'<p class="form-error">Set PHARMACY_SETUP_CODE on the server first.</p>':''}
      <p class="form-error" role="alert"></p>
      <button type="submit" class="btn primary">${setup?'Create account':'Sign in'}</button>
    </form>
  </section>`;
  const authForm=main.querySelector('form');
  (authForm.elements.name||authForm.elements.username).focus();
  authForm.addEventListener('submit',async event=>{
    event.preventDefault();
    const form=event.currentTarget, error=form.querySelector('[role="alert"]'), button=form.querySelector('[type="submit"]');
    error.textContent=''; button.disabled=true;
    try { await post(setup?'setup':'login',Object.fromEntries(new FormData(form))); await load(); }
    catch (problem) { error.textContent=problem.message; }
    finally { button.disabled=false; }
  });
}

async function signOut() {
  await post('logout').catch(()=>{});
  await boot();
}

// ------------------------------------------------------------ shell
async function load() {
  data = await get('overview');
  document.body.classList.remove('signed-out');
  await route();
}

async function route() {
  const [name,id] = location.hash.slice(1).split('/');
  page = pages.some(([key])=>key===name)||name==='pharmacy' ? name : 'overview';
  if (page==='pharmacy') {
    detailId = Number(id);
    try { detail = await get('tenant?id='+detailId); }
    catch (problem) { if (problem.quiet) return; toast(problem.message); location.hash='pharmacies'; return; }
  }
  render();
}

function render() {
  const current = page==='pharmacy'?'pharmacies':page;
  const initials = data.admin.name.split(/\s+/).filter(w=>/[a-z0-9]/i.test(w[0])).slice(0,2).map(w=>w[0]).join('').toUpperCase();
  const due = data.tenants.filter(t=>['grace','expired'].includes(t.subscription.state)).length;
  document.querySelector('#sidebar').innerHTML = `<a class="brand" href="#overview"><span class="brand-mark">${icon('logo',23)}</span><span>Pharmadesk<small>Super admin</small></span></a>
    <div class="nav-group"><div class="nav-label">Business</div>${pages.map(([key,label,img])=>`<a href="#${key}" class="nav-link ${key===current?'selected':''}" ${key===current?'aria-current="page"':''}>${icon(img,19)}<span>${label}</span>${key==='pharmacies'&&due?`<small>${due}</small>`:''}</a>`).join('')}</div>
    <div class="sidebar-bottom"><span class="store-mark">${icon('store',18)}</span><div><strong>${esc(data.settings.business_name)}</strong><small>${data.tenants.length} pharmacies</small></div></div>`;
  const label = page==='pharmacy'?esc(detail.tenant.name):pages.find(([key])=>key===page)[1];
  document.querySelector('#topbar').innerHTML = `<div class="breadcrumbs"><button class="icon-btn mobile-menu" ${act('menu')} aria-label="Toggle navigation">${icon('menu')}</button><span class="crumb-root">Super admin</span>${icon('chevron',14)}<strong>${label}</strong></div>
    <div class="top-right"><button class="quick-find-button" ${act('go-to-page')} aria-label="Go to page" aria-keyshortcuts="Control+K Meta+K">
    ${icon('search',16)}<span>Go to page</span><kbd>Ctrl K</kbd></button><span class="date-chip">${day(data.today,{weekday:'short',day:'numeric',month:'short',year:'numeric'})}</span>${themeButton()}<span class="top-divider"></span>
    <button class="account-button" ${act('account')} aria-label="My account"><span class="avatar">${esc(initials)}</span><span class="account-summary"><strong>${esc(data.admin.name)}</strong><small>Super admin</small></span></button></div>`;
  document.body.classList.remove('nav-open');
  main.innerHTML = views[page]();
  if (page==='activity') loadActivity();
}

const heading = (title,text,buttons='') => `<div class="page-heading"><div><h1>${title}</h1><p>${text}</p></div><div class="heading-actions">${buttons}</div></div>`;
const tile = (label,value,detail,img,tone) => `<div class="panel metric"><div class="metric-top"><span>${label}</span><span class="tile ${tone}">${icon(img,18)}</span></div><div class="metric-value">${value}</div><div class="metric-detail">${detail}</div></div>`;
const empty = (cols,text) => `<tr><td colspan="${cols}" class="empty">${text}</td></tr>`;
const daysText = s => s.state==='suspended'?'Suspended':s.days_left>0?`${s.days_left} day${s.days_left===1?'':'s'} left`:s.days_left===0?'Ends today':`Ended ${-s.days_left} day${s.days_left===-1?'':'s'} ago`;
const methodName = key => data.methods[key]||key;
const moduleNames = keys => data.modules.filter(m=>keys.includes(m.key)).map(m=>m.label);
const invoiceState = i => i.status==='unpaid' && i.due_date<data.today ? 'overdue' : i.status;
const invoiceBadge = i => {
  const state = invoiceState(i);
  const [tone,label] = {unpaid:['grace','Unpaid'],overdue:['expired','Overdue'],paid:['active','Paid'],void:['void','Cancelled']}[state];
  return `<span class="badge ${tone}"><i></i>${label}</span>`;
};
const invoiceTable = (invoices, withPharmacy=true) => `<div class="table-scroll"><table><thead><tr><th>Invoice</th>${withPharmacy?'<th>Pharmacy</th>':''}<th>Date</th><th>Due</th><th class="right">Amount</th><th>Status</th><th></th></tr></thead><tbody>
  ${invoices.map(i=>`<tr><td class="primary-cell nowrap">${esc(i.number)}<span class="cell-sub">${esc(i.description)}</span></td>
    ${withPharmacy?`<td><a class="primary-cell" href="#pharmacy/${i.tenant_id}">${esc(i.tenant_name)}</a></td>`:''}
    <td class="nowrap">${day(i.issue_date)}</td><td class="nowrap">${i.status==='paid'?`Paid ${day(i.paid_on)}`:day(i.due_date)}</td>
    <td class="right nowrap primary-cell">${rs(i.amount)}</td><td>${invoiceBadge(i)}${i.status==='void'?`<span class="cell-sub">${esc(i.void_reason)}</span>`:''}</td>
    <td class="right"><div class="row-actions">${btn('Print','print',act('print-invoice',i.id),'small')}
      ${i.status==='unpaid'?btn('Mark paid','',act('pay-invoice',i.id),'small')+btn('Cancel','',act('void-invoice',i.id),'small danger'):''}</div></td></tr>`).join('')||empty(withPharmacy?7:6,'No invoices here.')}
  </tbody></table></div>`;

function pharmacyRow(t) {
  return `<tr><td><a class="primary-cell" href="#pharmacy/${t.id}">${esc(t.name)}</a><span class="cell-sub">ID ${esc(t.slug)}${t.city?' · '+esc(t.city):''}</span></td>
    <td>${esc(t.plan_name||'No plan')}<span class="cell-sub">${t.plan_price!=null?rs(t.plan_price)+' / '+(t.plan_months===1?'month':t.plan_months+' months'):''}</span></td>
    <td>${badge(t.subscription)}</td>
    <td class="nowrap">${day(t.paid_until)}<span class="cell-sub">${daysText(t.subscription)}</span></td>
    <td>${esc(t.contact_name||'—')}<span class="cell-sub">${esc(t.phone)}</span></td>
    <td class="right nowrap">${rs(t.total_paid)}</td>
    <td class="right"><div class="row-actions">${btn('Record payment','',act('pay',t.id),'small')}${btn('Open','',`onclick="location.hash='pharmacy/${t.id}'"`,'small')}</div></td></tr>`;
}
const pharmacyTable = rows => `<div class="table-scroll"><table><thead><tr><th>Pharmacy</th><th>Plan</th><th>Status</th><th>Paid until</th><th>Contact</th><th class="right">Total paid</th><th></th></tr></thead>
  <tbody>${rows.map(pharmacyRow).join('')||empty(7,'No pharmacies here.')}</tbody></table></div>`;

function paymentRows(payments, withPharmacy=true) {
  const latest = new Set();
  const seen = new Set();
  for (const p of [...payments].sort((a,b)=>b.id-a.id)) if (!p.voided_at && !seen.has(p.tenant_id)) { seen.add(p.tenant_id); latest.add(p.id); }
  return payments.map(p=>`<tr><td class="nowrap">${day(p.paid_on)}</td>
    ${withPharmacy?`<td><a class="primary-cell" href="#pharmacy/${p.tenant_id}">${esc(p.tenant_name)}</a></td>`:''}
    <td class="right nowrap ${p.voided_at?'':'primary-cell'}">${p.voided_at?`<s>${rs(p.amount)}</s>`:rs(p.amount)}</td>
    <td>${esc(methodName(p.method))}<span class="cell-sub">${esc(p.reference)}${p.invoice_number?` · <a href="#" ${act('print-invoice',p.invoice_id)}>${esc(p.invoice_number)}</a>`:''}</span></td>
    <td class="nowrap">${day(p.period_from)} – ${day(p.period_to)}<span class="cell-sub">${esc(p.plan_name||'')} · ${p.months} month${p.months===1?'':'s'}</span></td>
    <td>${p.voided_at?`<span class="badge void"><i></i>Voided</span><span class="cell-sub">${esc(p.void_reason)}</span>`:`<span class="cell-sub">${esc(p.admin_name||'')}</span>`}</td>
    <td class="right">${!p.voided_at&&latest.has(p.id)?btn('Void','',act('void',p.id),'small danger'):''}</td></tr>`).join('');
}
const paymentTable = (payments,withPharmacy=true) => `<div class="table-scroll"><table><thead><tr><th>Date</th>${withPharmacy?'<th>Pharmacy</th>':''}<th class="right">Amount</th><th>Method</th><th>Covers</th><th>Recorded by</th><th></th></tr></thead>
  <tbody>${paymentRows(payments,withPharmacy)||empty(withPharmacy?7:6,'No payments recorded yet.')}</tbody></table></div>`;

// ------------------------------------------------------------ views
const views = {
  overview() {
    const m = data.metrics, s = m.states;
    const attention = data.tenants.filter(t=>['grace','expired'].includes(t.subscription.state) ||
      (['trial','active'].includes(t.subscription.state) && t.subscription.days_left<=Number(data.settings.reminder_days)))
      .sort((a,b)=>a.paid_until.localeCompare(b.paid_until));
    const top = Math.max(...m.monthly.map(x=>x.amount),1);
    return heading('Overview','Your Pharmadesk customers, subscriptions and income at a glance.',
        btn('Create invoice','receipt',act('new-invoice'))+btn('Record payment','wallet',act('pay'))+btn('Add pharmacy','plus',act('new-pharmacy'),'primary'))+
      `<div class="metrics">${tile('Paying pharmacies',s.active,`${s.trial} on trial · ${data.tenants.length} total`,'store','violet')}
        ${tile('Monthly recurring revenue',rs(m.monthly_recurring),'Active and payment-due plans, per month','trend','mint')}
        ${tile('Collected this month',rs(m.collected_this_month),`${rs(m.unpaid_invoices)} unpaid in invoices${m.overdue_invoices?` · ${m.overdue_invoices} overdue`:''}`,'wallet','blue')}
        ${tile('Need attention',s.grace+s.expired+s.suspended,`${s.grace} payment due · ${s.expired} expired · ${s.suspended} suspended`,'alert','amber')}</div>
      <div class="sa-grid"><div class="sa-stack">
        <section class="panel"><div class="panel-head compact"><div><h2>Renewals and overdue</h2><p>Trials and subscriptions ending within ${esc(data.settings.reminder_days)} days, and pharmacies that have not paid.</p></div><a class="text-link" href="#pharmacies">All pharmacies</a></div>
          <div class="table-scroll"><table><thead><tr><th>Pharmacy</th><th>Status</th><th>Paid until</th><th></th></tr></thead><tbody>
          ${attention.map(t=>`<tr><td><a class="primary-cell" href="#pharmacy/${t.id}">${esc(t.name)}</a><span class="cell-sub">${esc(t.plan_name||'No plan')} · ${esc(t.phone||t.slug)}</span></td><td>${badge(t.subscription)}</td><td class="nowrap">${day(t.paid_until)}<span class="cell-sub">${daysText(t.subscription)}</span></td><td class="right">${btn('Record payment','',act('pay',t.id),'small')}</td></tr>`).join('')||empty(4,'Nothing needs attention.')}
          </tbody></table></div></section>
        <section class="panel"><div class="panel-head compact"><div><h2>Recent payments</h2></div><a class="text-link" href="#payments">All payments</a></div>
          <div class="table-scroll"><table><tbody>${data.payments.slice(0,8).map(p=>`<tr><td><a class="primary-cell" href="#pharmacy/${p.tenant_id}">${esc(p.tenant_name)}</a><span class="cell-sub">${day(p.paid_on)} · ${esc(methodName(p.method))}${p.voided_at?' · voided':''}</span></td><td class="right nowrap primary-cell">${p.voided_at?`<s>${rs(p.amount)}</s>`:rs(p.amount)}</td></tr>`).join('')||empty(2,'No payments recorded yet.')}</tbody></table></div></section></div>
      <div class="sa-stack"><section class="panel"><div class="panel-head compact"><div><h2>Collections</h2><p>Payments received in the last 12 months.</p></div></div>
          <div class="sa-bars">${m.monthly.map(x=>`<div title="${esc(day(x.month+'-01',{month:'long',year:'numeric'}))}: ${rs(x.amount)}"><span style="height:${Math.round(x.amount/top*100)}%"></span><small>${day(x.month+'-01',{month:'short'})}</small></div>`).join('')}</div></section>
        <section class="panel"><div class="panel-head compact"><div><h2>Plans</h2></div><a class="text-link" href="#plans">Manage</a></div>
          <div class="table-scroll"><table><tbody>${data.plans.map(p=>`<tr><td class="primary-cell">${esc(p.name)}${p.active?'':' <span class="badge void">Hidden</span>'}</td><td class="right">${rs(p.price)} / ${p.months===1?'month':p.months+' months'}</td><td class="right">${p.tenants} pharmacies</td></tr>`).join('')||empty(3,'Add your first plan to start selling.')}</tbody></table></div></section></div></div>`;
  },
  pharmacies() {
    const query = pharmacyQuery.toLowerCase();
    const rows = data.tenants.filter(t=>(pharmacyFilter==='all'||t.subscription.state===pharmacyFilter) &&
      (!query||[t.name,t.slug,t.contact_name,t.phone,t.city,t.email].some(v=>(v||'').toLowerCase().includes(query))));
    return heading('Pharmacies','Every pharmacy using Pharmadesk, with its plan and subscription status.',btn('Add pharmacy','plus',act('new-pharmacy'),'primary'))+
      `<section class="panel"><div class="list-toolbar"><div class="tabs">${stateTabs.map(([key,label])=>`<button type="button" class="${pharmacyFilter===key?'active':''}" data-filter="${key}">${label} (${key==='all'?data.tenants.length:data.metrics.states[key]})</button>`).join('')}</div>
        <label class="searchbox">${icon('search',15)}<input id="pharmacy-search" type="search" placeholder="Search pharmacies" value="${esc(pharmacyQuery)}" aria-label="Search pharmacies"></label></div>
        ${pharmacyTable(rows)}</section>`;
  },
  pharmacy() {
    const t = detail.tenant, s = t.subscription, u = detail.usage;
    const plan = data.plans.find(p=>p.id===t.plan_id);
    const link = `${location.origin}/?pharmacy=${encodeURIComponent(t.slug)}`;
    const paid = detail.payments.filter(p=>!p.voided_at).reduce((sum,p)=>sum+p.amount,0);
    return heading(`${esc(t.name)} ${badge(s)}`,`Pharmacy ID ${esc(t.slug)} · customer since ${day(t.created)}`,
        btn('Edit','edit',act('edit-pharmacy',t.id))+btn('Change end date','clock',act('end-date',t.id))+
        (t.status==='suspended'?btn('Reactivate','check',act('reactivate',t.id)):btn('Suspend','alert',act('suspend',t.id),'danger'))+
        btn('Record payment','wallet',act('pay',t.id),'primary'))+
      `<div class="sa-grid"><div class="sa-stack">
        <section class="panel"><div class="panel-head compact"><h2>Subscription</h2></div>
          <dl class="sa-details"><div><dt>Plan</dt><dd>${esc(plan?.name||'No plan')}${plan?`<span class="cell-sub">${rs(plan.price)} / ${plan.months===1?'month':plan.months+' months'}</span>`:''}</dd></div>
          <div><dt>Paid until</dt><dd>${day(s.paid_until)}<span class="cell-sub">${daysText(s)}</span></dd></div>
          <div><dt>Locks after</dt><dd>${day(s.grace_until)}<span class="cell-sub">After the ${esc(data.settings.grace_days)}-day grace period</span></dd></div>
          <div><dt>Total paid</dt><dd>${rs(paid)}<span class="cell-sub">${detail.payments.filter(p=>!p.voided_at).length} payments</span></dd></div></dl>
          <p class="sa-note"><strong>Modules:</strong> ${esc(data.core_features)}${t.modules.length?', plus '+esc(moduleNames(t.modules).join(', ')):' only'}.${t.plan_id?'':' No plan, so every module is included.'}</p>
          ${t.status==='suspended'&&t.suspend_reason?`<p class="sa-note">Suspended: ${esc(t.suspend_reason)}</p>`:''}</section>
        <section class="panel"><div class="panel-head compact"><div><h2>Invoices</h2><p>Payments recorded without an invoice get a paid invoice automatically.</p></div>${btn('Create invoice','plus',act('new-invoice',t.id),'small')}</div>
          ${invoiceTable(detail.invoices,false)}</section>
        <section class="panel"><div class="panel-head compact"><div><h2>Payments</h2><p>Only the latest payment can be voided; voiding moves the end date back.</p></div></div>
          ${paymentTable(detail.payments,false)}</section>
        <section class="panel"><div class="panel-head compact"><div><h2>Staff accounts</h2><p>Reset a password if the pharmacy is locked out. This also reactivates the account.</p></div></div>
          <div class="table-scroll"><table><thead><tr><th>Name</th><th>Username</th><th>Role</th><th>Status</th><th></th></tr></thead><tbody>
          ${detail.staff.map(x=>`<tr><td class="primary-cell">${esc(x.name)}</td><td>${esc(x.username)}</td><td>${esc({admin:'Administrator',sales:'Sales agent',stockroom:'Stockroom',cashier:'Cashier'}[x.role]||x.role)}</td><td>${x.active?'Active':'Inactive'}</td><td class="right">${btn('Reset password','',act('reset-password',x.id),'small')}</td></tr>`).join('')||empty(5,'No staff accounts yet.')}
          </tbody></table></div></section></div>
      <div class="sa-stack">
        <section class="panel"><div class="panel-head compact"><h2>Sign-in details</h2></div>
          <dl class="sa-details"><div><dt>Pharmacy ID</dt><dd>${esc(t.slug)}</dd></div><div><dt>Sign-in link</dt><dd class="sa-login-link">${esc(link)}</dd></div></dl>
          <div class="sa-note">${btn('Copy sign-in link','',`data-copy="${esc(link)}"`,'small')}</div></section>
        <section class="panel"><div class="panel-head compact"><h2>Usage</h2></div>
          <dl class="sa-details"><div><dt>Active staff</dt><dd>${u.active_staff??'—'}${plan?.max_users?` of ${plan.max_users}`:''}</dd></div>
          <div><dt>Products</dt><dd>${u.products??'—'}</dd></div><div><dt>Customers</dt><dd>${u.customers??'—'}</dd></div>
          <div><dt>Sales orders</dt><dd>${u.orders??'—'}<span class="cell-sub">${u.orders_30_days??0} in the last 30 days</span></dd></div>
          <div><dt>Last staff activity</dt><dd>${u.last_activity?esc(day(u.last_activity)):'None yet'}</dd></div></dl></section>
        <section class="panel"><div class="panel-head compact"><h2>Contact</h2></div>
          <dl class="sa-details"><div><dt>Contact person</dt><dd>${esc(t.contact_name||'—')}</dd></div><div><dt>Phone</dt><dd>${esc(t.phone||'—')}</dd></div>
          <div><dt>Email</dt><dd>${esc(t.email||'—')}</dd></div><div><dt>City</dt><dd>${esc(t.city||'—')}</dd></div></dl>
          ${t.notes?`<p class="sa-note">${esc(t.notes)}</p>`:''}</section>
        <section class="panel"><div class="panel-head compact"><h2>History</h2></div>
          <div class="table-scroll"><table><tbody>${detail.activity.map(a=>`<tr><td><strong>${esc(a.action)}</strong><span class="cell-sub">${esc(a.detail)}</span></td><td class="nowrap right"><span class="cell-sub">${stamp(a.created)}<br>${esc(a.admin_name)}</span></td></tr>`).join('')||empty(2,'No changes yet.')}</tbody></table></div></section>
      </div></div>`;
  },
  payments() {
    const query = paymentQuery.toLowerCase();
    const rows = data.payments.filter(p=>!query||[p.tenant_name,p.slug,p.reference,methodName(p.method),p.paid_on].some(v=>(v||'').toLowerCase().includes(query)));
    const total = rows.filter(p=>!p.voided_at).reduce((sum,p)=>sum+p.amount,0);
    return heading('Payments','Subscription payments you have received. Recording a payment extends the pharmacy’s subscription.',btn('Record payment','plus',act('pay'),'primary'))+
      `<section class="panel"><div class="list-toolbar"><strong>${rows.length} payments · ${rs(total)}</strong>
        <label class="searchbox">${icon('search',15)}<input id="payment-search" type="search" placeholder="Pharmacy, reference or month (2026-12)" value="${esc(paymentQuery)}" aria-label="Search payments"></label></div>
        ${paymentTable(rows)}</section>`;
  },
  invoices() {
    const query = invoiceQuery.toLowerCase();
    const filters = [['unpaid','Unpaid'],['overdue','Overdue'],['paid','Paid'],['void','Cancelled'],['all','All']];
    const matches = i => invoiceFilter==='all' || invoiceState(i)===invoiceFilter || (invoiceFilter==='unpaid' && invoiceState(i)==='overdue');
    const rows = data.invoices.filter(i=>matches(i) && (!query||[i.number,i.tenant_name,i.slug,i.issue_date].some(v=>(v||'').toLowerCase().includes(query))));
    const total = rows.filter(i=>i.status!=='void').reduce((sum,i)=>sum+i.amount,0);
    return heading('Invoices','Bills for each pharmacy. Marking an invoice paid records the payment and extends the subscription.',btn('Create invoice','plus',act('new-invoice'),'primary'))+
      `<section class="panel"><div class="list-toolbar"><div class="tabs">${filters.map(([key,label])=>`<button type="button" class="${invoiceFilter===key?'active':''}" data-invoice-filter="${key}">${label}</button>`).join('')}</div>
        <label class="searchbox">${icon('search',15)}<input id="invoice-search" type="search" placeholder="Number, pharmacy or month" value="${esc(invoiceQuery)}" aria-label="Search invoices"></label></div>
        <p class="sa-note">${rows.length} ${rows.length===1?'invoice':'invoices'} · ${rs(total)}</p>${invoiceTable(rows)}</section>`;
  },
  plans() {
    const planModules = p => (p.modules||'').split(',').filter(Boolean);
    return heading('Plans','What you charge and which modules each plan includes. Changes apply to pharmacies on the plan straight away.',btn('Add plan','plus',act('new-plan'),'primary'))+
      `<section class="panel"><div class="table-scroll"><table><thead><tr><th>Plan</th><th class="right">Price</th><th>Billing</th><th>Modules</th><th>Staff limit</th><th>Pharmacies</th><th></th></tr></thead><tbody>
      ${data.plans.map(p=>`<tr><td class="primary-cell">${esc(p.name)}${p.active?'':' <span class="badge void">Hidden</span>'}<span class="cell-sub">${esc(p.description)}</span></td><td class="right nowrap">${rs(p.price)}</td><td>Every ${p.months===1?'month':p.months+' months'}</td>
        <td><span class="module-list">${planModules(p).length===data.modules.length?'<strong>All modules</strong>':moduleNames(planModules(p)).map(name=>`<span>${esc(name)}</span>`).join('')||'Core only'}</span></td>
        <td>${p.max_users?p.max_users+' staff':'Unlimited'}</td><td>${p.tenants}</td><td class="right">${btn('Edit','',act('edit-plan',p.id),'small')}</td></tr>`).join('')||empty(7,'No plans yet. Add one, such as Basic at Rs 2,500 a month.')}
      </tbody></table></div><p class="sa-note">Always included: ${esc(data.core_features)}.</p></section>`;
  },
  activity() {
    return heading('Activity','Everything done in this super admin panel.')+`<section class="panel"><div class="table-scroll" id="activity-results"><p class="empty">Loading activity…</p></div></section>`;
  },
  settings() {
    const s = data.settings;
    return heading('Settings','How subscriptions behave and what pharmacies see when payment is due.')+
      `<div class="sa-grid"><section class="panel"><form id="settings-form" class="modal-body">
        ${field('business_name','Your business name',s.business_name,'required maxlength="80"')}
        <div class="form-grid">${field('grace_days','Grace period (days after the end date before locking)',s.grace_days,'type="number" min="0" max="60" required')}
        ${field('reminder_days','Show renewal reminders this many days before',s.reminder_days,'type="number" min="0" max="60" required')}</div>
        ${field('support_contact','Support contact shown to pharmacies',s.support_contact,'maxlength="200" placeholder="0300 1234567 · support@example.com"')}
        ${area('payment_instructions','How to pay you (shown on reminders, lock screens and invoices)',s.payment_instructions,'maxlength="1000" placeholder="Bank: … Account title: … IBAN: …\nJazzCash: 03xx xxxxxxx"')}
        <div class="section-label">Invoices</div>
        ${area('business_address','Your address on invoices',s.business_address,'maxlength="300" rows="2"')}
        <div class="form-grid">${field('invoice_due_days','Invoices are due after (days)',s.invoice_due_days,'type="number" min="0" max="90" required')}
        ${field('invoice_footer','Invoice footer',s.invoice_footer,'maxlength="300"')}</div>
        <p class="form-error" role="alert"></p><button class="btn primary" type="submit">Save settings</button></form></section>
      <div class="sa-stack"><section class="panel"><div class="panel-head compact"><h2>Super admins</h2>${btn('Add','plus',act('new-admin'),'small')}</div>
        <div class="table-scroll"><table><tbody>${data.admins.map(a=>`<tr><td class="primary-cell">${esc(a.name)}<span class="cell-sub">${esc(a.username)}</span></td><td class="right">${a.id===data.admin.id?'You':''}</td></tr>`).join('')}</tbody></table></div></section>
        <section class="panel"><div class="panel-head compact"><div><h2>How locking works</h2></div></div>
          <p class="sa-note">A pharmacy works normally until its paid-until date, then shows a payment-due banner for the grace period. After that it becomes read-only: staff can view records but cannot make sales or changes until you record a payment. Suspending a pharmacy signs everyone out and blocks access immediately.</p></section></div></div>`;
  }
};

async function loadActivity() {
  const slot = main.querySelector('#activity-results');
  try {
    const {activity} = await get('activity');
    slot.innerHTML = `<table><thead><tr><th>When</th><th>Who</th><th>What</th><th>Pharmacy</th></tr></thead><tbody>${activity.map(a=>`<tr><td class="nowrap">${stamp(a.created)}</td><td>${esc(a.admin_name)}</td><td><strong>${esc(a.action)}</strong><span class="cell-sub">${esc(a.detail)}</span></td><td>${a.tenant_id?`<a href="#pharmacy/${a.tenant_id}">${esc(a.tenant_name)}</a>`:''}</td></tr>`).join('')||empty(4,'Nothing yet.')}</tbody></table>`;
  } catch (problem) { if (!problem.quiet) slot.innerHTML=`<p class="empty">${esc(problem.message)}</p>`; }
}

// ------------------------------------------------------------ forms
function form(title, text, body, submitLabel, onSubmit, wide=false) {
  dialog.className = wide?'wide':'';
  dialog.innerHTML = `<form><div class="modal-head"><div><h2 id="admin-dialog-title" tabindex="-1">${title}</h2><p>${text}</p></div><button type="button" class="icon-btn" ${act('close')} aria-label="Close">${icon('close',18)}</button></div>
    <div class="modal-body">${body}<p class="form-error" role="alert" tabindex="-1"></p></div>
    <div class="modal-footer"><button type="button" class="btn" ${act('close')}>Cancel</button><button type="submit" class="btn primary">${submitLabel}</button></div></form>`;
  const element = dialog.querySelector('form');
  element.addEventListener('submit',async event=>{
    event.preventDefault();
    if (busy) return;
    busy=true;
    const button=element.querySelector('[type="submit"]'), error=element.querySelector('.form-error');
    button.disabled=true; error.textContent='';
    try { await onSubmit(Object.fromEntries(new FormData(element)),element); }
    catch (problem) { if (!problem.quiet) { error.textContent=problem.message;error.focus(); } }
    finally { busy=false; button.disabled=false; }
  });
  dialog.setAttribute('aria-labelledby','admin-dialog-title');
  if (!dialog.open) dialog.showModal();
  const first=[...element.querySelectorAll('.modal-body input,.modal-body select,.modal-body textarea')]
    .find(field=>!field.matches(':disabled,[type="hidden"],[readonly]')&&!field.closest('[hidden]'));
  (first||dialog.querySelector('#admin-dialog-title')).focus({preventScroll:true});
  return element;
}

async function saved(message) {
  dialog.close();
  toast(message);
  data = await get('overview');
  await route();
  if (!dialog.open) main.focus({preventScroll:true});
}

function goToPage() {
  if (dialog.open) return;
  form('Go to page','Use / to search a list and Ctrl or Command + Enter to submit a form.',
    select('destination','Page',pages.map(([key,label])=>[key,label]),page==='pharmacy'?'pharmacies':page),
    'Open page',async ({destination})=>{
      dialog.close();
      if (location.hash!=='#'+destination) location.hash=destination;
      else main.focus();
    });
}

const planChoices = (blank='No plan') => [['',blank],...data.plans.filter(p=>p.active).map(p=>[p.id,`${p.name} · ${rs(p.price)} / ${p.months===1?'month':p.months+' months'}`])];
const randomPassword = () => Array.from(crypto.getRandomValues(new Uint32Array(3)),n=>n.toString(36).padStart(6,'0').slice(-6)).join('-');

function pharmacyForm(id) {
  const t = id ? detail?.tenant?.id===id ? detail.tenant : data.tenants.find(x=>x.id===id) : null;
  const body = `<div class="form-grid">${field('name','Pharmacy name',t?.name,'required maxlength="120"')}
      ${field('slug','Pharmacy ID (used to sign in)',t?.slug,'required minlength="3" maxlength="30" pattern="[a-z0-9][a-z0-9-]+[a-z0-9]" autocapitalize="none" spellcheck="false" placeholder="e.g. city-pharmacy"')}</div>
    <div class="form-grid">${select('plan_id','Plan',planChoices(),t?.plan_id??'')}${t?'':field('trial_days','Free trial (days)','14','type="number" min="0" max="365" required')}</div>
    <div class="form-grid">${field('contact_name','Contact person',t?.contact_name,'maxlength="80"')}${field('phone','Phone',t?.phone,'maxlength="40"')}</div>
    <div class="form-grid">${field('email','Email',t?.email,'type="email" maxlength="120"')}${field('city','City',t?.city,'maxlength="80"')}</div>
    ${area('notes','Notes (only you see these)',t?.notes,'maxlength="1000"')}
    ${t?'':`<div class="section-label">First administrator account</div>
    <div class="form-grid">${field('admin_name','Name','','required maxlength="80"')}${field('admin_username','Username','admin','required minlength="3" maxlength="32" autocapitalize="none" spellcheck="false"')}</div>
    ${field('admin_password','Password',randomPassword(),'required minlength="10" maxlength="128" autocomplete="off" spellcheck="false"')}
    <small class="form-help">Give these sign-in details to the pharmacy. They can change the password after signing in.</small>`}`;
  const element = form(t?'Edit pharmacy':'Add pharmacy',t?'Changing the pharmacy ID changes how its staff sign in.':'Creates a separate, empty workspace for the pharmacy.',body,t?'Save changes':'Add pharmacy',async values=>{
    const result = await post('tenants',{...values,id:t?.id,plan_id:values.plan_id||null});
    if (t) return saved('Pharmacy updated.');
    dialog.close();
    data = await get('overview');
    location.hash = 'pharmacy/'+result.id;
    await route();
    showCredentials(values);
  },true);
  if (!t) {
    const name=element.querySelector('[name="name"]'), slug=element.querySelector('[name="slug"]');
    name.addEventListener('input',()=>{ if (!slug.dataset.touched) slug.value=name.value.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,30); });
    slug.addEventListener('input',()=>{ slug.dataset.touched='1'; });
  }
}

function showCredentials(values) {
  const link = `${location.origin}/?pharmacy=${encodeURIComponent(values.slug.trim().toLowerCase())}`;
  const text = `Pharmadesk sign-in\nLink: ${link}\nPharmacy ID: ${values.slug.trim().toLowerCase()}\nUsername: ${values.admin_username.trim().toLowerCase()}\nPassword: ${values.admin_password}`;
  dialog.className='';
  dialog.innerHTML = `<div class="modal-head"><div><h2>Pharmacy added</h2><p>Send these sign-in details to the pharmacy. The password is not shown again.</p></div><button type="button" class="icon-btn" ${act('close')} aria-label="Close">${icon('close',18)}</button></div>
    <div class="modal-body"><textarea readonly rows="5">${esc(text)}</textarea></div>
    <div class="modal-footer">${btn('Copy details','',`data-copy="${esc(text)}"`)}${btn('Done','',act('close'),'primary')}</div>`;
  dialog.showModal();
}

function paymentForm(id, invoice=null) {
  const tenants = [...data.tenants].sort((a,b)=>a.name.localeCompare(b.name));
  if (invoice) id = invoice.tenant_id;
  const chosen = tenants.find(t=>t.id===id);
  const body = `${select('tenant_id','Pharmacy',[['','Choose a pharmacy'],...tenants.map(t=>[t.id,`${t.name} (${t.slug})`])],id??'','required')}
    <p class="form-help" id="payment-current"></p>
    <div class="form-grid">${select('plan_id','Plan',planChoices('Keep current plan'),chosen?.plan_id??'')}${field('months','Months paid for','1','type="number" min="1" max="36" required')}</div>
    <div class="form-grid">${field('amount','Amount received (Rs)','','type="number" min="0" step="0.01" required')}${select('method','Payment method',Object.entries(data.methods),'bank')}</div>
    <div class="form-grid">${field('reference','Reference or transaction ID','','maxlength="120"')}${field('paid_on','Payment date',data.today,`type="date" max="${data.today}" required`)}</div>
    ${area('notes','Notes','','maxlength="500"')}`;
  const element = form(invoice?`Mark ${esc(invoice.number)} paid`:'Record payment','Extends the subscription by the months paid for. Pharmacies that pay before being locked keep their renewal date.',body,'Record payment',async values=>{
    await post('payments',{...values,invoice_id:invoice?.id??null,tenant_id:Number(values.tenant_id),plan_id:values.plan_id?Number(values.plan_id):null,months:Number(values.months),amount:toPaisa(values.amount)});
    await saved('Payment recorded. The subscription has been extended.');
  });
  const tenantInput=element.querySelector('[name="tenant_id"]'), planInput=element.querySelector('[name="plan_id"]'),
        monthsInput=element.querySelector('[name="months"]'), amountInput=element.querySelector('[name="amount"]');
  let amountTouched=false;
  amountInput.addEventListener('input',()=>{amountTouched=true;});
  const update = (fromPlan=false) => {
    const tenant = data.tenants.find(t=>t.id===Number(tenantInput.value));
    if (!fromPlan && tenant) planInput.value = tenant.plan_id ?? '';
    const plan = data.plans.find(p=>p.id===Number(planInput.value));
    if (fromPlan!=='months' && plan && !amountTouched) monthsInput.value = plan.months;
    if (plan && !amountTouched) amountInput.value = (plan.price/100*Number(monthsInput.value||plan.months)/plan.months).toFixed(2).replace(/\.00$/,'');
    element.querySelector('#payment-current').textContent = tenant ? `Currently ${tenant.subscription.label.toLowerCase()} · paid until ${day(tenant.paid_until)} (${daysText(tenant.subscription).toLowerCase()}).` : '';
  };
  tenantInput.addEventListener('change',()=>update());
  planInput.addEventListener('change',()=>update(true));
  monthsInput.addEventListener('input',()=>update('months'));
  update(Boolean(id) ? false : true);
  if (invoice) {
    tenantInput.disabled = true;
    element.addEventListener('formdata',event=>event.formData.set('tenant_id',invoice.tenant_id));
    planInput.value = invoice.plan_id ?? '';
    monthsInput.value = invoice.months;
    amountInput.value = (invoice.amount/100).toFixed(2).replace(/\.00$/,'');
    amountTouched = true;
  }
}

function invoiceForm(id) {
  const tenants = [...data.tenants].sort((a,b)=>a.name.localeCompare(b.name));
  const due = new Date(Date.parse(data.today+'T00:00:00Z')+Number(data.settings.invoice_due_days)*864e5).toISOString().slice(0,10);
  const body = `${select('tenant_id','Pharmacy',[['','Choose a pharmacy'],...tenants.map(t=>[t.id,`${t.name} (${t.slug})`])],id??'','required')}
    <div class="form-grid">${select('plan_id','Plan',planChoices('Pharmacy’s current plan'),'')}${field('months','Months','1','type="number" min="1" max="36" required')}</div>
    <div class="form-grid">${field('amount','Amount (Rs)','','type="number" min="0" step="0.01" required')}${field('issue_date','Invoice date',data.today,'type="date" required')}</div>
    <div class="form-grid">${field('due_date','Due date',due,'type="date" required')}${field('description','Description (optional)','','maxlength="200" placeholder="Filled in from the plan"')}</div>
    ${area('notes','Notes on the invoice','','maxlength="500"')}`;
  const element = form('Create invoice','The pharmacy owes this amount until you mark the invoice paid.',body,'Create invoice',async values=>{
    const result = await post('invoices',{...values,tenant_id:Number(values.tenant_id),plan_id:values.plan_id?Number(values.plan_id):null,months:Number(values.months),amount:toPaisa(values.amount)});
    await saved('Invoice created.');
    printInvoice(result.id);
  });
  const tenantInput=element.querySelector('[name="tenant_id"]'), planInput=element.querySelector('[name="plan_id"]'),
        monthsInput=element.querySelector('[name="months"]'), amountInput=element.querySelector('[name="amount"]');
  let touched=false;
  amountInput.addEventListener('input',()=>{touched=true;});
  const update = changed => {
    const tenant = data.tenants.find(t=>t.id===Number(tenantInput.value));
    if (changed==='tenant' && tenant) planInput.value = tenant.plan_id ?? '';
    const plan = data.plans.find(p=>p.id===Number(planInput.value));
    if (changed!=='months' && plan) monthsInput.value = plan.months;
    if (plan && !touched) amountInput.value = (plan.price/100*Number(monthsInput.value||plan.months)/plan.months).toFixed(2).replace(/\.00$/,'');
  };
  tenantInput.addEventListener('change',()=>update('tenant'));
  planInput.addEventListener('change',()=>update('plan'));
  monthsInput.addEventListener('input',()=>update('months'));
  update('tenant');
}

async function printInvoice(id) {
  let doc;
  try { doc = await get('invoice?id='+id); } catch (problem) { if (!problem.quiet) toast(problem.message); return; }
  const {invoice:i, customer:c, seller:s} = doc;
  const state = invoiceState(i);
  const slot = document.querySelector('#print-receipt');
  slot.innerHTML = `<article class="invoice-paper">
    <header><div><h1>${esc(s.name)}</h1>${s.address?`<p>${esc(s.address)}</p>`:''}${s.contact?`<p>${esc(s.contact)}</p>`:''}</div>
      <div class="invoice-title"><h2>${i.status==='paid'?'Invoice · Paid':'Invoice'}</h2><p><strong>${esc(i.number)}</strong></p>
      <p>Date: ${day(i.issue_date)}</p>${i.status==='paid'?`<p>Paid: ${day(i.paid_on)}</p>`:`<p>Due: ${day(i.due_date)}</p>`}</div></header>
    <section class="invoice-parties"><div><span>Bill to</span><strong>${esc(c.name)}</strong><p>Pharmacy ID: ${esc(c.slug)}</p>
      ${c.contact_name?`<p>${esc(c.contact_name)}</p>`:''}${c.phone?`<p>${esc(c.phone)}</p>`:''}${c.email?`<p>${esc(c.email)}</p>`:''}${c.city?`<p>${esc(c.city)}</p>`:''}</div>
      <div class="invoice-stamp ${state}">${{unpaid:'Unpaid',overdue:'Overdue',paid:'Paid',void:'Cancelled'}[state]}</div></section>
    <table><thead><tr><th>Description</th><th class="right">Months</th><th class="right">Amount</th></tr></thead>
      <tbody><tr><td>${esc(i.description)}${i.period_from?`<br><small>Service period ${day(i.period_from)} – ${day(i.period_to)}</small>`:''}</td><td class="right">${i.months}</td><td class="right">${rs(i.amount)}</td></tr></tbody>
      <tfoot><tr><td colspan="2">Total</td><td class="right">${rs(i.amount)}</td></tr>
      ${i.status==='paid'?`<tr><td colspan="2">Paid by ${esc(doc.methods[i.method]||i.method)}${i.reference?' · '+esc(i.reference):''}</td><td class="right">${rs(i.amount)}</td></tr><tr><td colspan="2">Balance due</td><td class="right">Rs 0</td></tr>`:''}</tfoot></table>
    ${i.notes?`<p class="invoice-notes">${esc(i.notes)}</p>`:''}
    ${i.status==='unpaid'&&s.payment_instructions?`<section class="invoice-pay"><strong>How to pay</strong><p>${esc(s.payment_instructions)}</p></section>`:''}
    ${i.status==='void'?`<p class="invoice-notes">This invoice was cancelled: ${esc(i.void_reason)}</p>`:''}
    ${s.footer?`<footer>${esc(s.footer)}</footer>`:''}</article>`;
  const title = document.title;
  document.title = `${i.number} ${c.name}`;
  setTimeout(()=>{ window.print(); document.title=title; },50);
}
addEventListener('afterprint',()=>document.querySelector('#print-receipt')?.replaceChildren());

function planForm(id) {
  const p = data.plans.find(x=>x.id===id);
  const body = `${field('name','Plan name',p?.name,'required maxlength="60" placeholder="e.g. Basic"')}
    <div class="form-grid">${field('price','Price (Rs)',p?(p.price/100):'','type="number" min="0" step="0.01" required')}${select('months','Billing period',[[1,'Monthly'],[3,'Every 3 months'],[6,'Every 6 months'],[12,'Yearly']],p?.months??1)}</div>
    <div class="form-grid">${field('max_users','Staff limit (blank for unlimited)',p?.max_users??'','type="number" min="1" max="1000"')}${select('active','Available for new payments',[['1','Yes'],['0','No, hide it']],p?(p.active?'1':'0'):'1')}</div>
    ${field('description','Short description',p?.description,'maxlength="300"')}
    <div class="section-label">Modules in this plan</div>
    <p class="form-help">Always included: ${esc(data.core_features)}.</p>
    <div class="module-picker">${data.modules.map(m=>`<label class="checkbox"><input type="checkbox" name="module" value="${m.key}" ${!p||(p.modules||'').split(',').includes(m.key)?'checked':''}><span><strong>${esc(m.label)}</strong><small>${esc(m.description)}</small></span></label>`).join('')}</div>`;
  form(p?'Edit plan':'Add plan',p?'Price changes apply to future payments only.':'Plans set the default amount when you record a payment.',body,p?'Save plan':'Add plan',async values=>{
    const modules=[...dialog.querySelectorAll('[name="module"]:checked')].map(input=>input.value);
    delete values.module;
    await post('plans',{...values,modules,id:p?.id,price:toPaisa(values.price),months:Number(values.months),max_users:values.max_users?Number(values.max_users):null,active:values.active==='1'});
    await saved(p?'Plan updated.':'Plan added.');
  },true);
}

const actions = {
  theme:toggleTheme,
  'go-to-page':goToPage,
  menu:()=>document.body.classList.toggle('nav-open'),
  close:()=>dialog.close(),
  'new-pharmacy':()=>pharmacyForm(),
  'edit-pharmacy':id=>pharmacyForm(id),
  pay:id=>paymentForm(id),
  'new-invoice':id=>invoiceForm(id),
  'print-invoice':id=>printInvoice(id),
  'pay-invoice':id=>paymentForm(null,(detail?.invoices||[]).find(i=>i.id===id)||data.invoices.find(i=>i.id===id)),
  'void-invoice':id=>form('Cancel invoice','The pharmacy will no longer owe this amount.',field('reason','Reason','','required maxlength="300"'),
    'Cancel invoice',async values=>{ await post('invoice-void',{...values,id}); await saved('Invoice cancelled.'); }),
  'new-plan':()=>planForm(),
  'edit-plan':id=>planForm(id),
  'end-date':id=>form('Change end date','Use this for free extensions or corrections. Payments extend the date automatically.',
    `${field('paid_until','Paid until',detail.tenant.paid_until,'type="date" required')}${field('reason','Reason','','required maxlength="300" placeholder="e.g. 7 free days for setup delay"')}`,
    'Change date',async values=>{ await post('tenant-end-date',{...values,id}); await saved('End date changed.'); }),
  suspend:id=>form('Suspend pharmacy','Signs out all staff and blocks access until you reactivate it.',
    field('reason','Reason (shown to the pharmacy)','','maxlength="300" placeholder="e.g. Payment overdue"'),
    'Suspend',async values=>{ await post('tenant-status',{...values,id,status:'suspended'}); await saved('Pharmacy suspended.'); }),
  reactivate:async id=>{ try { await post('tenant-status',{id,status:'active'}); await saved('Pharmacy reactivated.'); } catch(problem) { toast(problem.message); } },
  void:id=>form('Void payment','Use this for payments recorded by mistake. The subscription end date goes back to what it was before.',
    field('reason','Reason','','required maxlength="300"'),'Void payment',async values=>{ await post('payment-void',{...values,id}); await saved('Payment voided.'); }),
  'reset-password':id=>{
    const user = detail.staff.find(x=>x.id===id);
    form('Reset password',`Sets a new password for ${esc(user.name)} (${esc(user.username)}) and signs them out everywhere.`,
      field('password','New password',randomPassword(),'required minlength="10" maxlength="128" autocomplete="off" spellcheck="false"'),
      'Reset password',async values=>{ await post('staff-password',{tenant_id:detailId,user_id:id,password:values.password}); await saved('Password reset. Share the new password with the staff member.'); });
  },
  'new-admin':()=>form('Add super admin','Super admins can manage every pharmacy and payment.',
    `${field('name','Full name','','required maxlength="80"')}${field('username','Username','','required minlength="3" maxlength="32" autocapitalize="none" spellcheck="false"')}${field('password','Password','','required minlength="10" maxlength="128" type="password" autocomplete="new-password"')}`,
    'Add super admin',async values=>{ await post('admins',values); await saved('Super admin added.'); }),
  account:()=>{
    dialog.className='';
    dialog.innerHTML = `<div class="modal-head"><div><h2>${esc(data.admin.name)}</h2><p>Signed in as ${esc(data.admin.username)}</p></div><button type="button" class="icon-btn" ${act('close')} aria-label="Close">${icon('close',18)}</button></div>
      <div class="modal-body">${btn('Change password','edit',act('password'))}${btn('Sign out','logout',act('sign-out'),'danger')}</div>`;
    dialog.showModal();
  },
  password:()=>form('Change password','You stay signed in on this device.',
    `${field('current_password','Current password','','required type="password" autocomplete="current-password"')}${field('password','New password','','required minlength="10" maxlength="128" type="password" autocomplete="new-password"')}`,
    'Change password',async values=>{ await post('password',values); dialog.close(); toast('Password changed.'); }),
  'sign-out':()=>{ dialog.close(); signOut(); }
};

document.addEventListener('click',event=>{
  const control = event.target.closest('[data-action]');
  if (control?.tagName==='A') event.preventDefault();
  const invoiceTab = event.target.closest('[data-invoice-filter]');
  if (invoiceTab) { invoiceFilter=invoiceTab.dataset.invoiceFilter; render(); main.querySelector(`[data-invoice-filter="${invoiceFilter}"]`)?.focus(); }
  if (control) actions[control.dataset.action]?.(control.dataset.id?Number(control.dataset.id):undefined);
  const filter = event.target.closest('[data-filter]');
  if (filter) { pharmacyFilter=filter.dataset.filter; render(); main.querySelector(`[data-filter="${pharmacyFilter}"]`)?.focus(); }
  const copy = event.target.closest('[data-copy]');
  if (copy) navigator.clipboard.writeText(copy.dataset.copy).then(()=>toast('Copied.'),()=>toast('Copy failed. Select the text and copy it.'));
});
document.addEventListener('input',event=>{
  if (['pharmacy-search','payment-search','invoice-search'].includes(event.target.id)) {
    if (event.target.id==='pharmacy-search') pharmacyQuery=event.target.value;
    else if (event.target.id==='invoice-search') invoiceQuery=event.target.value;
    else paymentQuery=event.target.value;
    const position=event.target.selectionStart, id=event.target.id;
    render();
    const input=document.getElementById(id); input.focus(); input.setSelectionRange(position,position);
  }
});
document.addEventListener('submit',async event=>{
  if (event.target.id!=='settings-form') return;
  event.preventDefault();
  const element=event.target, error=element.querySelector('.form-error'), button=element.querySelector('[type="submit"]');
  error.textContent=''; button.disabled=true;
  try {
    const values=Object.fromEntries(new FormData(element));
    await post('settings',{...values,grace_days:Number(values.grace_days),reminder_days:Number(values.reminder_days),invoice_due_days:Number(values.invoice_due_days)});
    data = await get('overview'); render(); toast('Settings saved.');
  } catch (problem) { error.textContent=problem.message; }
  finally { button.disabled=false; }
});
document.querySelector('.skip-workspace').addEventListener('click',event=>{event.preventDefault();main.focus();});
dialog.addEventListener('cancel',event=>{if (busy) event.preventDefault();});
document.addEventListener('keydown',event=>{
  if (!data||event.defaultPrevented||event.isComposing) return;
  const key=event.key;
  const field=event.target;
  if ((event.ctrlKey||event.metaKey)&&!event.altKey) {
    if (key.toLowerCase()==='k'&&!dialog.open) {event.preventDefault();goToPage();}
    if (key==='Enter') {
      const button=(dialog.open?dialog:main.querySelector('#settings-form'))?.querySelector('[type="submit"]');
      if (button) {event.preventDefault();if (!busy&&!event.repeat&&!button.disabled) button.form.requestSubmit(button);}
    }
    return;
  }
  if (dialog.open||event.altKey) return;
  const search=main.querySelector('.list-toolbar input[type="search"]');
  if (key==='/'&&!field.closest('input,textarea,select,[contenteditable="true"]')) {
    event.preventDefault();
    if (search) {search.focus();search.select();} else goToPage();
  } else if (field===search&&key==='ArrowDown') {
    event.preventDefault();
    main.querySelector('tbody a[href],tbody button[data-action]:enabled')?.focus();
  } else if (field.matches('[data-filter],[data-invoice-filter]')&&['ArrowLeft','ArrowRight'].includes(key)) {
    const options=[...field.closest('.tabs').querySelectorAll('button')];
    const step=key==='ArrowLeft'?-1:1;
    event.preventDefault();
    options[(options.indexOf(field)+step+options.length)%options.length].click();
  } else if (field.matches('tbody a[href],tbody button[data-action]')&&['ArrowDown','ArrowUp'].includes(key)) {
    const row=field.closest('tr');
    const next=key==='ArrowDown'?row.nextElementSibling:row.previousElementSibling;
    const control=next?.querySelector('a[href],button[data-action]:enabled')||(!next&&key==='ArrowUp'?search:null);
    if (control) {event.preventDefault();control.focus();}
  }
});
addEventListener('hashchange',async()=>{ if (data) { await route();if (!dialog.open) main.focus(); } });
boot().catch(error=>{ main.textContent=error.message; });
