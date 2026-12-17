import {paperSizes,pageRule,renderPrintLayout,doseTimes,printMedicineDirections,printDesigns,thermalSize} from '/print-layouts.js';
import {templates,templateKind,templateSizes,sampleTemplate} from '/print-samples.js';
import {barcodeSvg} from '/barcode.js';

const paths = {
  logo:'<path d="M9 4h6v5h5v6h-5v5H9v-5H4V9h5z"/>',
  dashboard:'<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  cart:'<circle cx="9" cy="20" r="1"/><circle cx="18" cy="20" r="1"/><path d="M2 4h3l3 12h11l2-8H6"/>',
  box:'<path d="m12 3 9 5v8l-9 5-9-5V8l9-5Z M3 8l9 5 9-5m-9 5v8m-4-15 9 5"/>',
  truck:'<path d="M3 5h12v12H3zm12 5h4l3 4v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>',
  wallet:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M16 10h5v4h-5a2 2 0 0 1 0-4Z"/>',
  users:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v2m2-15a3 3 0 0 1 0 6m4 9v-2a4 4 0 0 0-3-4"/>',
  store:'<path d="M4 10v10h16V10M3 10l2-6h14l2 6M3 10a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M10 20v-5h4v5"/>',
  chevron:'<path d="m9 18 6-6-6-6"/>', down:'<path d="m6 9 6 6 6-6"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4m8-4v4M3 10h18"/>',
  receipt:'<path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3Zm3 5h6m-6 4h6"/>',
  stack:'<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
  alert:'<path d="M10.3 4.2 2.8 17a1.4 1.4 0 0 0 1.2 2h16a1.4 1.4 0 0 0 1.2-2L13.7 4.2a2 2 0 0 0-3.4 0ZM12 9v4m0 3h.01"/>',
  trend:'<path d="m3 17 6-6 4 4 7-8m-6 0h6v6"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  search:'<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 5 5"/>',
  close:'<path d="m6 6 12 12M18 6 6 18"/>',
  menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
  edit:'<path d="m4 16-1 5 5-1L20 8l-4-4L4 16ZM13 7l4 4"/>',
  print:'<path d="M6 9V3h12v6M6 17H3v-7h18v7h-3M6 14h12v7H6z"/>',
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  check:'<path d="m5 12 4 4L19 6"/>',
  refresh:'<path d="M20 7v5h-5M4 17v-5h5m-4-2a7 7 0 0 1 12-4l3 4M4 14l3 4a7 7 0 0 0 12-4"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon:'<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/>',
  pill:'<path d="M7 5a5 5 0 0 1 7 0l5 5a5 5 0 0 1-7 7l-5-5a5 5 0 0 1 0-7Zm2.5 9.5 7-7"/>'
};
const icon = (name, size=20) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name] || ''}</svg>`;
const navigation = [
  ['Dashboards',[['dashboard','Sales dashboard','dashboard'],['inventory-dashboard','Inventory dashboard','stack']]],
  ['Operations',[['sales','Sales','cart'],['inventory','Inventory','box'],['purchases','Purchases','truck'],
    ['finance','Income & expenses','wallet'],['reports','Reports','trend']]],
  ['Contacts',[['customers','Customers','users'],['suppliers','Suppliers','store']]],
  ['Administration',[['users','Users & roles','users'],['activity','Activity log','clock'],['settings','Pharmacy settings','store']]]
];
const nav = navigation.flatMap(([,items])=>items);
const main = document.querySelector('#main');
const dialog = document.querySelector('#dialog');
const local = new Intl.NumberFormat('en-PK',{maximumFractionDigits:2});
const cash = amount => 'Rs ' + local.format(amount/100);
const fmt = new Intl.NumberFormat('en-PK');
const dateLabel = (day, options={day:'numeric',month:'short',year:'numeric'}) => new Date(day.slice(0,10)+'T12:00:00Z').toLocaleDateString('en-PK',{...options,timeZone:'UTC'});
const shiftDay = (day,offset) => {const date=new Date(day+'T12:00:00Z'); date.setUTCDate(date.getUTCDate()+offset);return date.toISOString().slice(0,10);};
const timeLabel = stamp => new Date(stamp).toLocaleTimeString('en-PK',{hour:'numeric',minute:'2-digit',timeZone:'Asia/Karachi'});
const orderNo = id => 'SO-' + String(id).padStart(4,'0');
const statusLabels = {picking:'To pick',ready:'Ready for payment',credit:'On account',paid:'Paid',cancelled:'Cancelled'};
const financeHeads = {income:'Income',expense:'Expense',equity:'Equity / capital'};
const methodField = (name='method') => `<div class="payment-fields">
  <label><span>Payment method</span><select name="${name}" aria-label="Payment method" required>
  <option>Cash</option><option>Card</option><option>Bank transfer</option><option>Mobile wallet</option></select></label>
  <div class="bank-choice" hidden><label>Bank<select name="bank_id" aria-label="Bank" disabled>
    ${option('',data.banks.length?'Choose the bank':'Ask an administrator to add a bank')}${data.banks.map(bank=>option(bank.id,bank.name)).join('')}
  </select></label></div></div>`;
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const invoiceOrigin = name => `<span class="invoice-origin">Entered by <strong>${esc(name || 'Unavailable')}</strong></span>`;
const formData = form => Object.fromEntries(new FormData(form));
const badge = (type,label) => `<span class="badge ${type}"><i></i>${esc(label)}</span>`;
const btn = (label,image,attrs='',style='secondary') => `<button type="button" class="btn ${style}" ${attrs}>${image?icon(image,17):''}${label}</button>`;
const textField = (name,label,value='',options='') => `<label>${label}<input name="${name}" value="${esc(value)}" ${options}></label>`;
const option = (value,name,selected=false) => `<option value="${esc(value)}" ${selected?'selected':''}>${esc(name)}</option>`;
const searchBox = (placeholder,label='Search') => `<label class="searchbox">${icon('search',17)}<input id="filter" value="${esc(filter)}" placeholder="${placeholder}" aria-label="${label}"></label>`;
const currentTheme = () => document.documentElement.dataset.theme==='dark'?'dark':'light';
const themeButton = () => {
  const dark=currentTheme()==='dark';
  return `<button type="button" class="icon-btn theme-toggle" data-action="theme" aria-label="${dark?'Switch to light theme':'Switch to dark theme'}" title="${dark?'Light theme':'Dark theme'}">${icon(dark?'sun':'moon',18)}</button>`;
};
function applyTheme(theme, remember=true) {
  document.documentElement.dataset.theme=theme;
  if (remember) { try { localStorage.setItem('pharmadesk-theme',theme); } catch {} }
  document.querySelectorAll('.theme-toggle').forEach(button=>{ button.outerHTML=themeButton(); });
}
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',event=>{
  let saved=null; try { saved=localStorage.getItem('pharmadesk-theme'); } catch {}
  if (!saved) applyTheme(event.matches?'dark':'light',false);
});
const action = (name,id) => `data-action="${name}"${id==null?'':` data-id="${id}"`}`;
const table = (headers,body,empty='No records to show.') => `<div class="table-scroll"><table><thead><tr>${headers.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${body || `<tr><td colspan="${headers.length}" class="empty">${empty}</td></tr>`}</tbody></table></div>`;

let data;
let page = 'dashboard';
let filter = '';
let salesTab = 'active';
let inventoryTab = 'all';
let inventoryCategory = '';
let inventoryView = 'batches';
let financeTab = 'all';
let chartPeriod = 7;
let queueTab = '';
let queueSearch = '';
let stockAlertsTab = 'low';
let toastTimer;
let requestInProgress = false;
let printPreparing = false;
let dialogOrigin;
let pharmacyProfile;
let stateSequence = 0;
let activitySequence = 0;
let activityTimer;
let reportType = 'sales';
let reportSequence = 0;
let appliedReportDownload;
const reportFilters = {};
const isAdmin = () => data?.user.role==='admin';
// Plan modules: the server enforces them; here unavailable buttons and report tabs are hidden.
const REPORT_NEEDS = {sales:['reports'],inventory:['reports'],purchases:['reports','purchases'],
  'sales-returns':['reports','returns'],'purchase-returns':['reports','purchases','returns'],'profit-loss':['profit_loss']};
const ACTION_NEEDS = {'new-purchase':['purchases'],'edit-purchase-draft':['purchases'],'receive-item':['purchases'],'go-purchases':['purchases'],'new-supplier':['purchases'],
  'purchase-returns':['returns'],'sale-returns':['returns'],'new-expense':['finance'],'new-income':['finance'],'new-capital':['finance'],
  'open-sale-returns':['returns'],'new-open-return':['returns'],
  'go-finance':['finance'],'finance-accounts':['finance'],'new-finance-account':['finance'],'add-bank':['finance'],
  'cash-opening':['finance'],'add-cash-drawer':['finance'],'fund-transfer':['finance'],'voucher-templates':['finance'],'post-voucher':['finance'],'bulk-products':['import'],'print-labels':['barcodes'],
  'report-sales':REPORT_NEEDS.sales,'report-inventory':REPORT_NEEDS.inventory,
  'report-sales-returns':REPORT_NEEDS['sales-returns'],'report-purchase-returns':REPORT_NEEDS['purchase-returns']};
const has = (...modules) => !data?.modules || modules.every(module=>data.modules.includes(module));
const staffRight=key=>isAdmin()||data?.staff_rights?.includes(key);
const ACTION_RIGHTS={'new-sale':'orders','new-customer':'customers','edit-contact':'customers','cancel-order':'cancelled'};
const allowedAction = name => (!ACTION_NEEDS[name] || has(...ACTION_NEEDS[name]))&&
  (!ACTION_RIGHTS[name]||staffRight(ACTION_RIGHTS[name]));
const visibleReportTypes = () => reportTypes.filter(([type])=>has(...(REPORT_NEEDS[type]||['reports'])));
function stripUnavailable(root) {
  if (root.dataset?.action && !allowedAction(root.dataset.action)) { root.remove(); return; }
  for (const element of root.querySelectorAll('[data-action]')) if (!allowedAction(element.dataset.action)) element.remove();
}
new MutationObserver(changes=>{
  for (const change of changes) for (const node of change.addedNodes) if (node.nodeType===1) stripUnavailable(node);
}).observe(document.body,{childList:true,subtree:true});
const isStockroom = () => data?.user.role==='stockroom';
const canCreateSale = () => staffRight('orders');
const canPick = () => staffRight('ready');
const canPay = () => staffRight('paid');
const awaitingApproval=order=>order.controlled_review&&!order.controlled_review.approved_at&&['picking','ready'].includes(order.status);
const orderStatusBadge=order=>awaitingApproval(order)?badge('picking','Awaiting pharmacist approval'):badge(order.status,statusLabels[order.status]);
const roleDetails = {
  admin:'Manage staff, sales, inventory, purchases, contacts and finances.',
  sales:'Create orders, cancel orders awaiting picking and manage customers.',
  stockroom:'View stock and reserved batches, pick orders and mark them ready.',
  cashier:'View ready orders, record payment and print receipts.'
};
const salesTabs = {
  admin:['active','picking','ready','credit','paid','completed','cancelled'],
  sales:['active','picking','ready','credit','paid','completed','cancelled'],
  stockroom:['picking','ready'], cashier:['ready','paid']
};

function pageFromHash() {
  const next = location.hash.slice(1);
  return data.pages.includes(next) ? next : data.pages[0];
}

let requestedBranch=new URLSearchParams(location.search).get('branch');

function branchApi(path) {
  if (requestedBranch===null) return path;
  const url=new URL(path,location.origin);
  url.searchParams.set('branch',requestedBranch);
  return url.pathname+url.search;
}

function chooseBranch(branch) {
  if (requestInProgress||printPreparing||String(branch)===String(data?.branch?.id)) return;
  const url=new URL(location.href);
  url.searchParams.set('branch',branch);
  url.hash='#dashboard';
  location.assign(url);
}

async function refresh() {
  const sequence = ++stateSequence;
  const response = await fetch(branchApi('/api/state?workspace=1'));
  if (sequence !== stateSequence) return;
  if (response.status===401) {
    await loadSession();
    return;
  }
  if (response.status===403) {
    const problem = await response.json();
    if (problem.subscription) { renderSuspended(problem); return; }
    if (problem.branch_unavailable&&requestedBranch!==null) {
      requestedBranch=null;
      const url=new URL(location.href);
      url.searchParams.delete('branch');
      history.replaceState(null,'',url);
      return refresh();
    }
  }
  if (!response.ok) throw new Error('Could not load pharmacy data.');
  const next = await response.json();
  if (sequence !== stateSequence) return;
  if (!data||data.user.id!==next.user.id||data.user.role!==next.user.role||data.pharmacy?.slug!==next.pharmacy?.slug) {
    salesTab=salesTabs[next.user.role][0];
    historyList=null;
  }
  data = next;
  if (data.branch) requestedBranch=String(data.branch.id);
  for (const records of Object.values(openedRecords)) records.clear();
  attachCatalog();
  if (data.pharmacy) knownPharmacy = data.pharmacy;
  page = pageFromHash();
  if (location.hash && location.hash!=='#'+page) history.replaceState(null,'','#'+page);
  document.body.classList.remove('signed-out');
  render();
}

let catalogueCache;
let catalogueRequest;
const needsCatalogue=new Set(['inventory','inventory-dashboard','reports']);
const workspaceLists={sales:'orders',purchases:'purchases',finance:'ledger'};
let historyList;
let historyRequest=0;
const openedRecords={orders:new Map(),purchases:new Map()};

function catalogueKey() {
  return data&&[data.pharmacy?.slug,data.branch?.id,data.user.id,data.user.role,data.today,data.catalog_revision,
    (data.sale_price_bases||[]).map(basis=>basis.key).join(',')].join('/');
}

function attachCatalog() {
  if (catalogueCache?.key!==catalogueKey()) return;
  data.products=catalogueCache.products;
  data.batches=catalogueCache.batches;
}

async function workspaceGet(path,query={}) {
  const response=await fetch(branchApi(`/api/${path}?`+new URLSearchParams(query)));
  const result=await response.json();
  if (!response.ok) throw new Error(result.error||'Could not load this workspace data.');
  return result;
}

async function ensureCatalogue() {
  if (!data||data.user.role==='cashier') return;
  const key=catalogueKey();
  if (catalogueCache?.key===key) {attachCatalog();return;}
  if (catalogueRequest?.key===key) return catalogueRequest.promise;
  async function collect(kind) {
    const result=[];
    let after=0;
    do {
      const page=await workspaceGet('workspace-catalog',{kind,after});
      result.push(...page.rows);
      after=page.next;
      if (catalogueKey()!==key) return [];
    } while(after);
    return result;
  }
  const promise=Promise.all([collect('products'),data.user.role==='sales'?[]:collect('batches')]).then(([products,batches])=>{
    if (catalogueKey()!==key) return;
    const compare=new Intl.Collator().compare;
    products.sort((a,b)=>compare(a.name,b.name)||a.id-b.id);
    batches.sort((a,b)=>a.expiry.localeCompare(b.expiry)||a.id-b.id);
    catalogueCache={key,products,batches};
    attachCatalog();
    if (needsCatalogue.has(page)) render();
  }).finally(()=>{if (catalogueRequest?.key===key) catalogueRequest=null;});
  catalogueRequest={key,promise};
  return promise;
}

async function requireCatalogue() {
  const owner=data;
  try {
    await ensureCatalogue();
    return data?.user.id===owner?.user.id&&data?.pharmacy?.slug===owner?.pharmacy?.slug;
  } catch(error) { toast(error.message);return false; }
}

function historyKey() {
  if (!workspaceLists[page]) return '';
  return [page,filter.trim(),page==='sales'?salesTab:page==='finance'&&financeTab!=='all'?financeTab:''].join('\n');
}

function historyRows(kind) {
  return historyList?.kind===kind&&historyList.key===historyKey()&&historyList.rows?historyList.rows:data[kind];
}

function historyControls(kind) {
  if (historyList?.kind!==kind||historyList.key!==historyKey()) return '';
  const {position,next}=historyList;
  return position||next?`<div class="list-toolbar" aria-label="History pages">
    ${position?btn('Newer records',null,action('newer-history'),'small'):''}
    ${next?btn('Older records',null,action('older-history'),'small'):''}</div>`:'';
}

function refreshHistory(direction=0) {
  const kind=workspaceLists[page];
  if (!kind) return;
  const key=historyKey();
  if (historyList?.key!==key) historyList={kind,key,position:0,cursors:[0],rows:null};
  const list=historyList;
  if (direction===1&&list.next) {
    list.cursors[++list.position]=list.next;
  } else if (direction===-1&&list.position) list.position--;
  if (!direction&&list.requested===stateSequence) return;
  list.requested=stateSequence;
  const sequence=++historyRequest;
  const status=page==='sales'?salesTab:page==='finance'&&financeTab!=='all'?financeTab:'';
  const before=list.cursors[list.position];
  workspaceGet('workspace-list',{kind,status,q:filter.trim(),...(before?{before}:{})}).then(result=>{
    if (sequence!==historyRequest||historyList!==list||historyKey()!==key) return;
    Object.assign(list,result);
    render();
  }).catch(error=>{
    if (sequence===historyRequest&&historyKey()===key) toast(error.message);
  });
}

function workspaceRecord(kind,id) {
  return data[kind].find(item=>item.id===id)||openedRecords[kind]?.get(id)||historyRows(kind).find(item=>item.id===id);
}

async function fetchWorkspaceRecord(kind,id,open) {
  const owner=data;
  const current=dialog.open?dialog.querySelector('form'):null;
  try {
    const result=await workspaceGet('workspace-list',{kind,id});
    const record=result.rows[0];
    if (data?.pharmacy?.slug!==owner.pharmacy?.slug||data?.branch?.id!==owner.branch?.id||data?.user.id!==owner.user.id) return;
    if (current?!current.isConnected||!dialog.open:dialog.open) return;
    if (!record) return toast('This document is unavailable.');
    openedRecords[kind].set(id,record);
    open(id);
  } catch(error) { toast(error.message); }
}

async function post(path,payload={}) {
  const response = await fetch(branchApi('/api/'+path),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error);
    error.status = response.status;
    error.details = result;
    throw error;
  }
  return result;
}

let knownPharmacy = null;

function pharmacyPrefill() {
  const fromLink = new URLSearchParams(location.search).get('pharmacy');
  if (fromLink) return fromLink.trim().toLowerCase();
  if (knownPharmacy) return knownPharmacy.slug;
  try { return localStorage.getItem('pharmadesk-pharmacy') || ''; } catch { return ''; }
}

function longDate(value) {
  return dateLabel(value,{day:'numeric',month:'long',year:'numeric'});
}

function subscriptionNotice(subscription, admin) {
  if (!subscription) return '';
  const {state,days_left:left,paid_until:end,grace_until:grace,reminder_days:remind} = subscription;
  const help = [subscription.payment_instructions,subscription.support_contact?'Contact: '+subscription.support_contact:'']
    .filter(Boolean).map(line=>`<p>${esc(line)}</p>`).join('');
  if (state==='expired') return `<div class="subscription-banner locked" role="alert"><strong>Your subscription has expired.</strong>
    <p>You can still view your records, but sales and changes are paused until payment is received.</p>${help}</div>`;
  if (state==='grace') return `<div class="subscription-banner due" role="alert"><strong>Payment due: your subscription ended on ${esc(longDate(end))}.</strong>
    <p>Renew by ${esc(longDate(grace))} to keep making sales without interruption.</p>${help}</div>`;
  if (admin && left<=remind) {
    const days = left===0?'today':left===1?'tomorrow':`in ${left} days`;
    return `<div class="subscription-banner" role="status"><strong>${state==='trial'?'Your free trial ends':'Your subscription renews'} ${days} (${esc(longDate(end))}).</strong>${help}</div>`;
  }
  return '';
}

function renderSuspended(problem) {
  clearWorkspace();
  const subscription = problem.subscription || {};
  main.innerHTML = `<section class="auth-card panel">
    <div class="auth-brand"><span class="brand-mark">${icon('logo',23)}</span><strong>Pharmadesk</strong>${themeButton()}</div>
    <h1>Account suspended</h1>
    <p>${esc(problem.error||'This pharmacy account is suspended.')}</p>
    ${subscription.suspend_reason?`<p class="detail-note">${esc(subscription.suspend_reason)}</p>`:''}
    ${subscription.support_contact?`<p>Contact: ${esc(subscription.support_contact)}</p>`:''}
    <div class="auth-form"><button type="button" class="btn" ${action('sign-out')}>Sign out</button></div>
  </section>`;
}

function clearWorkspace() {
  stateSequence++;
  data=undefined;
  pharmacyProfile=undefined;
  filter='';
  queueTab='';
  queueSearch='';
  stockAlertsTab='low';
  inventoryCategory='';
  activitySequence++;
  reportSequence++;
  appliedReportDownload=undefined;
  for (const key of Object.keys(reportFilters)) delete reportFilters[key];
  dialogOrigin=null;
  dialog.close();
  dialog.replaceChildren();
  document.body.classList.remove('nav-open');
  document.body.classList.add('signed-out');
  document.querySelector('#sidebar').replaceChildren();
  document.querySelector('#topbar').replaceChildren();
  document.querySelector('#subscription-banner').replaceChildren();
  document.querySelector('#print-receipt').replaceChildren();
  document.querySelector('#toast').classList.remove('visible');
  main.replaceChildren();
}

function renderAuth(setup=false, setupCode=false) {
  clearWorkspace();
  const pharmacyId = pharmacyPrefill();
  main.innerHTML = `<section class="auth-card panel">
    <div class="auth-brand"><span class="brand-mark">${icon('logo',23)}</span><strong>Pharmadesk</strong>${themeButton()}</div>
    <h1>${setup?'Create your administrator account':'Sign in to Pharmadesk'}</h1>
    <p>${setup?'Set up the first account to manage your pharmacy and add staff.':'Use the pharmacy ID and staff account given to you.'}</p>
    <form class="auth-form">
      ${setup?'':textField('pharmacy','Pharmacy ID',pharmacyId,'required minlength="3" maxlength="30" autocomplete="organization" autocapitalize="none" spellcheck="false"')}
      ${setup?textField('name','Full name','','required maxlength="80" autocomplete="name"'):''}
      ${textField('username','Username','','required minlength="3" maxlength="32" autocomplete="username" autocapitalize="none" spellcheck="false"')}
      ${textField('password','Password','','required maxlength="128" type="password" '+(setup?'minlength="10" autocomplete="new-password"':'autocomplete="current-password"'))}
      ${setup?'<small>Use at least 10 characters.</small>':''}
      ${setup&&setupCode?textField('setup_code','Setup code','','required maxlength="100" autocomplete="off" spellcheck="false"'):''}
      <p class="form-error" role="alert"></p>
      <button type="submit" class="btn primary">${setup?'Create account':'Sign in'}</button>
    </form>
  </section>`;
  const authForm=main.querySelector('form');
  const first=authForm.elements.name||(!pharmacyId&&authForm.elements.pharmacy)||authForm.elements.username;
  first.focus();
  authForm.addEventListener('submit',async event=>{
    event.preventDefault();
    const form=event.currentTarget;
    const button=form.querySelector('[type="submit"]');
    const error=form.querySelector('.form-error');
    error.textContent='';
    button.disabled=true;
    try {
      const fields = formData(form);
      await post(setup?'setup':'login',fields);
      if (fields.pharmacy) { try { localStorage.setItem('pharmadesk-pharmacy',fields.pharmacy.trim().toLowerCase()); } catch {} }
      requestedBranch=null;
      if (location.search) history.replaceState(null,'',location.pathname+location.hash);
      await refresh();
      main.focus();
    } catch (problem) {
      error.textContent=problem.message;
      if (setup && problem.status===409) await loadSession();
    } finally {
      button.disabled=false;
    }
  });
}

async function loadSession() {
  const response=await fetch('/api/session');
  if (!response.ok) throw new Error('Could not load the pharmacy workspace.');
  const session=await response.json();
  if (session.pharmacy) knownPharmacy = session.pharmacy;
  if (session.user) await refresh();
  else renderAuth(false);
}

async function signOut() {
  if (requestInProgress) return;
  requestInProgress=true;
  try {
    await post('logout');
    renderAuth(false);
  } catch(error) {
    toast(error.message);
  } finally {
    requestInProgress=false;
  }
}

async function submit(path, payload, message, after, afterWrite) {
  if (requestInProgress) return;
  requestInProgress = true;
  const form = dialog.querySelector('form');
  const buttons = form?.querySelectorAll('[type="submit"]') || [];
  const error = dialog.querySelector('.form-error');
  if (error) error.textContent = '';
  for (const button of buttons) button.disabled = true;
  try {
    const result = await post(path,payload);
    afterWrite?.();
    dialog.close();
    toast(message);
    try {
      await refresh();
      if (after && data) after(result);
    } catch {
      toast('Saved. Refresh the workspace to see the update.');
    }
  } catch (problem) {
    if (problem.status===401) await loadSession();
    else if (error) { error.textContent = problem.message; error.focus(); }
    else toast(problem.message);
  } finally {
    requestInProgress = false;
    for (const button of buttons) button.disabled = false;
  }
}

function toast(message) {
  const slot = document.querySelector('#toast');
  slot.textContent = message;
  slot.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(()=>slot.classList.remove('visible'),4200);
}

function renderNav() {
  const pending = data.orders.filter(o=>o.status===(data.user.role==='cashier'?'ready':'picking')).length;
  const initials=data.user.name.split(/\s+/).slice(0,2).map(word=>word[0]).join('').toUpperCase();
  document.querySelector('#sidebar').innerHTML = `<a class="brand" href="#${data.pages[0]}"><span class="brand-mark">${icon('logo',23)}</span><span>Pharmadesk<small>${esc(data.pharmacy?.name||'Pharmacy workspace')}</small></span></a>
    ${navigation.map(([title,items])=>group(title,items)).join('')}
    <div class="sidebar-bottom"><div class="store-mark">${icon('store',18)}</div><div><strong>${esc(data.pharmacy_name)}</strong><small>Retail pharmacy · PKR</small></div></div>`;
  const label=nav.find(item=>item[0]===page)[1];
  const branchControl=data.branches?.length>1?
    `<label class="branch-picker"><span class="sr-only">Active branch</span><select id="branch-picker" aria-label="Active branch">
      ${data.branches.map(branch=>option(branch.id,branch.name,branch.id===data.branch.id)).join('')}</select></label>`:
    data.branch?.id?`<span class="active-branch">${esc(data.branch.name)}</span>`:'';
  document.querySelector('#topbar').innerHTML = `<div class="breadcrumbs"><button class="icon-btn mobile-menu" ${action('menu')} aria-label="Toggle navigation" aria-expanded="${document.body.classList.contains('nav-open')}">${icon('menu')}</button><span class="crumb-root">Workspace</span>${icon('chevron',14)}<strong>${label}</strong>${branchControl}</div><div class="top-right"><button class="quick-find-button" ${action('quick-find')} aria-label="Quick find" aria-keyshortcuts="Control+K Meta+K">${icon('search',16)}<span>Quick find</span><kbd>Ctrl K</kbd></button><button class="icon-btn shortcut-help" ${action('keyboard-help')} aria-label="Keyboard shortcuts" title="Keyboard shortcuts (?)">?</button><span class="date-chip">${icon('calendar',16)}${dateLabel(data.today,{weekday:'short',day:'numeric',month:'short',year:'numeric'})}</span>${themeButton()}<span class="top-divider"></span><button class="account-button" ${action('account')} aria-label="My account"><span class="avatar">${esc(initials)}</span><span class="account-summary"><strong>${esc(data.user.name)}</strong><small>${esc(data.roles[data.user.role])}</small></span>${icon('down',14)}</button></div>`;
  function group(title,items) {
    const visible=items.filter(([route])=>data.pages.includes(route));
    return visible.length?`<div class="nav-group"><div class="nav-label">${title}</div>${visible.map(link).join('')}</div>`:'';
  }
  function link([route,label,img]) {
    return `<a href="#${route}" class="nav-link ${route===page?'selected':''}" ${route===page?'aria-current="page"':''}>${icon(img,19)}<span>${label}</span>${route==='sales'&&pending?`<small>${pending}</small>`:''}</a>`;
  }
}

function heading(title, description, button='') {
  return `<div class="page-heading"><div><h1>${title}</h1><p>${description}</p></div>${button}</div>`;
}

function tabs(active, pairs, type) {
  return `<div class="tabs" aria-label="${type} filters">${pairs.map(([key,label])=>`<button type="button" aria-pressed="${key===active}" class="${key===active?'active':''}" data-tab="${type}" data-value="${key}">${label}</button>`).join('')}</div>`;
}

function dashboardHeader(title, primary, active) {
  const switcher=data.pages.includes('inventory-dashboard')?`<div class="dashboard-switch" aria-label="Switch dashboard">
    <a href="#dashboard" ${active==='sales'?'aria-current="page"':''}>Sales</a>
    <a href="#inventory-dashboard" ${active==='inventory'?'aria-current="page"':''}>Inventory</a></div>`:'';
  return `<div class="workbench-header"><div><h1>${title}</h1>
    <p>${active==='sales'?'Orders, handoffs and payments':'Stock levels, expiry and receiving'}</p></div>
    <div class="heading-actions">${switcher}${primary}</div></div>`;
}

function dashboardPanel(title, content, tools='', extra='') {
  return `<section class="panel workbench-panel ${extra}"><div class="panel-head workbench-panel-head">
    <h2>${title}</h2>${tools}</div>${content}</section>`;
}

function dashboardTile(label, value, detail, image, color, attrs) {
  return `<button type="button" class="panel dashboard-tile" ${attrs}>
    <span class="tile ${color}">${icon(image,17)}</span><span class="dashboard-tile-info">
    <span class="dashboard-tile-label">${label}</span><strong>${value}</strong><small>${detail}</small></span>
    ${icon('chevron',14)}</button>`;
}

function shortcutGrid(shortcuts) {
  return `<div class="shortcut-grid">${shortcuts.map(([label,image,task])=>
    `<button type="button" ${action(task)}>${icon(image,17)}<span>${label}</span>${icon('chevron',13)}</button>`).join('')}</div>`;
}

function dashboard() {
  const role=data.user.role;
  const picking=data.orders.filter(order=>order.status==='picking');
  const ready=data.orders.filter(order=>order.status==='ready');
  const completed=data.orders.filter(order=>order.completed_at?.startsWith(data.today));
  const paidToday=data.orders.filter(order=>order.paid_at?.startsWith(data.today));
  const defaultQueue=role==='cashier'?'ready':role==='stockroom'?'picking':'all';
  const primary=canCreateSale()?btn('New sale','plus',action('new-sale'),'primary'):
    btn(role==='cashier'?'Cash counter':'Picking queue',role==='cashier'?'wallet':'box',
      action(role==='cashier'?'sales-ready':'sales-picking'),'primary');
  const tiles=[];
  if (isAdmin()) tiles.push(dashboardTile('Collected today',cash(salesCollections()[data.today]||0),'Net of recorded refunds','wallet','violet',action('report-sales')));
  const finished=role==='cashier'?paidToday:completed;
  if (!isStockroom()) tiles.push(dashboardTile(role==='cashier'?'Paid today':'Completed today',fmt.format((role==='cashier'?data.queue_counts?.paid_today:data.queue_counts?.completed_today)??finished.length),
    role==='cashier'?'Recorded payments':'Completed orders','receipt','blue',action('sales-completed')));
  if (role!=='cashier') tiles.push(dashboardTile('To pick',fmt.format(data.queue_counts?.picking??picking.length),'Awaiting stockroom','box','amber',action('desk-picking')));
  tiles.push(dashboardTile('Ready for payment',fmt.format(data.queue_counts?.ready??ready.length),'At the cash counter','check','mint',action('desk-ready')));
  const shortcuts=[];
  if (canCreateSale()) shortcuts.push(['Add customer','users','new-customer'],['Customers','users','go-customers']);
  if (isAdmin()) shortcuts.push(['Sales report','trend','report-sales'],['Sales returns report','refresh','report-sales-returns'],
    ['Add expense','wallet','new-expense'],['Income & expenses','wallet','go-finance']);
  if (!canCreateSale()) shortcuts.push(['Open sales list','receipt','go-sales']);
  if (isStockroom()) shortcuts.push(['Inventory dashboard','stack','go-inventory-dashboard'],['Browse inventory','box','go-inventory']);
  if (role==='cashier') shortcuts.push(['Paid orders','check','sales-completed']);
  if (isAdmin()) shortcuts.push(['Branches','store','branch-overview']);
  if (data.can_close_cash&&has('finance')) shortcuts.push(['Close cash shift','wallet','cash-closing']);
  if (data.voucher_templates?.length) shortcuts.push(['Post cash voucher','wallet','post-voucher']);
  const recent=[...data.orders].filter(order=>order.completed_at).sort((a,b)=>b.completed_at.localeCompare(a.completed_at) || b.id-a.id);
  const finance=isAdmin()?dashboardPanel('Collections',chart(),
    `<label class="select-wrap"><span class="sr-only">Sales period</span><select id="period">
    ${[7,14,30].map(days=>option(days,`Last ${days} days`,days===chartPeriod)).join('')}</select></label>`,'collections-panel'):'';
  return dashboardHeader('Sales dashboard',primary,'sales')+
    `<section class="workbench-metrics" aria-label="Sales indicators">${tiles.join('')}</section>
    <div class="workbench-grid">
      <div class="workbench-column">
        ${salesQueue(defaultQueue,picking,ready)}
        ${!isStockroom()?dashboardPanel('Recent completed orders',dashboardOrders(recent.slice(0,5),'No completed orders yet.'),
          btn('View completed','arrow',action('sales-completed'),'small')):''}
      </div>
      <div class="workbench-column">
        ${finance}
        ${dashboardPanel('Quick actions',shortcutGrid(shortcuts))}
        ${isAdmin()&&has('finance')?dashboardCash():''}
      </div>
    </div>`;
}

function salesQueue(fallback,picking,ready) {
  const active=queueTab||fallback;
  const choices=[];
  if (!['cashier','stockroom'].includes(data.user.role)) choices.push(['all',`All ${picking.length+ready.length}`]);
  if (data.user.role!=='cashier') choices.push(['picking',`To pick ${picking.length}`]);
  choices.push(['ready',`Cash counter ${ready.length}`]);
  const orders=(active==='picking'?picking:active==='ready'?ready:[...picking,...ready])
    .filter(order=>[orderNo(order.id),order.customer,...order.lines.map(line=>line.name)]
      .some(value=>value.toLowerCase().includes(queueSearch.trim().toLowerCase())))
    .sort((a,b)=>a.created.localeCompare(b.created)||a.id-b.id);
  const view=active==='picking'?'sales-picking':active==='ready'?'sales-ready':'sales-active';
  const empty={picking:'No orders are waiting to be picked.',ready:'No orders are ready for payment.',all:'New orders will appear here until checkout.'}[active];
  return dashboardPanel('Order queue',`<div class="queue-toolbar">${tabs(active,choices,'queue')}
    <label class="searchbox">${icon('search',15)}<input id="queue-search" value="${esc(queueSearch)}"
      aria-label="Search order queue" placeholder="Order, customer, or item"></label></div>
    ${dashboardOrders(orders.slice(0,8),queueSearch?'No orders match your search.':empty)}`,
    btn(orders.length>8?`View all ${orders.length}`:'View sales','arrow',action(view),'small'),'queue-panel');
}

function dashboardOrders(orders, empty) {
  const headers=['Order','Customer','Status',...(isStockroom()?[]:['Total']),''];
  return `<div class="workbench-orders">${table(headers,orders.map(order=>{
    const picking=order.status==='picking'&&canPick()&&!awaitingApproval(order);
    const paying=order.status==='ready'&&canPay()&&!awaitingApproval(order);
    return `<tr><td class="primary-cell">${orderNo(order.id)}<small class="mobile-customer">${esc(order.customer)}</small><small class="cell-sub order-byline">
      ${timeLabel(order.created)}${order.entered_by?` · ${esc(order.entered_by)}`:''}</small></td>
      <td>${esc(order.customer)}</td><td>${orderStatusBadge(order)}</td>
      ${isStockroom()?'':`<td class="primary-cell nowrap">${cash(order.total)}</td>`}
      <td class="right">${btn(picking?'Prepare':paying?'Checkout':'View',null,action('order',order.id),
        picking||paying?'small workbench-cta':'small')}</td></tr>`;
  }).join(''),empty)}</div>`;
}

function dashboardCash() {
  const drawers=data.cash_accounts.filter(account=>account.kind==='cash');
  const banks=data.cash_accounts.filter(account=>account.kind==='bank');
  const bankValue=banks.length?cash(banks.reduce((sum,bank)=>sum+bank.balance,0)):'No banks added';
  return dashboardPanel('Cash & bank',`<div class="workbench-balances"><div><span>Cash available</span>
    <strong>${drawers.some(drawer=>drawer.balance===null)?'Set opening cash':cash(drawers.reduce((sum,drawer)=>sum+drawer.balance,0))}</strong></div>
    <div><span>Bank available</span><strong>${bankValue}</strong></div></div>`,
    btn('Manage','arrow',action('go-finance'),'small'));
}

function inventoryDashboard() {
  const products=data.products;
  const productNames=new Map(products.map(item=>[item.id,item]));
  const low=products.filter(item=>item.available<=item.reorder).sort((left,right)=>left.available-right.available||left.name.localeCompare(right.name));
  const days=data.expiry_alert_days??60;
  const horizon=shiftDay(data.today,days);
  const stocked=data.batches.filter(batch=>batch.quantity>0);
  const expiring=stocked.filter(batch=>batch.expiry>=data.today&&batch.expiry<=horizon);
  const expired=stocked.filter(batch=>batch.expiry<data.today);
  const totals=products.reduce((sum,item)=>sum+item.available,0);
  const primary=isAdmin()?btn('Receive stock','plus',action('new-purchase'),'primary'):
    btn('Picking queue','cart',action('sales-picking'),'primary');
  const shortcuts=isAdmin()?[
    ['Add product','plus','new-product'],['Bulk import','stack','bulk-products'],
    ['Categories','box','inventory-categories'],['Supplier invoices','truck','go-purchases'],
    ['Inventory report','trend','report-inventory'],['Purchase returns','refresh','report-purchase-returns']
  ]:[['Browse inventory','box','go-inventory'],['Picking queue','cart','sales-picking'],
    ['Low stock','alert','view-low-stock'],['Expiring batches','clock','view-expiring-stock']];
  return dashboardHeader('Inventory dashboard',primary,'inventory')+
    `<section class="workbench-metrics" aria-label="Inventory indicators">
      ${dashboardTile('Catalogue',fmt.format(products.length),`${data.inventory_categories.length} categories`,'box','violet',action('go-inventory'))}
      ${dashboardTile('Available units',fmt.format(totals),'Unexpired and unreserved','stack','blue',action('go-inventory'))}
      ${dashboardTile('Low stock',fmt.format(low.length),`${low.filter(item=>item.available===0).length} out of stock`,'alert','amber',action('desk-low-stock'))}
      ${dashboardTile('Expiry alerts',fmt.format(expiring.length+expired.length),`${expired.length} expired · ${expiring.length} within ${days} days`,'clock','mint',action(expired.length?'desk-expired-stock':'desk-expiring-stock'))}
    </section>
    <div class="workbench-grid">
      <div class="workbench-column">
        ${inventoryAlerts(low,expiring,expired,productNames)}
        ${dashboardPanel('Stock by category',dashboardCategories(products),btn('All inventory','arrow',action('go-inventory'),'small'))}
      </div>
      <div class="workbench-column">
        ${dashboardPanel('Quick actions',shortcutGrid(shortcuts))}
        ${isAdmin()?(has('purchases')?recentReceipts():''):dashboardPanel('Orders to pick',dashboardOrders(data.orders.filter(order=>order.status==='picking').slice(0,5),
          'No orders are waiting for picking.'),btn('Open queue','arrow',action('sales-picking'),'small'))}
      </div>
    </div>`;
}

function inventoryAlerts(low,expiring,expired,productNames) {
  const active=stockAlertsTab;
  const controls=tabs(active,[['low',`Low stock ${low.length}`],['expiry',`Expiring soon ${expiring.length}`],['expired',`Expired ${expired.length}`]],'stock-alerts');
  const rows=active==='low'?table(['Product','Available','Reorder level',''],low.slice(0,7).map(item=>
    `<tr><td class="primary-cell">${esc(item.name)}<small class="cell-sub">${esc(item.sku)}</small></td>
    <td>${badge('picking',`${item.available} left`)}</td><td>${item.reorder}</td>
    <td class="right"><div class="row-actions">${btn('Batches',null,action('product-details',item.id),'small')}
    ${isAdmin()?btn('Receive',null,action('receive-item',item.id),'small workbench-cta'):''}</div></td></tr>`).join(''),'No products are below their reorder level.'):
    table(['Product','Batch','Expires','Units',''],(active==='expiry'?expiring:expired).slice(0,7).map(batch=>{
      const product=productNames.get(batch.product_id);
      return `<tr><td class="primary-cell">${esc(product?.name||'Product')}</td><td>${esc(batch.lot)}</td><td class="nowrap">${dateLabel(batch.expiry)}</td>
        <td>${batch.quantity}</td><td class="right">${isAdmin()&&active==='expired'?btn('Adjust',null,action('adjust',batch.id),'small'):
        btn('Batches',null,action('product-details',batch.product_id),'small')}</td></tr>`;
    }).join(''),active==='expiry'?`No stocked batches expire in the next ${data.expiry_alert_days??60} days.`:'No expired batches remain in stock.');
  const open=active==='low'?'view-low-stock':active==='expiry'?'view-expiring-stock':'view-expired-stock';
  return dashboardPanel('Stock alerts',`<div class="queue-toolbar">${controls}</div>${rows}`,
    btn('View inventory','arrow',action(open),'small'));
}

function dashboardCategories(products) {
  const counts=new Map(data.inventory_categories.map(category=>[category.name,{...category,products:0,available:0}]));
  for (const product of products) {
    const category=counts.get(product.category);
    if (category) {category.products++;category.available+=product.available;}
  }
  const ordered=[...counts.values()].sort((a,b)=>b.products-a.products||a.name.localeCompare(b.name));
  return table(['Category','Products','Available units',''],ordered.slice(0,6).map(category=>`<tr>
    <td class="primary-cell">${esc(category.name)}</td><td>${fmt.format(category.products)}</td>
    <td>${fmt.format(category.available)}</td><td class="right">${btn('Open',null,action('inventory-group',category.id),'small')}</td></tr>`).join(''),
    'No inventory categories yet.');
}

function recentReceipts() {
  return dashboardPanel('Recent receipts',table(['Invoice','Supplier','Received',''],data.purchases.slice(0,5).map(receipt=>`<tr>
    <td class="primary-cell">${esc(receipt.invoice)}</td><td>${esc(receipt.supplier)}</td><td class="nowrap">${dateLabel(receipt.created)}</td>
    <td class="right">${btn('View',null,action('purchase',receipt.id),'small')}</td></tr>`).join(''),'No stock receipts yet.'),
    btn('Purchases','arrow',action('go-purchases'),'small'));
}

function metric(label,value,image,color,detail) {
  return `<article class="panel metric"><div class="metric-top"><span>${label}</span><span class="tile ${color}">${icon(image,19)}</span></div><div class="metric-value">${value}</div><div class="metric-detail">${detail}</div></article>`;
}

function salesCollections() {
  if (data.collections) return data.collections;
  const totals = {};
  for (const entry of data.ledger) {
    if (!['sale','customer_payment','sales_return_refund','open_sale_return'].includes(entry.source)) continue;
    const day = entry.created.slice(0,10);
    totals[day] = (totals[day] || 0) + entry.amount;
  }
  return totals;
}

function chart() {
  const totals = salesCollections();
  const days = Array.from({length:chartPeriod},(_,i)=>shiftDay(data.today,i-chartPeriod+1));
  const values = days.map(day=>(totals[day] || 0)/100);
  const width=640, height=192, left=47, right=12, top=11, bottom=30;
  const maximum=Math.max(0,...values);
  const minimum=Math.min(0,...values);
  const unit=Math.max(1000,Math.ceil((maximum-minimum)/4/1000)*1000);
  const lower=Math.floor(minimum/unit);
  const upper=Math.max(1,Math.ceil(maximum/unit),lower+4);
  const x = index=>left+(width-left-right)*index/(values.length-1);
  const y = value=>height-bottom-(height-top-bottom)*(value/unit-lower)/(upper-lower);
  const line = values.map((value,index)=>`${index?'L':'M'}${x(index).toFixed(1)},${y(value).toFixed(1)}`).join(' ');
  const yTicks = Array.from({length:upper-lower+1},(_,i)=>(i+lower)*unit);
  return `<div class="chart-wrap"><svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Collected sales in Pakistani rupees for the last ${chartPeriod} days">
  <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#8155ef" stop-opacity=".24"/><stop offset="100%" stop-color="#8155ef" stop-opacity=".035"/></linearGradient></defs>
  ${yTicks.map(t=>`<line x1="${left}" x2="${width-right}" y1="${y(t)}" y2="${y(t)}" class="gridline"/><text x="${left-10}" y="${y(t)+4}" text-anchor="end">${t?fmt.format(t/1000)+'k':'0'}</text>`).join('')}
  <path d="${line} L${x(values.length-1)},${y(0)} L${left},${y(0)} Z" fill="url(#area)"/><path d="${line}" fill="none" stroke="#7650e8" stroke-width="2.7" stroke-linejoin="round"/>
  ${days.map((day,i)=>`<circle class="chart-point" cx="${x(i)}" cy="${y(values[i])}" r="${i===days.length-1?5:3.1}"><title>${dateLabel(day)} · ${cash(values[i]*100)}</title></circle>${(i===0||i===days.length-1||chartPeriod===7||i%Math.ceil(chartPeriod/6)===0)?`<text x="${x(i)}" y="${height-8}" text-anchor="${i===0?'start':i===days.length-1?'end':'middle'}">${chartPeriod===7?dateLabel(day,{weekday:'short'}):dateLabel(day,{day:'numeric',month:'short'})}</text>`:''}`).join('')}
  </svg></div>`;
}

const matches = (...fields) => fields.some(field=>String(field??'').toLowerCase().includes(filter.toLowerCase().trim()));

function salesPage() {
  const labels = {active:'Active orders',picking:'To pick',ready:'Cash counter',credit:'On account',paid:'Paid',completed:'Completed',cancelled:'Cancelled'};
  const categories = salesTabs[data.user.role].map(key=>[key,labels[key]]);
  const role = data.user.role;
  const content = {
    admin:['Sales','Create orders, prepare medicines and collect payments.'],
    sales:['Sales','Enter customer orders and send them to the stockroom.'],
    stockroom:['Stockroom','Pick the reserved batches and send the order to the cash counter.'],
    cashier:['Cash counter','Collect payment for orders prepared by the stockroom.']
  }[role];
  const orders = historyRows('orders').filter(order=>(salesTab==='active'?['picking','ready'].includes(order.status):
    salesTab==='completed'?['paid','credit'].includes(order.status):order.status===salesTab)
    && matches(orderNo(order.id),order.customer,order.entered_by,...order.lines.map(line=>line.name)));
  const headers = ['Order','Customer','Created','Items','Status',...(isStockroom()?[]:['Total']),''];
  const tools=`<div class="heading-actions">${isAdmin()?btn('Open cash returns','receipt',action('open-sale-returns')):''}
    ${canCreateSale()?btn('New sale','plus',action('new-sale'),'primary'):''}</div>`;
  return heading(...content,tools)+
    `<section class="panel"><div class="list-toolbar">${tabs(salesTab,categories,'sales')}${searchBox('Search orders…')}</div>
    ${table(headers,orders.map(order=>`<tr>
      <td class="primary-cell">${orderNo(order.id)}${invoiceOrigin(order.entered_by)}</td><td>${esc(order.customer)}</td>
      <td class="nowrap">${dateLabel(order.created)}<small class="cell-sub">${timeLabel(order.created)}</small></td>
      <td>${order.lines.reduce((sum,line)=>sum+line.quantity,0)}</td><td>${orderStatusBadge(order)}</td>
      ${isStockroom()?'':`<td class="primary-cell nowrap">${cash(order.total)}</td>`}
      <td class="right">${btn(order.status==='picking'&&canPick()&&!awaitingApproval(order)?'Prepare':order.status==='ready'&&canPay()&&!awaitingApproval(order)?'Checkout':'View',null,action('order',order.id),
      !awaitingApproval(order)&&(order.status==='picking'&&canPick()||order.status==='ready'&&canPay())?'small workbench-cta':'small')}</td></tr>`).join(''),
      filter.trim()?'No orders match your search.':'No orders in this view.')}${historyControls('orders')}</section>`;
}

function inventoryPage() {
  const categories = data.inventory_categories.map(category=>[category.name.toLowerCase(),category.name]);
  const expiringUntil=shiftDay(data.today,data.expiry_alert_days??60);
  const matchesExpiry=batch=>batch.quantity>0&&(
    inventoryTab==='expiry'&&batch.expiry>=data.today&&batch.expiry<=expiringUntil ||
    inventoryTab==='expired'&&batch.expiry<data.today);
  const expiryMatches=new Set(data.batches.filter(matchesExpiry).map(batch=>batch.product_id));
  const terms=medicineWords(filter);
  const findProduct=(product,...extra)=>matches(product.name,product.sku,product.category,product.shelf_location,...extra)||
    matchesMedicine(medicineIndex(product),terms);
  const products = data.products.filter(p=>(!inventoryCategory||p.category.toLowerCase()===inventoryCategory)&&findProduct(p)&&(
    inventoryTab==='all'||(inventoryTab==='low'&&p.available<=p.reorder)||
    expiryMatches.has(p.id)));
  const headers = ['Product','Category','In stock','Available to sell','Earliest expiry',...(isAdmin()?['Sale price']:[]),''];
  const tools = `<div class="heading-actions">${btn('Controlled register',null,action('controlled-register'))}${btn('Categories',null,action('inventory-categories'))}${btn('Bulk add products',null,action('bulk-products'))}
    ${btn('Add product','plus',action('new-product'),'primary')}</div>`;
  const groups = new Map();
  for (const product of products) {
    const key=product.category.toLowerCase();
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(product);
  }
  const rows = categories.filter(([key])=>groups.has(key)).map(([key,name])=>{
    const items=groups.get(key);
    return `<tr class="inventory-group"><th scope="row" colspan="${headers.length}">${esc(name)} <span>${items.length} ${items.length===1?'product':'products'}</span></th></tr>${items.map(p=>`<tr>
    <td><strong class="primary-cell">${esc(p.name)}</strong><small class="cell-sub">${[medicineDescription(p),p.sku,p.unit,p.shelf_location&&`Shelf ${p.shelf_location}`].filter(Boolean).map(esc).join(' · ')}</small></td><td>${esc(p.category)}</td><td>${p.stock}</td>
    <td>${p.available<=p.reorder?badge('picking',p.available+' available'):p.available}</td>
    <td>${p.expiry?dateLabel(p.expiry):'—'}</td>${isAdmin()?`<td class="primary-cell nowrap">${cash(p.price)}</td>`:''}
    <td class="right">${btn('Batches',null,action('product-details',p.id),'small')}</td></tr>`).join('')}`;
  }).join('');
  const batchView=inventoryView==='batches';
  const batchList=batchView?inventoryBatchTable(categories,matchesExpiry,findProduct):'';
  return heading('Inventory','Find products, check batches, and see what’s available to sell.',isAdmin()?tools:'')+
    `<section class="panel inventory-list"><div class="list-toolbar inventory-view-bar">
    ${tabs(inventoryView,[['batches','By batch'],['products','By product']],'inventory-view')}
    <p class="form-help">${batchView?'One row per batch.':'Combined stock across all batches.'} Available to sell counts unexpired, unreserved units.</p></div>
    <div class="list-toolbar">${tabs(inventoryTab,[['all',batchView?'All batches':'All products'],['low','Low stock'],['expiry','Expiring soon'],['expired','Expired']], 'inventory')}
    <div class="heading-actions"><label class="select-wrap"><span class="sr-only">Inventory category</span><select id="inventory-category" aria-label="Inventory category">
    ${option('','All categories',!inventoryCategory)}${categories.map(([key,name])=>option(key,name,key===inventoryCategory)).join('')}</select></label>
    ${searchBox(batchView?'Search medicine, shelf or batch…':'Search medicine, SKU or shelf…')}</div></div>${batchView?batchList:table(headers,rows,'No products in this view.')}</section>`;
}

function inventoryBatchTable(categories,matchesExpiry,findProduct) {
  const products=new Map(data.products.map(product=>[product.id,product]));
  const groups=new Map();
  for (const batch of data.batches) {
    const product=products.get(batch.product_id);
    if (!product) continue;
    const category=product.category.toLowerCase();
    if (inventoryCategory&&category!==inventoryCategory) continue;
    if (!findProduct(product,batch.lot)) continue;
    if (inventoryTab==='low'&&product.available>product.reorder) continue;
    if ((inventoryTab==='expiry'||inventoryTab==='expired')&&!matchesExpiry(batch)) continue;
    if (!groups.has(category)) groups.set(category,[]);
    groups.get(category).push({batch,product});
  }
  const manage=isAdmin();
  const headers=['Product','Batch','Expiry','In stock','Reserved','Available to sell',...(manage?['Unit cost']:[]),''];
  const rows=categories.filter(([key])=>groups.has(key)).map(([key,name])=>{
    const items=groups.get(key);
    return `<tr class="inventory-group"><th scope="row" colspan="${headers.length}">${esc(name)} <span>${items.length} ${items.length===1?'batch':'batches'}</span></th></tr>`+
      items.map(({batch,product})=>{
        const expired=batch.expiry<data.today;
        const available=expired?0:Math.max(0,batch.quantity-batch.reserved);
        return `<tr><td><strong class="primary-cell">${esc(product.name)}</strong><small class="cell-sub">${[medicineDescription(product),product.sku,product.unit,product.shelf_location&&`Shelf ${product.shelf_location}`].filter(Boolean).map(esc).join(' · ')}</small></td>
          <td class="primary-cell">${esc(batch.lot)}</td><td>${dateLabel(batch.expiry)}${expired?`<small class="cell-sub">${badge('cancelled','Expired')}</small>`:''}</td>
          <td>${fmt.format(batch.quantity)}</td><td>${fmt.format(batch.reserved)}</td><td class="primary-cell">${fmt.format(available)}</td>
          ${manage?`<td class="nowrap">${cash(batch.cost)}</td>`:''}<td class="right">${btn('Product',null,action('product-details',product.id),'small')}
          ${manage?btn('Adjust',null,action('adjust',batch.id),'small'):''}</td></tr>`;
      }).join('');
  }).join('');
  return table(headers,rows,'No batches in this view.');
}

function purchasesPage() {
  const drafts=(data.purchase_drafts||[]).filter(draft=>matches(draft.invoice,draft.supplier));
  const draftPanel=drafts.length?`<section class="panel"><div class="list-toolbar"><div><h2>Purchase drafts</h2><p class="form-help">Review and post these to add the received stock.</p></div></div>
    ${table(['Invoice','Supplier','Updated','Total',''],drafts.map(draft=>`<tr><td class="primary-cell">${esc(draft.invoice)}</td>
    <td>${esc(draft.supplier)}</td><td>${dateTime(draft.updated)}</td><td class="nowrap">${cash(draft.total)}</td>
    <td class="right">${btn('Edit draft','edit',action('edit-purchase-draft',draft.id),'small')}</td></tr>`).join(''))}</section>`:'';
  return heading('Purchases','Receive supplier stock, finish drafts, and review posted invoices.',
    `<div class="heading-actions">${btn('Bulk receive','upload',action('bulk-receive'))}${btn('Receive stock','plus',action('new-purchase'),'primary')}</div>`)+
    `<div class="purchase-list-search">${searchBox('Search supplier or invoice…')}</div><div class="purchase-list">${draftPanel}
    <section class="panel"><div class="list-toolbar"><h2>Posted purchases</h2></div>
    ${table(['Invoice','Supplier','Received','Units','Payment','Total','Balance due',''],historyRows('purchases').filter(p=>matches(p.invoice,p.supplier,p.entered_by)).map(p=>`<tr><td class="primary-cell">${esc(p.invoice)}${invoiceOrigin(p.entered_by)}</td>
    <td>${esc(p.supplier)}</td><td>${dateLabel(p.created)}</td><td>${p.lines.reduce((n,l)=>n+l.quantity,0)}</td><td>${purchaseStatus(p)}</td>
    <td class="primary-cell nowrap">${cash(p.total)}</td><td class="nowrap">${cash(p.due)}</td><td class="right">${btn('View',null,action('purchase',p.id),'small')}</td></tr>`).join(''),'No posted purchases found.')}${historyControls('purchases')}</section></div>`;
}

function purchaseStatus(purchase) {
  if (purchase.returned) return badge('credit',purchase.net_total===0?'Returned':'Partially returned');
  if (purchase.due===0) return badge('paid','Paid');
  return purchase.amount_paid?badge('ready','Partially paid'):badge('picking','Unpaid');
}

function financePage() {
  const income = data.finance_today?.income??data.ledger.filter(l=>l.kind==='income'&&l.created.startsWith(data.today)).reduce((n,l)=>n+l.amount,0);
  const expense = data.finance_today?.expense??data.ledger.filter(l=>l.kind==='expense'&&l.created.startsWith(data.today)).reduce((n,l)=>n+l.amount,0);
  const capital = data.finance_today?.equity??data.ledger.filter(l=>l.kind==='equity'&&l.created.startsWith(data.today)).reduce((n,l)=>n+l.amount,0);
  const entries = historyRows('ledger').filter(l=>(financeTab==='all'||financeTab===l.kind)&&matches(l.description,l.account,financeHeads[l.kind],l.entered_by));
  return heading('Income & expenses','Review cash activity and manage the accounts used for each entry.',`<div class="heading-actions">
    ${btn('Cash closing','wallet',action('cash-closing'))}${btn('Accounts',null,action('finance-accounts'))}${btn('Voucher templates',null,action('voucher-templates'))}
    ${data.voucher_templates?.length?btn('Post voucher',null,action('post-voucher')):''}${btn('Add income','plus',action('new-income'))}${btn('Add expense','plus',action('new-expense'))}
    ${btn('Add capital','plus',action('new-capital'),'primary')}</div>`)+
    `<div class="metrics">${metric('Income today',cash(income),'wallet','mint','Sales collections and other income')}${metric('Expenses today',cash(expense),'receipt','amber','Supplier payments and other expenses')}
    ${metric('Net income less expenses',cash(income-expense),'trend','violet','Today’s recorded activity')}${metric('Capital movement today',cash(capital),'wallet','blue','Contributions less withdrawals')}</div>
    ${cashPanel()}
    <section class="panel"><div class="list-toolbar">${tabs(financeTab,[['all','All transactions'],['income','Income'],['expense','Expenses'],['equity','Equity / capital']],'finance')}${searchBox('Search transactions…')}</div>
    ${table(['Description','Account','Date','Head','Payment','Amount'],entries.map(l=>`<tr><td class="primary-cell">${esc(l.description)}${['sale','purchase','customer_payment','supplier_payment','sales_return_refund','purchase_return_refund'].includes(l.source)?invoiceOrigin(l.entered_by):''}${l.kind==='equity'?`<small class="cell-sub">${l.amount<0?'Withdrawal':'Contribution'}</small>`:''}</td><td>${esc(l.account)}</td>
    <td>${dateLabel(l.created)}</td><td>${badge({income:'paid',expense:'picking',equity:'ready'}[l.kind],financeHeads[l.kind])}</td>
    <td>${esc(paymentLabel(l.payment_method,l.bank||l.cash_drawer)||'—')}</td><td class="primary-cell nowrap">${cash(l.amount)}</td></tr>`).join(''),'No transactions found.')}${historyControls('ledger')}</section>`;
}

function paymentLabel(method, bank) {
  return bank?`${method} · ${bank}`:method||'';
}

function cashPanel() {
  return `<section class="panel cash-panel"><div class="list-toolbar"><div><h2>Cash &amp; bank</h2><p class="form-help">Enter balances as of the start of tracking. Cash and bank transfers update these balances as you record them.</p></div>
    <div class="heading-actions">${data.cash_accounts.length>1?btn('Transfer funds',null,action('fund-transfer')):''}
    ${btn('Add cash drawer','plus',action('add-cash-drawer'))}${btn('Add bank','plus',action('add-bank'),'primary')}</div></div>
    ${table(['Account','Opening balance','Tracked movement','Available',''],data.cash_accounts.map(account=>`<tr>
      <td class="primary-cell">${esc(account.name)}<small class="cell-sub">${account.kind==='cash'?'Cash':'Bank'}</small></td>
      <td>${account.opening_balance===null?'—':cash(account.opening_balance)}</td><td>${cash(account.movement)}</td>
      <td class="primary-cell">${account.balance===null?'Opening balance needed':cash(account.balance)}</td>
      <td class="right">${btn(account.opening_balance===null?'Set opening balance':'Edit opening balance',null,action('cash-opening',account.id),'small')}</td></tr>`).join(''))}
    <p class="cash-note">Balances reflect recorded cash payments and bank transfers. Card and mobile wallet activity is tracked in the transaction list.</p></section>`;
}

function contactsPage(kind) {
  const title = kind==='customer'?'Customers':'Suppliers';
  const entries = data.contacts.filter(c=>c.kind===kind&&matches(c.name,c.phone,c.address,c.alias,c.contact_person));
  const headers = ['Name','Phone','Address',...(isAdmin()?['Balance due']:[]),''];
  return heading(title, isAdmin()?`Manage ${kind} details and review account balances.`:`Manage ${kind} names, phone numbers and addresses.`,btn('Add '+kind,'plus',action('new-'+kind),'primary'))+
    `<section class="panel"><div class="list-toolbar"><h2>${title}</h2>${searchBox('Search '+title.toLowerCase()+'…')}</div>${table(headers,entries.map(c=>`<tr>
      <td class="primary-cell">${esc(c.name)}${c.alias?`<small class="cell-sub">${esc(c.alias)}</small>`:''}</td>
      <td>${esc(c.phone||'—')}${c.contact_person?`<small class="cell-sub">${esc(c.contact_person)}</small>`:''}</td><td>${esc(c.address||'—')}</td>
      ${isAdmin()?`<td class="primary-cell nowrap">${cash(c.balance)}</td>`:''}
      <td class="right"><div class="row-actions">${isAdmin()?btn('Ledger','receipt',action('contact-ledger',c.id),'small'):''}
      ${btn('Edit','edit',action('edit-contact',c.id),'small')}</div></td></tr>`).join(''),`No ${title.toLowerCase()} found.`)}</section>`;
}

function activityPage() {
  return heading('Activity log','Review who made changes to sales, invoices, stock, accounts and staff access.')+
    `<section class="panel"><div class="list-toolbar">
      <label class="searchbox">${icon('search',17)}<input id="activity-search" type="search" maxlength="150" aria-label="Search activity" placeholder="Search user, action or invoice…"></label>
      ${btn('Refresh','refresh',action('refresh-activity'),'small')}
    </div><div id="activity-results" aria-live="polite"><p class="empty">Loading activity…</p></div></section>`;
}

async function loadActivity(before) {
  activitySequence++;
  const sequence=activitySequence;
  const container=main.querySelector('#activity-results');
  if (!container) return;
  const query=new URLSearchParams({q:main.querySelector('#activity-search').value.trim()});
  if (before) query.set('before',before);
  try {
    const response=await fetch(branchApi('/api/activity?'+query));
    const result=await response.json();
    if (!container.isConnected || sequence!==activitySequence) return;
    if (response.status===401) {await loadSession();return;}
    if (!response.ok) throw new Error(result.error);
    const rows=result.entries.map(entry=>`<tr><td class="nowrap">${dateLabel(entry.created)}<small class="cell-sub">${timeLabel(entry.created)}</small></td>
      <td class="primary-cell">${esc(entry.staff_name)}<small class="cell-sub">${esc(entry.username)}</small></td>
      <td>${esc(entry.action)}</td><td class="primary-cell">${esc(entry.reference)}${['sale','purchase'].includes(entry.entity)?invoiceOrigin(entry.entered_by):''}</td><td>${esc(entry.details||'—')}</td></tr>`).join('');
    container.querySelector('.activity-footer')?.remove();
    if (before && rows) container.querySelector('tbody').insertAdjacentHTML('beforeend',rows);
    else if (!before) container.innerHTML=table(['Date and time','Staff member','Action','Reference','Details'],rows,'No matching activity.');
    if (result.next) container.insertAdjacentHTML('beforeend',`<div class="activity-footer">${btn('Load older activity',null,action('more-activity',result.next),'small')}</div>`);
  } catch(error) {
    if (container.isConnected && sequence===activitySequence) container.textContent=error.message;
  }
}

function usersPage() {
  const users = data.users.filter(user=>matches(user.name,user.username,data.roles[user.role]));
  const groups=data.staff_groups||[];
  return heading('Users & roles','Manage staff accounts and control access to the pharmacy workspace.',
    btn('Add user','plus',action('new-user'),'primary'))+
    `<section class="panel"><div class="list-toolbar"><h2>Staff accounts</h2>${searchBox('Search staff…')}</div>
    ${table(['Name','Username','Role','Status',''],users.map(user=>`<tr>
      <td class="primary-cell">${esc(user.name)}${user.id===data.user.id?'<small class="cell-sub">Your account</small>':''}</td>
      <td>${esc(user.username)}</td><td>${esc(data.roles[user.role])}${user.group_id?`<small class="cell-sub">${esc(groups.find(group=>group.id===user.group_id)?.name)}</small>`:''}</td>
      <td>${user.active?badge('paid','Active'):badge('cancelled','Inactive')}</td>
      <td class="right">${btn('Edit','edit',action('edit-user',user.id),'small')}</td></tr>`).join(''),'No matching staff accounts.')}</section>
    <section class="panel role-panel"><div class="panel-head"><h2>Staff groups</h2>${btn('Add group','plus',action('new-staff-group'))}</div>
    ${table(['Group','Base role','Permissions','Sale pricing','Discount limit',''],groups.map(group=>`<tr><td>${esc(group.name)}</td><td>${esc(data.roles[group.role])}</td>
      <td>${esc(group.role==='admin'?'Administrator':group.rights.map(right=>data.group_rights[group.role][right]).join(', ')||'View only')}</td>
      <td>${esc(group.role==='admin'||group.rights.includes('orders')?group.sale_price_bases.map(key=>data.price_rule_options[key]).join(', '):'—')}</td>
      <td>${group.rights.includes('orders')?group.discount_limit/100+'%':'—'}</td>
      <td class="right">${btn('Edit','edit',action('edit-staff-group',group.id),'small')}</td></tr>`).join(''),'No custom staff groups configured.')}</section>
    <section class="panel role-panel"><div class="panel-head"><h2>Role permissions</h2></div>
    <dl class="role-permissions">${Object.entries(data.roles).map(([key,label])=>`<div><dt>${esc(label)}</dt><dd>${esc(roleDetails[key])}</dd></div>`).join('')}</dl></section>`;
}

const reportTypes = [['sales','Sales'],['purchases','Purchases'],['inventory','Inventory'],
  ['sales-returns','Sales returns'],['purchase-returns','Purchase returns'],['profit-loss','Profit & loss']];
const isReturnReport = kind => ['sales-returns','purchase-returns'].includes(kind);

function reportDates(preset) {
  if (preset==='today') return {start:data.today,end:data.today,interval:'day'};
  if (preset==='week') {
    const weekday=new Date(data.today+'T12:00:00Z').getUTCDay();
    return {start:shiftDay(data.today,-((weekday+6)%7)),end:data.today,interval:'week'};
  }
  return {start:data.today.slice(0,7)+'-01',end:data.today,interval:'month'};
}

function reportsPage() {
  const available=visibleReportTypes();
  if (!available.some(([type])=>type===reportType)) reportType=available[0]?.[0]||'sales';
  const settings=reportFilters[reportType] || {preset:'month',...reportDates('month')};
  const sales=['sales','sales-returns'].includes(reportType);
  const categoryNames=data.inventory_categories.map(category=>category.name);
  const contacts=data.contacts.filter(contact=>contact.kind===(sales?'customer':'supplier'));
  const select=(name,label,items)=>`<label>${label}<select name="${name}" aria-label="${label}">
    ${items.map(([value,text])=>option(value,text,value===(settings[name]||''))).join('')}</select></label>`;
  const profit=reportType==='profit-loss';
  return heading('Reports','Review sales, purchases, stock movement, returns, refunds and profit for a selected period.')+
    `<section class="panel report-controls"><div class="list-toolbar">${tabs(reportType,available,'reports')}
      ${btn('Download PDF','download','id="download-report" '+action('download-report')+' disabled')}</div>
      <form id="report-form">
        ${select('preset','Date range',[['today','Today'],['week','This week'],['month','This month'],['custom','Custom range']])}
        ${textField('start','From',settings.start,'required type="date"')}
        ${textField('end','To',settings.end,'required type="date"')}
        ${select('interval','Group by',[['day','Daily'],['week','Weekly'],['month','Monthly']])}
        ${profit?'':reportType==='inventory'?select('category','Category',[['','All categories'],...categoryNames.map(name=>[name,name])]):
          select('contact',sales?'Customer':'Supplier',[
            ['',sales?'All customers':'All suppliers'],...(sales?[['walk-in','Walk-in customers']]:[]),
            ...contacts.map(contact=>[String(contact.id),contact.name])])}
        ${profit?'':select('item','Item',[['','All items'],...data.products.map(p=>[String(p.id),`${p.name} · ${p.sku}`])])}
        <button type="submit" class="btn primary">Apply filters</button>
      </form></section>
      <div id="report-results" aria-live="polite"><p class="empty">Loading report…</p></div>`;
}

function printPeriod(period, interval) {
  if (interval==='month') return dateLabel(period,{month:'long',year:'numeric'});
  if (interval==='week') return `${dateLabel(period,{day:'numeric',month:'short'})} – ${dateLabel(shiftDay(period,6))}`;
  return dateLabel(period);
}

function reportPager(report) {
  if (report.detail_count<=report.page_size) return '';
  const end=Math.min(report.offset+report.page_size,report.detail_count);
  return `<div class="activity-footer report-pager">
    <span>${fmt.format(report.offset+1)}–${fmt.format(end)} of ${fmt.format(report.detail_count)}</span>
    ${report.offset?btn('Previous',null,action('report-page',Math.max(0,report.offset-report.page_size)),'small'):''}
    ${end<report.detail_count?btn('Next',null,action('report-page',end),'small'):''}</div>`;
}

function invoiceReport(result) {
  const sales=result.type==='sales';
  const kind=sales?'Sales':'Purchases';
  const totals=result.totals;
  const summaries=result.periods.map(row=>`<tr><td class="primary-cell">${printPeriod(row.period,result.interval)}</td>
    <td>${fmt.format(row.invoices)}</td><td>${fmt.format(row.quantity)}</td><td class="primary-cell nowrap">${cash(row.total)}</td></tr>`).join('');
  const rows=result.details.map(row=>`<tr><td class="nowrap">${dateLabel(row.occurred)}</td>
    <td class="primary-cell">${esc(row.reference)}${invoiceOrigin(row.entered_by)}</td><td>${esc(row.counterparty)}</td>
    <td class="primary-cell">${esc(row.item)}<small class="cell-sub">${esc(row.sku)}${row.batch?` · Batch ${esc(row.batch)}`:''}</small></td>
    <td>${fmt.format(row.quantity)}</td><td class="nowrap">${cash(row.unit_price)}</td><td class="primary-cell nowrap">${cash(row.total)}</td>
    <td>${btn('View',null,action(sales?'report-order':'report-purchase',row.invoice_id),'small')}</td></tr>`).join('');
  return `<div class="metrics three">${metric(sales?'Sales value':'Purchase value',cash(totals.total),'wallet','violet','Selected invoice lines')}
    ${metric('Invoices',fmt.format(totals.invoices),'receipt','blue',sales?'Completed sales':'Received purchases')}
    ${metric('Units',fmt.format(totals.quantity),'box','mint','Selected items')}</div>
    <section class="panel report-section"><div class="panel-head"><div><h2>${kind} by period</h2>
      <p>${dateLabel(result.start)} to ${dateLabel(result.end)} · ${sales?'Invoice value at completion':'Invoice value on receipt'}</p></div></div>
      ${table(['Period','Invoices','Units','Amount'],summaries,'No matching invoices for this period.')}</section>
    <section class="panel report-section"><div class="panel-head"><h2>Invoice lines</h2></div>
      ${table(['Date','Invoice',sales?'Customer':'Supplier','Item','Units','Unit price','Amount',''],rows,'No matching invoice lines.')}${reportPager(result)}</section>`;
}

function returnReport(result) {
  const sales=result.type==='sales-returns';
  const totals=result.totals;
  const summary=result.periods.map(row=>`<tr><td class="primary-cell">${printPeriod(row.period,result.interval)}</td>
    <td>${fmt.format(row.returns)}</td><td>${fmt.format(row.quantity)}</td><td class="primary-cell nowrap">${cash(row.return_value)}</td>
    <td>${fmt.format(row.refunds)}</td><td class="primary-cell nowrap">${cash(row.refund_value)}</td></tr>`).join('');
  const rows=result.details.map(row=>`<tr><td class="nowrap">${dateLabel(row.occurred)}</td>
    <td>${row.event==='return'?badge('ready','Return'):badge('paid','Refund')}</td>
    <td class="primary-cell">${esc(row.reference)}<small class="cell-sub">${row.invoice_id?`Invoice ${esc(row.invoice)}`:'Open return'}</small>${invoiceOrigin(row.entered_by)}</td>
    <td>${esc(row.counterparty)}</td><td>${row.item?`${esc(row.item)}<small class="cell-sub">${esc(row.sku)}
      ${row.batch?` · Batch ${esc(row.batch)}`:''}</small>`:esc(paymentLabel(row.method,row.bank)||'—')}</td>
    <td>${row.quantity===null?'—':fmt.format(row.quantity)}</td><td class="primary-cell nowrap">${cash(row.amount)}</td>
    <td>${esc(row.recorded_by||'Unavailable')}</td>
    <td>${row.invoice_id?btn('View',null,action(sales?'sale-returns':'purchase-returns',row.invoice_id),'small'):''}</td></tr>`).join('');
  return `<div class="metrics three">${metric('Total returns',cash(totals.return_value),'receipt','violet',
    `${fmt.format(totals.returns)} ${totals.returns===1?'return note':'return notes'}`)}
    ${metric('Units returned',fmt.format(totals.quantity),'box','blue','Selected return lines')}
    ${metric('Total refunds',cash(totals.refund_value),'wallet','mint',
      `${fmt.format(totals.refunds)} ${totals.refunds===1?'refund':'refunds'} ${sales?'paid to customers':'received from suppliers'}`)}</div>
    <section class="panel report-section"><div class="panel-head"><div><h2>${sales?'Sales':'Purchase'} returns and refunds by period</h2>
      <p>${dateLabel(result.start)} to ${dateLabel(result.end)} · Grouped by the date each return or refund was recorded.</p>
      ${result.item_filtered?'<p>The item filter counts matching return lines. Refunds are shown in full once per payment on an invoice with a matching returned item.</p>':''}</div></div>
      ${table(['Period','Return notes','Units','Return value','Refunds','Refund value'],summary,'No matching returns or refunds for this period.')}</section>
    <section class="panel report-section"><div class="panel-head"><h2>Return and refund activity</h2></div>
      ${table(['Date','Type','Reference',sales?'Customer':'Supplier','Item or payment method','Units','Amount','Recorded by',''],
        rows,'No matching activity.')}${reportPager(result)}</section>`;
}

function stockReport(result) {
  const totals=result.totals;
  const stock=result.stock.map(p=>`<tr><td class="primary-cell">${esc(p.name)}<small class="cell-sub">${esc(p.sku)}</small></td>
    <td>${esc(p.category)}</td><td>${fmt.format(p.stock)}</td><td>${fmt.format(p.reserved)}</td>
    <td class="primary-cell">${fmt.format(p.available)}</td><td>${p.expiry?dateLabel(p.expiry):'—'}</td>
    <td>${btn('Batches',null,action('product-details',p.id),'small')}</td></tr>`).join('');
  const movement=result.details.map(row=>`<tr><td class="nowrap">${printPeriod(row.period,result.interval)}</td>
    <td class="primary-cell">${esc(row.item)}<small class="cell-sub">${esc(row.sku)}</small></td>
    <td>${fmt.format(row.received)}</td><td>${fmt.format(row.sold)}</td>
    <td>${fmt.format(row.adjusted)}</td><td>${fmt.format(row.returns)}</td><td class="primary-cell">${fmt.format(row.net)}</td></tr>`).join('');
  return `<div class="metrics three">${metric('Products',fmt.format(totals.products),'box','violet','Selected catalogue items')}
    ${metric('Available now',fmt.format(totals.available),'stack','mint','Unexpired units available for sale')}
    ${metric('Low stock',fmt.format(totals.low),'alert','amber','At or below reorder level')}</div>
    <section class="panel report-section"><div class="panel-head"><div><h2>Stock movement</h2>
      <p>${dateLabel(result.start)} to ${dateLabel(result.end)} · Recorded receipts, sales and adjustments</p></div></div>
      ${table(['Period','Item','Received','Sold','Adjusted','Returns','Net change'],movement,'No stock movements for the selected dates and items.')}${reportPager(result)}</section>
    <section class="panel report-section"><div class="panel-head"><div><h2>Current stock</h2><p>Current quantities for the selected items.</p></div></div>
      ${table(['Item','Category','In stock','Reserved','Available','Earliest expiry',''],stock,'No items match the selected filters.')}</section>`;
}

const percentLabel = value => value===null||value===undefined?'—':`${value.toFixed(1)}%`;

function profitReport(result) {
  const totals=result.totals;
  const loss=totals.net_profit<0;
  const statement=result.statement.map((line,index)=>{
    const first=index===0||result.statement[index-1].section!==line.section;
    return `<tr class="${line.total?'statement-total':''}"><td>${first?`<strong>${esc(line.section)}</strong>`:''}</td>
      <td class="${line.total?'primary-cell':''}">${esc(line.label)}</td>
      <td class="nowrap amount ${line.amount<0?'negative':''}">${cash(line.amount)}</td></tr>`;
  }).join('');
  const periods=result.periods.map(row=>`<tr><td class="primary-cell">${printPeriod(row.period,result.interval)}</td>
    <td class="nowrap">${cash(row.net_sales)}</td><td class="nowrap">${cash(row.cogs)}</td>
    <td class="nowrap">${cash(row.gross_profit)}</td><td class="nowrap">${cash(row.other_income)}</td>
    <td class="nowrap">${cash(row.expenses+row.stock_loss)}</td>
    <td class="primary-cell nowrap ${row.net_profit<0?'negative':''}">${cash(row.net_profit)}</td></tr>`).join('');
  return `<div class="metrics three">${metric('Net sales',cash(totals.net_sales),'wallet','violet','Sales less returns')}
    ${metric('Gross profit',cash(totals.gross_profit),'stack','blue',`${percentLabel(totals.gross_margin)} gross margin`)}
    ${metric(loss?'Net loss':'Net profit',cash(totals.net_profit),'receipt',loss?'amber':'mint',`${percentLabel(totals.net_margin)} of net sales`)}</div>
    <section class="panel report-section"><div class="panel-head"><div><h2>Profit and loss statement</h2>
      <p>${dateLabel(result.start)} to ${dateLabel(result.end)} · Sales are counted when completed. Cost of goods sold uses the batch cost reserved for each sale, so stock purchases are not counted again as expenses.</p></div></div>
      <div class="profit-statement">${table(['Section','Line','Amount'],statement)}</div></section>
    <section class="panel report-section"><div class="panel-head"><h2>Profit by period</h2></div>
      ${table(['Period','Net sales','Cost of goods','Gross profit','Other income','Expenses','Net profit'],periods,'No sales, income or expenses in this period.')}</section>`;
}

async function loadReport(offset=0) {
  const target=main.querySelector('#report-results');
  if (!target) return;
  const sequence=++reportSequence;
  const settings=reportFilters[reportType] || reportDates('month');
  const params=new URLSearchParams({...settings,type:reportType,offset});
  const download=main.querySelector('#download-report');
  appliedReportDownload=undefined;
  download.disabled=true;
  target.setAttribute('aria-busy','true');
  try {
    const response=await fetch(branchApi('/api/reports?'+params));
    const result=await response.json();
    if (!target.isConnected||sequence!==reportSequence) return;
    if (response.status===401) {await loadSession();return;}
    if (!response.ok) throw new Error(result.error);
    const renderReport=result.type==='profit-loss'?profitReport:result.type==='inventory'?stockReport:isReturnReport(result.type)?returnReport:invoiceReport;
    target.innerHTML=renderReport(result);
    params.delete('offset');
    appliedReportDownload=params.toString();
    download.disabled=false;
  } catch(error) {
    if (target.isConnected&&sequence===reportSequence) {
      target.innerHTML='<p class="empty" role="alert"></p>';
      target.firstElementChild.textContent=error.message;
    }
  } finally {
    if (sequence===reportSequence) target.removeAttribute('aria-busy');
  }
}

async function downloadReport() {
  const button=main.querySelector('#download-report');
  const filters=appliedReportDownload;
  if (!filters || !button || button.disabled) return;
  button.disabled=true;
  try {
    const response=await fetch(branchApi('/api/reports/pdf?'+filters));
    if (response.status===401) {await loadSession();return;}
    if (!response.ok) {
      const details=await response.json().catch(()=>null);
      throw new Error(details?.error || 'Could not download the PDF report.');
    }
    const attachment=response.headers.get('Content-Disposition') || '';
    const filename=attachment.match(/filename="([^"]+)"/)?.[1] || 'pharmadesk-report.pdf';
    const url=URL.createObjectURL(await response.blob());
    const link=document.createElement('a');
    link.href=url;
    link.download=filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),10000);
  } catch(error) {
    toast(error.message || 'Could not download the PDF report.');
  } finally {
    if (button.isConnected && filters===appliedReportDownload) button.disabled=false;
  }
}

async function openReportInvoice(kind,id) {
  const report=main.querySelector('#report-results');
  try {
    await refresh();
    if (report?.isConnected) (kind==='sale'?orderDetails:purchaseDetails)(id);
  } catch(error) {
    toast(error.message);
  }
}

const pages = {dashboard,'inventory-dashboard':inventoryDashboard,sales:salesPage,inventory:inventoryPage,purchases:purchasesPage,finance:financePage,
  customers:()=>contactsPage('customer'),suppliers:()=>contactsPage('supplier'),users:usersPage,activity:activityPage,
  reports:reportsPage,settings:pharmacySettings};

function render() {
  const focused = rememberWorkspaceFocus();
  renderNav();
  if (needsCatalogue.has(page)&&catalogueCache?.key!==catalogueKey()&&data.user.role!=='cashier') {
    main.innerHTML='<p class="empty" role="status">Loading the medicine catalogue…</p>';
    ensureCatalogue().catch(error=>{if (needsCatalogue.has(page)) main.textContent=error.message;});
    return;
  }
  document.querySelector('#subscription-banner').innerHTML = subscriptionNotice(data.subscription,isAdmin());
  main.classList.toggle('workbench',page==='dashboard'||page==='inventory-dashboard');
  const loadedPanel={activity:'#activity-results',reports:'#report-form',settings:'#pharmacy-profile'}[page];
  if (!loadedPanel||!main.querySelector(loadedPanel)) {
    main.innerHTML = pages[page]();
    if (page==='activity') loadActivity();
    if (page==='reports') loadReport();
    if (page==='settings') loadPharmacySettings();
  }
  if (focused&&!focused.element.isConnected) restoreWorkspaceFocus(focused);
  refreshHistory();
}

function rememberWorkspaceFocus(element=document.activeElement) {
  if (!element||element===document.body||dialog.contains(element)) return null;
  const {action:task,id,tab,value}=element.dataset;
  const href=element.getAttribute('href');
  const attr=(name,value)=>`[${name}="${CSS.escape(value)}"]`;
  let selector=element.id?`#${CSS.escape(element.id)}`:'';
  if (!selector&&task) selector=attr('data-action',task)+(id?attr('data-id',id):'');
  if (!selector&&tab) selector=attr('data-tab',tab)+attr('data-value',value);
  if (!selector&&href) selector='a'+attr('href',href);
  if (!selector&&element.name) selector=attr('name',element.name);
  const scope=element.closest('#topbar,#sidebar,#main');
  if (!scope) return null;
  return {element,scope,selector,page,start:element.selectionStart,end:element.selectionEnd};
}

function restoreWorkspaceFocus(focus) {
  if (dialog.open||!data) return;
  const target=focus?.element.isConnected?focus.element:focus?.page===page&&focus.selector?
    focus.scope.querySelector(focus.selector):null;
  if (!target||target.disabled) {
    (localSearch()||main).focus({preventScroll:true});
    return;
  }
  target.focus({preventScroll:true});
  if (focus.start!=null&&target.setSelectionRange) target.setSelectionRange(focus.start,focus.end);
}

function modal(title, description, body, onSubmit, submitLabel='Save', wide=false) {
  if (!dialog.open) dialogOrigin=rememberWorkspaceFocus();
  dialog.classList.toggle('wide',wide);
  dialog.innerHTML = `<div class="modal-head"><div><h2 id="modal-title" tabindex="-1">${title}</h2><p>${description}</p></div><button type="button" class="icon-btn" ${action('close')} aria-label="Close dialog">${icon('close')}</button></div>
    <form><div class="modal-body">${body}<p class="form-error" role="alert" tabindex="-1"></p></div><div class="modal-footer">${btn(onSubmit?'Cancel':'Close',null,action('close'))}${onSubmit?`<button type="submit" class="btn primary">${submitLabel}</button>`:''}</div></form>`;
  dialog.setAttribute('aria-labelledby','modal-title');
  if (!dialog.open) dialog.showModal();
  dialog.querySelectorAll('.payment-fields').forEach(fields=>{
    const method=fields.querySelector('select');
    const bank=fields.querySelector('[name="bank_id"]');
    method.addEventListener('change',()=>{
      const transfer=method.value==='Bank transfer';
      bank.closest('.bank-choice').hidden=!transfer;
      bank.disabled=!transfer;
      bank.required=transfer;
      if (!transfer) bank.value='';
    });
  });
  dialog.querySelector('form').addEventListener('submit',event=>{
    event.preventDefault();
    onSubmit?.(event.currentTarget,event.submitter);
  });
  dialog.querySelector('form').addEventListener('invalid',event=>{
    for (let disclosure=event.target.closest('details');disclosure;disclosure=disclosure.parentElement.closest('details')) {
      disclosure.open=true;
    }
  },true);
  const first=[...dialog.querySelectorAll('.modal-body input,.modal-body select,.modal-body textarea')]
    .find(field=>!field.matches(':disabled,[type="hidden"],[readonly]')&&!field.closest('[hidden]'));
  (first||dialog.querySelector('#modal-title')).focus({preventScroll:true});
}

dialog.addEventListener('close',()=>{
  if (dialog.open) return;
  const key=dialog.querySelector('form')?.dataset.saleDraft;
  if (key&&readSaleDraft(key)) toast('Sale saved in this tab. Open New sale to resume.');
  restoreWorkspaceFocus(dialogOrigin);
  dialogOrigin=null;
});
dialog.addEventListener('cancel',event=>{
  if (requestInProgress||printPreparing) event.preventDefault();
});

function productInput(medicine=false) {
  return `<div class="product-entry"><label>Product or SKU<input class="product-picker" role="combobox" aria-autocomplete="list"
    aria-expanded="false" placeholder="${medicine?'Brand, generic name or barcode':'Type a name or scan'}" autocomplete="off" spellcheck="false"></label>
    <div class="product-options" role="listbox" aria-label="Matching products" hidden></div></div>`;
}

const productLabel=product=>`${product.sku} · ${product.name}`;
const medicineDescription=product=>[product.generic_name,product.strength,product.dosage_form].filter(Boolean).join(' · ');
const medicineWords=text=>text.toLowerCase().match(/\d+(?:\.\d+)?|[\p{L}]+/gu)||[];
const medicineIndex=product=>medicineWords([product.name,product.generic_name,product.strength,product.dosage_form].filter(Boolean).join(' '));

function matchesMedicine(index, terms) {
  return terms.length>0&&terms.every(term=>index.some(word=>/^\d/.test(term)?word===term:word.includes(term)));
}


function productLookup(products) {
  const codes=new Map(), labels=new Map(), names=new Map();
  for (const product of products) {
    const name=product.name.toLowerCase();
    codes.set(product.sku.toLowerCase(),product);
    labels.set(productLabel(product).toLowerCase(),product);
    names.set(name,names.has(name)?null:product);
  }
  return input=>{
    const key=input.value.trim().toLowerCase();
    return codes.get(key)||labels.get(key)||names.get(key);
  };
}

let productOptionsId=0;

function setupProductPicker(lines,products,lookup,choose) {
  const catalogue=products.map(product=>({product,name:product.name.toLowerCase(),sku:product.sku.toLowerCase(),
    generic:(product.generic_name||'').toLowerCase(),index:medicineIndex(product)}));
  let picker=null;
  function close() {
    if (!picker) return;
    picker.options.hidden=true;
    picker.input.setAttribute('aria-expanded','false');
    picker.input.removeAttribute('aria-activedescendant');
    picker=null;
  }
  function highlight(index,scroll=false) {
    picker.index=index;
    for (const [i,option] of [...picker.options.children].entries()) option.setAttribute('aria-selected',String(i===index));
    const option=picker.options.children[index];
    if (option) {
      picker.input.setAttribute('aria-activedescendant',option.id);
      if (scroll) option.scrollIntoView({block:'nearest'});
    } else picker.input.removeAttribute('aria-activedescendant');
  }
  function open(input) {
    close();
    const query=input.value.toLowerCase().trim();
    const terms=medicineWords(query);
    const exact=lookup(input);
    const matches=[], preferred=[];
    for (const entry of catalogue) {
      const ranked=entry.name.startsWith(query)||entry.sku.startsWith(query)||entry.generic.startsWith(query);
      if (entry.product!==exact&&(!query||entry.sku.includes(query)||matchesMedicine(entry.index,terms))) {
        const bucket=ranked?preferred:matches;
        if (bucket.length<9) bucket.push(entry.product);
      }
    }
    const items=[...(exact?[exact]:[]),...preferred,...matches].slice(0,9);
    const options=input.closest('.product-entry').querySelector('.product-options');
    if (!options.id) options.id=`product-options-${++productOptionsId}`;
    input.setAttribute('aria-controls',options.id);
    input.setAttribute('aria-expanded','true');
    options.hidden=false;
    options.innerHTML=items.map((item,index)=>`<div role="option" id="${options.id}-${index}" data-product-choice="${index}" aria-selected="false">
      <strong>${esc(item.name)}</strong><small>${[medicineDescription(item),item.sku,`${fmt.format(item.available)} available`].filter(Boolean).map(esc).join(' · ')}</small></div>`).join('')||
      '<div class="product-empty" role="status">No products match.</div>';
    picker={input,options,items,index:-1,navigated:false};
    const exactIndex=items.indexOf(exact);
    if (items.length) highlight(exactIndex>=0?exactIndex:items.length===1?0:-1);
  }
  lines.addEventListener('input',event=>{
    if (event.target.matches('.product-picker')) open(event.target);
  });
  lines.addEventListener('focusout',event=>{
    if (event.target===picker?.input) close();
  });
  lines.addEventListener('mousedown',event=>{
    if (event.target.closest('[data-product-choice]')) event.preventDefault();
  });
  lines.addEventListener('click',event=>{
    const option=event.target.closest('[data-product-choice]');
    if (!option||!picker?.options.contains(option)) return;
    const input=picker.input;
    const product=picker.items[Number(option.dataset.productChoice)];
    close();
    choose(input,product,false);
  });
  lines.addEventListener('keydown',event=>{
    const input=event.target;
    if (!input.matches('.product-picker')||event.isComposing||event.ctrlKey||event.metaKey||event.altKey) return;
    const key=event.key;
    if (['ArrowDown','ArrowUp','F4'].includes(key)) {
      event.preventDefault();
      if (picker?.input!==input || key==='F4') open(input);
      if (key==='F4'||!picker.items.length) return;
      const step=key==='ArrowDown'?1:-1;
      const start=picker.index<0?(step===1?-1:picker.items.length):picker.index;
      picker.navigated=true;
      highlight(Math.min(picker.items.length-1,Math.max(0,start+step)),true);
    } else if (key==='Escape'&&picker?.input===input) {
      event.preventDefault();
      close();
    } else if (key==='Enter') {
      event.preventDefault();
      const active=picker?.input===input?picker:null;
      const product=active?.items[active.index]||lookup(input);
      if (!product) {
        if (!active) open(input);
        input.setCustomValidity(picker.items.length?'Use the arrow keys to choose the exact product.':'No product matches that search.');
        input.reportValidity();
        return;
      }
      const scan=!active?.navigated&&input.value.trim().toLowerCase()===product.sku.toLowerCase();
      close();
      choose(input,product,scan);
    }
  });
  return open;
}

const saleDraftFields=['customer_id','slip_type','price_basis','sale_channel','discount'];
const saleDraftMemory=new Map();
function draftStorageKey(exchange) {
  return data.branch?.id?`pharmadesk-sale:${data.pharmacy?.slug}:branch-${data.branch.id}:${data.user.id}:${exchange?.id||'counter'}`:
    `pharmadesk-sale:${data.pharmacy?.slug}:${data.user.id}:${exchange?.id||'counter'}`;
}
function readSaleDraft(key) {
  try { return saleDraftMemory.get(key)||JSON.parse(sessionStorage.getItem(key)||'null'); }
  catch { return saleDraftMemory.get(key); }
}
function saveSaleDraft(key,draft) {
  if (draft) saleDraftMemory.set(key,draft);
  else saleDraftMemory.delete(key);
  try {
    if (draft) sessionStorage.setItem(key,JSON.stringify(draft));
    else sessionStorage.removeItem(key);
  } catch {}
}

async function orderForm(productId, lastOrder, exchange) {
  let pendingSearch='';
  let pendingShortcut='';
  if (catalogueCache?.key!==catalogueKey()) {
    modal(exchange?'New replacement sale':'New sale','Loading the medicine catalogue…',
      `<div class="sale-search">${productInput(true)}</div>`,()=>{},'Loading…',true);
    const pending=dialog.querySelector('.product-picker');
    pending.form.querySelector('[type="submit"]').disabled=true;
    pending.addEventListener('keydown',event=>{
      if (['Enter','F4','ArrowDown','ArrowUp'].includes(event.key)) {event.preventDefault();pendingShortcut=event.key;}
    });
    if (!await requireCatalogue()||!dialog.open||!pending.isConnected) return;
    pendingSearch=pending.value;
  }
  const draftKey=draftStorageKey(exchange);
  const draft=lastOrder?null:readSaleDraft(draftKey);
  const clientKey=draft?.clientKey||crypto.randomUUID();
  const available=data.products.filter(product=>product.available>0);
  const customers=data.contacts.filter(contact=>contact.kind==='customer');
  const bases=data.sale_price_bases||[];
  const cart=new Map();
  const doctorByDefault=data.print_defaults?.sale_template==='doctor';
  modal(exchange?'New replacement sale':'New sale','Search by brand, generic name, strength or dosage form, or scan a barcode.',`
    ${lastOrder?`<div class="sale-sent" role="status"><span><strong>${orderNo(lastOrder)}</strong> ${data.orders.find(order=>order.id===lastOrder)?.controlled_review?'sent for pharmacist approval.':'sent to the stockroom.'}</span>
      ${btn('View order',null,action('order',lastOrder),'small')}</div>`:''}
    <div class="detail-status" id="sale-draft-tools" ${draft?'':'hidden'}>
      <strong>${draft?'Unfinished sale recovered':'Sale saved in this tab'}</strong>
      ${btn('Discard draft',null,'id="discard-sale-draft"','small')}</div>
    ${exchange?`<p class="detail-note">Return credit from <strong>${orderNo(exchange.id)}</strong> · ${cash(exchange.refund_due)} available</p>`:''}
    <div class="sale-search">${productInput(true)}
      ${btn('Browse medicines',null,action('add-line')+' aria-keyshortcuts="Control+I Meta+I"','small')}</div>
    <section class="sale-cart" aria-labelledby="sale-items-heading">
      <div class="transaction-section-head"><h3 id="sale-items-heading">Medicines in this sale</h3><span id="sale-count" class="form-help"></span></div>
      <p class="empty sale-empty">Choose a medicine from the search results to add it.</p>
      <div id="lines"></div><span class="sr-only" id="cart-status" role="status"></span>
    </section>
    <div class="transaction-basics">
      ${exchange?`<div><small class="form-help">Customer</small><p>${esc(exchange.customer)}</p></div>`:
        `<label>Customer<select name="customer_id">${option('','Walk-in customer')}${customers.map(contact=>option(contact.id,contact.name)).join('')}</select></label>`}
      <label>Slip format<select name="slip_type">${option('normal','Normal Slip',!doctorByDefault)}${option('doctor','Doctor Slip',doctorByDefault)}</select></label>
      ${bases.length>1?`<label>Pricing method<select name="price_basis">${bases.map(basis=>option(basis.key,basis.label)).join('')}</select></label>`:''}
    </div>
    <fieldset id="controlled-prescription" class="transaction-payment" hidden disabled>
      <legend>Prescription details</legend>
      <p class="form-help">A pharmacist must approve this order before the stockroom can mark it ready.</p>
      <div class="form-grid">${controlledFields()}</div>
    </fieldset>
    <details class="form-disclosure"><summary>Sale options <small>Sale type, ${data.discount_limit?'discount and ':''}stockroom note</small></summary>
      <div class="form-disclosure-body"><div class="form-grid">
      <label>Sale module<select name="sale_channel">${option('cash_sale','Cash Sale')}${option('point_of_sale','Point of Sale')}</select></label>
      ${data.discount_limit?textField('discount','Sale discount (%)',0,`type="number" min="0" max="${data.discount_limit/100}" step="0.01"`):''}</div>
      ${textField('notes','Stockroom note','','maxlength="250"')}</div></details>
    <div class="order-total transaction-total">Order total <strong id="line-total">Rs 0</strong></div>
    ${exchange?`<div class="detail-status" id="exchange-preview" aria-live="polite"></div>`:''}`,form=>{
      if (picker.value.trim()||!cart.size) {
        picker.setCustomValidity(cart.size?'Select a medicine from the results or clear your search.':'Add a medicine before sending the sale.');
        picker.reportValidity();
        return;
      }
      const fields=formData(form);
      const price_basis=basis();
      const lines=[...cart.values()].map(({product,row})=>{
        const directions=row.querySelector('.dose-fields:not(:disabled)');
        return {product_id:product.id,quantity:row.querySelector('[name="quantity"]').value,quoted_price:product.sale_prices?.[price_basis],
          ...(directions?{directions:Object.fromEntries([...directions.querySelectorAll('input')].map(input=>[input.name,input.value]))}:{})};
      });
      const needsApproval=lines.some(line=>cart.get(line.product_id)?.product.controlled);
      const replacement=exchange?{exchange_from:exchange.id,customer_id:exchange.customer_id}:null;
      submit('orders',{...fields,...replacement,price_basis,lines,client_key:clientKey},needsApproval?'Order sent for pharmacist approval.':'Order sent to the stockroom.',
        result=>exchange?orderDetails(result.id):orderForm(undefined,result.id),()=>saveSaleDraft(draftKey,null));
    },'Send to stockroom',true);
  const form=dialog.querySelector('form');
  const search=form.querySelector('.sale-search');
  const picker=search.querySelector('.product-picker');
  const rows=form.querySelector('#lines');
  const slip=form.elements.slip_type;
  const announce=message=>{form.querySelector('#cart-status').textContent=message;};
  const basis=()=>form.elements.price_basis?.value||bases[0]?.key||'sale_1';
  let restoring=!!draft;

  function rememberDraft() {
    if (restoring||!form.isConnected) return;
    const fields=Object.fromEntries(saleDraftFields.filter(key=>form.elements[key]).map(key=>[key,form.elements[key].value]));
    const items=[...cart.values()].map(({product,row})=>({
      id:product.id,quantity:row.querySelector('[name="quantity"]').value,
      schedule:Object.fromEntries([...row.querySelectorAll('.dose-fields input[type="number"]')].map(input=>[input.name,input.value]))
    }));
    if (items.length) saveSaleDraft(draftKey,{clientKey,fields,items});
    else saveSaleDraft(draftKey,null);
  }

  function update() {
    let total=0;
    const doctor=slip.value==='doctor';
    const discount=Math.round(Number(form.elements.discount?.value||0)*100);
    for (const {product,row} of cart.values()) {
      const directions=row.querySelector('.dose-fields');
      directions.hidden=directions.disabled=!doctor;
      const quantity=row.querySelector('[name="quantity"]');
      const price=product.sale_prices?.[basis()];
      quantity.setCustomValidity(price===undefined?'The selected pricing method is unavailable for this medicine.':'');
      const net=price===undefined?0:Number(quantity.value)*(price-Math.floor((price*discount+5000)/10000));
      row.querySelector('.sale-line-amount').textContent=price===undefined?'Price unavailable':cash(net);
      total+=net;
    }
    const needsApproval=[...cart.values()].some(({product})=>product.controlled);
    const prescription=form.querySelector('#controlled-prescription');
    prescription.hidden=prescription.disabled=!needsApproval;
    form.querySelector('[type="submit"]').textContent=needsApproval?'Send for approval':'Send to stockroom';
    form.querySelector('.sale-empty').hidden=cart.size>0;
    form.querySelector('#sale-draft-tools').hidden=!cart.size;
    form.querySelector('.modal-footer [data-action="close"]').textContent=cart.size?'Save & close':'Cancel';
    form.querySelector('#sale-count').textContent=cart.size?fmt.format(cart.size)+' '+(cart.size===1?'medicine':'medicines'):'';
    form.querySelector('#line-total').textContent=cash(total);
    if (exchange) {
      const credit=Math.min(total,exchange.refund_due);
      form.querySelector('#exchange-preview').textContent=
        `Return credit ${cash(credit)} · Collect ${cash(total-credit)} · Credit left ${cash(exchange.refund_due-credit)}`;
    }
    rememberDraft();
  }

  function add(input,product,scan) {
    let entry=cart.get(product.id);
    if (!entry) {
      if (cart.size>=100) {
        input.setCustomValidity('A sale can include up to 100 medicines.');
        input.reportValidity();
        return;
      }
      rows.insertAdjacentHTML('beforeend',`<div class="line-item sale-line" data-product-id="${product.id}">
        <div class="sale-medicine"><strong>${esc(product.name)}</strong> ${product.controlled?badge('picking','Controlled'):''}
          ${medicineDescription(product)?`<small class="cell-sub">${esc(medicineDescription(product))}</small>`:''}
          <small class="cell-sub">${esc(product.sku)} · ${fmt.format(product.available)} ${esc(product.unit)} available</small></div>
        ${textField('quantity','Quantity',1,`type="number" min="1" max="${Math.min(product.available,10000000)}" required`)}
        <div class="line-amount"><small>Amount</small><span class="sale-line-amount"></span></div>
        <button type="button" class="icon-btn remove-line" aria-label="Remove ${esc(product.name)}">${icon('close',17)}</button>
        ${saleDoseFields()}</div>`);
      entry={product,row:rows.lastElementChild};
      cart.set(product.id,entry);
    } else {
      const quantity=entry.row.querySelector('[name="quantity"]');
      if (Number(quantity.value)>=Number(quantity.max)) {
        input.setCustomValidity(`${product.name} has ${fmt.format(product.available)} available.`);
        input.reportValidity();
        return;
      }
      quantity.value=Number(quantity.value)+1;
    }
    input.value='';
    input.setCustomValidity('');
    if (view) view.disabled=true;
    update();
    const quantity=entry.row.querySelector('[name="quantity"]');
    announce(`${product.name}, quantity ${quantity.value}.`);
    if (scan&&slip.value!=='doctor') input.focus();
    else { quantity.focus(); quantity.select(); }
  }

  const showProducts=setupProductPicker(search,available,productLookup(available),add);
  form.querySelector('[data-action="add-line"]').addEventListener('click',()=>{
    picker.focus();
    showProducts(picker);
  });
  form.addEventListener('input',event=>{
    if (event.target===picker) picker.setCustomValidity('');
    update();
  });
  rows.addEventListener('keydown',event=>{
    if (event.key!=='Enter'||event.ctrlKey||event.altKey||event.metaKey||event.isComposing||event.target.tagName!=='INPUT') return;
    event.preventDefault();
    if (!event.target.reportValidity()) return;
    const inputs=[...event.target.closest('.sale-line').querySelectorAll('input:not(:disabled)')];
    (inputs[inputs.indexOf(event.target)+1]||picker).focus();
  });
  rows.addEventListener('click',event=>{
    const remove=event.target.closest('.remove-line');
    if (!remove) return;
    const row=remove.closest('.sale-line');
    cart.delete(Number(row.dataset.productId));
    row.remove();
    update();
    picker.focus();
  });
  const view=form.querySelector('.sale-sent button');
  form.addEventListener('input',()=>{if (view) view.disabled=true;},{once:true});
  form.querySelector('#discard-sale-draft')?.addEventListener('click',()=>{
    if (!window.confirm('Discard the unfinished sale in this tab?')) return;
    saveSaleDraft(draftKey,null);
    orderForm(undefined,undefined,exchange);
  });
  if (draft) {
    for (const [key,value] of Object.entries(draft.fields||{})) {
      const field=form.elements[key];
      if (field&&(field.tagName!=='SELECT'||[...field.options].some(option=>option.value===value))) field.value=value;
    }
    const missing=[];
    for (const item of draft.items||[]) {
      const product=data.products.find(product=>product.id===item.id);
      if (!product) {missing.push(item.id);continue;}
      add(picker,product,false);
      const row=cart.get(product.id).row;
      row.querySelector('[name="quantity"]').value=item.quantity;
      for (const input of row.querySelectorAll('.dose-fields input[type="number"]')) input.value=item.schedule?.[input.name]||'';
      if (!product.available) missing.push(product.name);
    }
    if (missing.length) form.querySelector('.form-error').textContent='Review unavailable items from the recovered sale before sending it.';
    restoring=false;
    update();
    picker.focus();
  } else {
    const initial=available.find(product=>product.id===productId);
    if (initial) add(picker,initial,false);
    else { update(); picker.focus(); }
  }
  if (pendingSearch) {
    picker.value=pendingSearch;
    picker.dispatchEvent(new Event('input',{bubbles:true}));
  }
  if (pendingShortcut) picker.dispatchEvent(new KeyboardEvent('keydown',{key:pendingShortcut,bubbles:true,cancelable:true}));
  form.dataset.saleDraft=draftKey;
}

function saleDoseFields() {
  return `<fieldset class="dose-fields" hidden disabled><legend>Prescribed directions</legend><div class="dose-inputs">
    ${Object.entries(doseTimes).map(([key,label])=>textField(key,label,'','type="number" inputmode="decimal" min="0" max="999" step="0.01"')).join('')}
    ${textField('note','Instructions or duration (optional)','','maxlength="250"')}</div>
    <small class="form-help">Enter the prescribed quantities. Use 0 for a skipped time, or leave all three blank.</small></fieldset>`;
}

async function purchaseForm(productId,draft) {
  if (!await requireCatalogue()) return;
  const suppliers = data.contacts.filter(c=>c.kind==='supplier');
  if (!suppliers.length || !data.products.length) {
    modal('Receive stock','A purchase needs a supplier and a product.',`<div class="heading-actions">${!suppliers.length?btn('Add supplier','plus',action('new-supplier')):''}${!data.products.length?btn('Add product','plus','id="purchase-add-product"'):''}</div>`);
    dialog.querySelector('#purchase-add-product')?.addEventListener('click',()=>productForm(undefined,result=>purchaseForm(result.id)));
    return;
  }
  modal(draft?.id?'Edit purchase draft':'Receive stock','Enter the supplier invoice and the batches that arrived.',`
    <div class="transaction-basics"><label>Supplier<select name="supplier_id" aria-label="Supplier" required>${option('','Choose a supplier')}${suppliers.map(c=>option(c.id,c.name,c.id===draft?.supplier_id)).join('')}</select></label>
    ${textField('invoice','Invoice number',draft?.invoice,'required maxlength="250"')}</div>
    <section class="transaction-section" aria-labelledby="purchase-items-heading">
      <div class="transaction-section-head"><h3 id="purchase-items-heading">Received batches</h3><p class="form-help">Add one line per batch.</p></div>
      <div id="lines"></div>
      <div class="heading-actions">${btn('Add item','plus',action('add-line'),'small')}${btn('Add new product','plus','id="purchase-add-product"','small')}</div>
    </section>
    <section class="transaction-payment" aria-labelledby="purchase-payment-heading"><h3 id="purchase-payment-heading">Supplier payment</h3>
      <label>Payment status<select name="payment_status">${option('unpaid','Unpaid',!draft?.paid)}${option('paid','Paid in full',draft?.paid)}</select></label>
      <fieldset id="purchase-method" hidden disabled>${methodField()}</fieldset></section>
    <div class="order-total transaction-total">Purchase total <strong id="line-total">Rs 0</strong></div>
    <p class="form-help">Save draft to finish later. Post purchase to add stock and update the supplier balance.</p>`,(form,submitter)=>{
      const lines = readSaleLines(data.products,true);
      if (!lines) return;
      const fields = formData(form);
      const saveDraft=submitter?.value==='draft';
      const version=draft?{draft_id:draft.id,revision:draft.revision}:{};
      submit(saveDraft?'purchase-drafts':'purchases',{...fields,...version,paid:fields.payment_status==='paid',lines},
        saveDraft?'Purchase draft saved.':'Purchase posted and stock updated.',()=>navigate('purchases'));
    },'Post purchase',true);
  const form=dialog.querySelector('form');
  const postButton=form.querySelector('[type="submit"]');
  postButton.insertAdjacentHTML('beforebegin','<button type="submit" class="btn" id="save-purchase-draft" value="draft">Save draft</button>');
  const paymentStatus=form.elements.payment_status;
  const fieldset=form.querySelector('#purchase-method');
  function showPaymentFields() {
    fieldset.hidden=fieldset.disabled=paymentStatus.value!=='paid';
  }
  paymentStatus.addEventListener('change',showPaymentFields);
  showPaymentFields();
  if (draft?.method && Array.from(form.elements.method.options).some(option=>option.value===draft.method)) {
    form.elements.method.value=draft.method;
    form.elements.method.dispatchEvent(new Event('change'));
    if (draft.bank_id) form.elements.bank_id.value=draft.bank_id;
  }
  configureLines(true,data.products,productId,draft?.lines);
  function addProduct() {
    const fields=formData(form);
    const lookup=productLookup(data.products);
    const lines=[...form.querySelectorAll('.line-item')].map(row=>{
      const input=row.querySelector('.product-picker');
      const selected=lookup(input);
      return {product_id:selected?.id,product_input:input.value,
        ...Object.fromEntries(['quantity',...purchaseFields].map(key=>[key,row.querySelector(`[name="${key}"]`).value]))};
    });
    const snapshot={...draft,...fields,lines,supplier_id:Number(fields.supplier_id),paid:fields.payment_status==='paid'};
    const resume=()=>purchaseForm(undefined,snapshot);
    productForm(undefined,result=>{
      const replacement={product_id:result.id,quantity:1};
      const empty=lines.findIndex(line=>!line.product_input.trim());
      if (empty>=0) lines[empty]=replacement;
      else if (lines.length<100) lines.push(replacement);
      resume();
    },resume);
  }
  dialog.querySelector('#purchase-add-product').addEventListener('click',addProduct);
  form.addEventListener('keydown',event=>{
    if (event.key==='F5') {
      event.preventDefault();
      addProduct();
    }
  });
  dialog.querySelector('[name="supplier_id"]')?.focus();
}

function readSaleLines(products,purchase=false) {
  const lines = [];
  const lookup=productLookup(products);
  const rows = [...dialog.querySelectorAll('.line-item')];
  const filled = rows.filter(row=>row.querySelector('.product-picker').value.trim());
  for (const row of filled.length?filled:rows) {
    const input = row.querySelector('.product-picker');
    const product = lookup(input);
    if (!product) {
      input.setCustomValidity('Choose a product from the list.');
      input.reportValidity();
      return null;
    }
    const line = {product_id:product.id,quantity:row.querySelector('[name="quantity"]').value};
    if (purchase) {
      for (const key of purchaseFields) line[key]=row.querySelector(`[name="${key}"]`).value;
      if (line.purchase_unit==='pack') line.pack_size=product.pack_size??1;
    }
    lines.push(line);
  }
  return lines;
}

const purchaseFields=['lot','expiry','cost','purchase_unit','bonus','discount_kind','discount','gst','advance_tax'];
const purchaseDefaults={purchase_unit:'unit',bonus:0,discount_kind:'amount',discount:0,gst:0,advance_tax:0};

function configureLines(purchase,products,productId,draftLines) {
  const lines = dialog.querySelector('#lines');
  const lookup=productLookup(products);
  const entry = `<div class="line-item ${purchase?'purchase-line':''}">
      ${productInput()}${purchase?`<label class="purchase-unit">Buy by<select name="purchase_unit">${option('unit','Units')}${option('pack','Packs')}</select></label>`:''}
      ${textField('quantity','Quantity',1,'type="number" min="1" max="10000000" required')}
      ${purchase?textField('lot','Batch number','','required maxlength="250"')+textField('expiry','Expiry','','type="date" required min="'+data.today+'"')+textField('cost','<span class="purchase-cost-label">Unit cost (Rs)</span>','','type="number" min="0" step="0.01" required'):
      textField('refund_price','Refund per unit (Rs)','','type="number" min="0.01" step="0.01"')}
      <button type="button" class="icon-btn remove-line" aria-label="Remove item">${icon('close',17)}</button>
      ${purchase?`<details class="form-disclosure purchase-extras"><summary>Bonus, discount and tax <small></small></summary><div class="purchase-terms">
      ${textField('bonus','Bonus quantity',0,'type="number" min="0" step="1"')}
      <label>Discount type<select name="discount_kind">${option('amount','Flat PKR')}${option('percent','Percent')}</select></label>
      ${textField('discount','Discount',0,'type="number" min="0" step="0.01"')}
      ${textField('gst','GST (%)',0,'type="number" min="0" max="100" step="0.01"')}
      ${textField('advance_tax','Advance tax (%)',0,'type="number" min="0" max="100" step="0.01"')}
      </div><p class="form-help">Enter bonus in the selected unit or pack. Taxes apply after the discount.</p></details>
      <small class="cell-sub purchase-line-summary" aria-live="polite"></small>`:''}
      </div>`;
  function update() {
    const rows = [...lines.querySelectorAll('.line-item')];
    let total = 0;
    for (const row of rows) {
      const product=lookup(row.querySelector('.product-picker'));
      const count=Number(row.querySelector('[name="quantity"]').value);
      const price=Math.round(Number(row.querySelector(purchase?'[name="cost"]':'[name="refund_price"]').value)*100);
      const gross=price*count;
      if (purchase) {
        const value=key=>row.querySelector(`[name="${key}"]`).value;
        const discountInput=Number(value('discount'));
        const percent=(amount,rate)=>{
          const points=Math.round(Number(rate)*100);
          return Number.isSafeInteger(amount)&&Number.isSafeInteger(points)?Number((BigInt(amount)*BigInt(points)+5000n)/10000n):0;
        };
        const valid=Number.isSafeInteger(gross)&&gross>=0;
        const discount=valid&&(value('discount_kind')==='percent'?percent(gross,discountInput):Math.round(discountInput*100));
        const net=valid&&gross-discount;
        const tax=net>=0?percent(net,value('gst'))+percent(net,value('advance_tax')):0;
        const byPack=value('purchase_unit')==='pack';
        const costLabel=row.querySelector('.purchase-cost-label');
        const costText=byPack?'Pack cost (Rs)':'Unit cost (Rs)';
        if (costLabel.textContent!==costText) costLabel.textContent=costText;
        const multiplier=byPack?product?.pack_size??1:1;
        const units=(count+Number(value('bonus')))*multiplier;
        const charge=valid&&net>=0?net+tax:0;
        total+=charge;
        const extras=[['bonus','Bonus'],['discount','Discount'],['gst','GST'],['advance_tax','Advance tax']]
          .filter(([name])=>Number(value(name))>0).map(([,label])=>label).join(' · ');
        row.querySelector('.purchase-extras summary small').textContent=extras;
        const summary=row.querySelector('.purchase-line-summary');
        const summaryText=`${fmt.format(units)} units received · ${cash(charge)}`;
        if (summary.textContent!==summaryText) summary.textContent=summaryText;
      } else {
        total+=gross;
      }
      row.querySelector('.remove-line').disabled = rows.length===1;
    }
    dialog.querySelector('#line-total').textContent = cash(total);
  }
  lines.innerHTML = entry;
  if (draftLines?.length) {
    lines.innerHTML=entry.repeat(draftLines.length);
    for (const [index,line] of draftLines.entries()) {
      const row=lines.children[index];
      const product=products.find(product=>product.id===line.product_id);
      row.querySelector('.product-picker').value=product?productLabel(product):line.product_input||'';
      for (const key of ['quantity',...purchaseFields]) row.querySelector(`[name="${key}"]`).value=line[key]??purchaseDefaults[key]??'';
    }
  }
  const preselected=products.find(product=>product.id===productId);
  if (preselected) lines.querySelector('.product-picker').value=productLabel(preselected);
  function nextLine(row) {
    if (row?.nextElementSibling) {
      row.nextElementSibling.querySelector('.product-picker').focus();
    } else if (lines.childElementCount<100) {
      lines.insertAdjacentHTML('beforeend',entry);
      lines.lastElementChild.querySelector('.product-picker').focus();
    }
    update();
  }
  dialog.querySelector('[data-action="add-line"]').addEventListener('click',()=>nextLine());
  lines.addEventListener('input',event=>{event.target.setCustomValidity('');update();});
  lines.addEventListener('change',update);
  function chooseProduct(input,product) {
    const row=input.closest('.line-item');
    input.value=productLabel(product);
    if (!purchase&&!row.querySelector('[name="refund_price"]').value) row.querySelector('[name="refund_price"]').value=product.price/100;
    const quantity=row.querySelector('[name="quantity"]');
    quantity.focus();
    quantity.select();
    update();
  }
  setupProductPicker(lines,products,lookup,chooseProduct);
  lines.addEventListener('keydown',event=>{
    const field=event.target;
    if (event.defaultPrevented||event.key!=='Enter'||event.ctrlKey||event.metaKey||event.altKey||field.tagName!=='INPUT') return;
    const row=field.closest('.line-item');
    const steps=purchase?['quantity','lot','expiry','cost']:['quantity','refund_price'];
    const index=steps.indexOf(field.name);
    if (index<0) return;
    event.preventDefault();
    if (!field.reportValidity()) return;
    const next=row.querySelector(`[name="${steps[index+1]}"]`);
    if (next) next.focus();
    else nextLine(row);
  });
  lines.addEventListener('click',event=>{
    const remove = event.target.closest('.remove-line');
    if (!remove||lines.childElementCount<=1) return;
    const row=remove.closest('.line-item');
    const target=row.nextElementSibling||row.previousElementSibling;
    row.remove();
    target.querySelector('.product-picker').focus();
    update();
  });
  update();
}

function orderDetails(id) {
  const order = workspaceRecord('orders',id);
  if (!order) return fetchWorkspaceRecord('orders',id,orderDetails);
  const showPrices = !isStockroom();
  const headers = showPrices?['Medicine','Quantity','Unit price','Amount']:['Medicine','Quantity'];
  const items = table(headers,order.lines.map(l=>`<tr><td class="primary-cell">${esc(l.name)}
    ${showPrices&&order.slip_type==='doctor'?printMedicineDirections(l.directions):''}</td><td>${l.quantity} ${esc(l.unit)}</td>${showPrices?`<td>${cash(l.price)}</td><td>${cash(l.price*l.quantity)}</td>`:''}</tr>`).join(''));
  const status = order.status;
  const allocations = status!=='cancelled' && order.batches.length ? pickingBatches(order) : '';
  const held=awaitingApproval(order);
  const picking = status==='picking' && canPick() && !held;
  const paying = status==='ready' && canPay() && !held;
  const credit=order.exchange_from?Math.min(order.total,order.exchange_available??order.exchange_applied):0;
  const amountToCollect=order.total-credit;
  const printing = ['paid','credit'].includes(status) && (canPay() || canCreateSale());
  const cancelling = (status==='picking' && staffRight('cancelled')) || (status==='ready' && isAdmin());
  const activityLabels = {picking:'Created',ready:'Prepared',credit:'Completed on account',paid:'Paid',cancelled:'Cancelled',receipt:'Payment received'};
  const activity = order.activity.length?`<details class="form-disclosure order-activity"><summary>Order activity</summary>
    <ul>${order.activity.map(entry=>`<li>${activityLabels[entry.status]} by ${esc(entry.name)} · ${dateLabel(entry.created)} at ${timeLabel(entry.created)}
      ${entry.details?` · ${esc(entry.details)}`:''}</li>`).join('')}</ul></details>`:'';
  const nextStep = {
    picking:picking?'Pick the reserved batches, then mark the order ready for payment.':'The stockroom will prepare this order.',
    ready:paying?'Collect payment and record how the customer paid.':'This order is ready at the cash counter.',
    paid:printing?'Payment recorded. The slip is ready to print.':'Payment recorded.',
    credit:'The amount due is on the customer ledger.',
    cancelled:'This order was cancelled.'
  }[status];
  modal(orderNo(id),`${esc(order.customer)} · ${dateLabel(order.created)} at ${timeLabel(order.created)}`,`
    ${invoiceOrigin(order.entered_by)}
    <div class="detail-status">${orderStatusBadge(order)}${showPrices&&order.slip_type==='doctor'?'<span>Doctor Slip</span>':''}
    ${order.returned?`<span>Returned ${cash(order.returned)} · Net invoice ${cash(order.net_total)}</span>`:''}
    ${status==='paid'?`<span>${order.payment==='On account'?'Settled through the customer ledger':`Payment · ${esc(paymentLabel(order.payment,order.bank||order.cash_drawer))}`}</span>`:''}</div>
    ${orderProgress(status)}
    <p class="order-next-step">${held?'An authorized pharmacist must review the prescription before this order can proceed.':nextStep}</p>
    ${held?`<div class="heading-actions">${data.can_approve_controlled?btn('Review prescription','check',action('controlled-approval',id),'primary'):''}
      ${btn('Refresh order','refresh',action('refresh-order-details',id),'small')}</div>`:''}
    ${order.controlled_review?.approved_at?`<p class="detail-note">Pharmacist approval by <strong>${esc(order.controlled_review.approver_name)}</strong> · ${dateTime(order.controlled_review.approved_at)}</p>`:''}
    ${order.notes?`<p class="detail-note"><strong>Stockroom note</strong> ${esc(order.notes)}</p>`:''}
    ${picking?allocations:''}
    ${order.exchange_from?`<p class="detail-note">Replacement for <strong>${orderNo(order.exchange_from)}</strong>
      ${showPrices?` · Return credit ${cash(credit)}`:''}</p>`:''}
    ${paying?`<section class="transaction-payment" aria-labelledby="order-payment-heading">
      <h3 id="order-payment-heading">Take payment</h3>
      <div class="order-total">Amount to collect <strong>${cash(amountToCollect)}</strong></div>
      ${!order.exchange_from||amountToCollect?methodField('payment'):'<p class="form-help">Return credit covers the full sale.</p>'}
      ${order.exchange_from?btn('Refresh credit',null,action('refresh-order-details',id),'small'):''}</section>`:''}
    <div class="inner-table">${items}</div>${picking?'':allocations}
    ${showPrices&&!paying?`<div class="order-total">Total <strong>${cash(order.total)}</strong></div>`:''}
    ${status==='credit'||order.returned?`<div class="order-total">Customer balance due <strong>${cash(order.due)}</strong></div>`:''}
    ${order.refund_due?`<p class="detail-note">Customer refund due ${cash(order.refund_due)}</p>`:''}
    ${isAdmin()&&['paid','credit'].includes(status)?btn('Sales returns','receipt',action('sale-returns',id)):''}
    ${printing?printControls('invoice',order.slip_type==='doctor'?'Print Doctor Slip':status==='paid'?'Print receipt':'Print invoice',action('print-order',id)):''}
    ${status==='ready'&&!held&&!order.exchange_from&&isAdmin()&&order.customer_id&&order.total>0?btn('Complete on account',null,action('credit-order',id)):''}
    ${status==='credit'&&isAdmin()?btn('Customer ledger','receipt',action('contact-ledger',order.customer_id)):''}
    ${cancelling?btn('Cancel order',null,action('cancel-order',id),'danger'):''}
    ${activity}`,
    picking?()=>submit('order-status',{id,action:'ready'},'Order is ready at the cash counter.'):
    paying?(form,button)=>submit('order-status',{id,action:'paid',...formData(form),
      ...(order.exchange_from?{quoted_credit:credit}:{})},amountToCollect?'Payment recorded.':'Replacement completed.',()=>{
        orderDetails(id);
        if (button?.value==='print') printReceipt(id);
      }):null,
    picking?'Mark ready for payment':order.exchange_from&&!amountToCollect?'Complete replacement':'Record payment',true);
  if (printing) bindPrintOptions(preview=>printReceipt(id,preview));
  if (paying) dialog.querySelector('.modal-footer button[type="submit"]').insertAdjacentHTML('afterend',
    `<button class="btn" type="submit" value="print">${order.exchange_from&&!amountToCollect?'Complete & print':'Pay & print'}</button>`);
}

function controlledFields(review={}) {
  return textField('prescription_ref','Prescription reference',review.prescription_ref,'required maxlength="250"')+
    textField('prescriber','Prescriber name',review.prescriber,'required maxlength="250"');
}

function reviewControlledOrder(id) {
  const order=workspaceRecord('orders',id);
  if (!data.can_approve_controlled||!order||!awaitingApproval(order)) return;
  modal('Review prescription',`Check the prescription against order ${orderNo(id)} before approving.`,`
    <div class="inner-table">${table(['Controlled medicine','Quantity'],order.lines.filter(line=>line.controlled)
      .map(line=>`<tr><td>${esc(line.name)}${medicineDescription(line)?`<small class="cell-sub">${esc(medicineDescription(line))}</small>`:''}</td>
      <td>${line.quantity} ${esc(line.unit)}</td></tr>`).join(''))}</div>
    <div class="form-grid">${controlledFields(order.controlled_review)}</div>`,
    form=>submit('controlled-approval',{id,...formData(form)},'Pharmacist approval recorded.',()=>orderDetails(id)),'Approve order',true);
}

function orderProgress(status) {
  if (status==='cancelled') return '';
  const current = {picking:1,ready:2,paid:3,credit:3}[status];
  return `<ol class="order-progress" aria-label="Order progress">
    ${['Order entered','Stockroom','Payment','Complete'].map((label,index)=>
      `<li ${index===current?'aria-current="step"':index<current?'class="done"':''}>${label}</li>`).join('')}
    </ol>`;
}

function pickingBatches(order) {
  const showShelf=order.status==='picking'&&canPick();
  const lines=showShelf?[...order.lines].sort((a,b)=>
    Number(!a.shelf_location)-Number(!b.shelf_location)||
    (a.shelf_location||'').localeCompare(b.shelf_location||'',undefined,{numeric:true})):order.lines;
  const rows = lines.map(line=>{
    const lots = order.batches.filter(b=>b.product_id===line.product_id).map(b=>
      `${esc(b.lot)} × ${b.quantity} (expires ${dateLabel(b.expiry)})`);
    const missing=order.completed_at?'Batch details unavailable':'No batch reserved';
    return `<li>${showShelf?`<span class="pick-shelf">${line.shelf_location?`Shelf ${esc(line.shelf_location)}`:'Shelf not set'}</span>`:''}
      <strong>${esc(line.name)}</strong> ${lots.join(' · ') || missing}</li>`;
  }).join('');
  return `<div class="pick-list"><strong>${order.completed_at?'Dispensed batches':'Reserved batches'}</strong><ul>${rows}</ul></div>`;
}

const printSizes = {invoice:['80','50','a4','a5'],ledger:['a4','a5']};
const defaultPaper=kind=>data.print_defaults?.[`${kind}_size`]||printSizes[kind][0];
const dateTime = stamp => `${dateLabel(stamp)} · ${timeLabel(stamp)}`;

function paperOptions(sizes, selected) {
  return sizes.map(size=>option(size,paperSizes[size].label,size===selected)).join('');
}

function designOptions(selected) {
  return Object.entries(printDesigns).map(([key,design])=>option(key,design.label,key===selected)).join('');
}

function printControls(kind, label, attributes='', paperLabel='Paper size') {
  const size=defaultPaper(kind);
  return `<div class="print-controls live-print-options">
    <label>${paperLabel}<select name="paper_size" aria-label="${paperLabel}">${paperOptions(printSizes[kind],size)}</select></label>
    <label>Design<select name="print_design">${designOptions(data.print_designs?.[size]||'classic')}</select></label>
    ${label?btn(label,'print',attributes,'primary'):''}</div>
    ${label?`<details class="form-disclosure live-print-preview"><summary>Preview print</summary>
      <div class="preview-stage"><article data-live-print-preview aria-label="Print preview"></article></div></details>`:''}`;
}

function fitPrintPreview(paper,size,stage) {
  const width=paperSizes[size].width*96/25.4;
  paper.style.setProperty('--zoom',Math.min(1,Math.max(.25,(stage.clientWidth-30)/width)));
}

function bindPrintOptions(preview) {
  const form=dialog.querySelector('form');
  const size=form.elements.paper_size;
  if (!size) return;
  const design=form.elements.print_design;
  const details=form.querySelector('.live-print-preview');
  function updatePreview() { if (details?.open) preview?.(true); }
  size.addEventListener('change',()=>{
    design.value=data.print_designs?.[size.value]||'classic';
    updatePreview();
  });
  design.addEventListener('change',updatePreview);
  details?.addEventListener('toggle',updatePreview);
}

async function printDocument(kind, payload, preview=false) {
  if (!preview&&printPreparing) return;
  const control=dialog.querySelector('[name="paper_size"]');
  const designControl=dialog.querySelector('[name="print_design"]');
  const button=dialog.querySelector('.print-controls button');
  const selection=control?.value;
  const design=designControl?.value;
  const size=printSizes[kind].includes(selection)?selection:defaultPaper(kind);
  const output=document.querySelector('#print-receipt');
  const target=preview?dialog.querySelector('[data-live-print-preview]'):null;
  if (!preview) {
    printPreparing=true;
    if (button) button.disabled=true;
  }
  try {
    const profile=await fetchPharmacyProfile();
    if (!profile || !control?.isConnected || !dialog.open) return;
    if (preview) {
      if (control.value!==selection||designControl?.value!==design) return;
      renderPrintLayout(target,kind,size,{...payload,...printBranding(profile),design});
      fitPrintPreview(target,size,target.parentElement);
      return;
    }
    const paper=document.createElement('article');
    renderPrintLayout(paper,kind,size,{...payload,...printBranding(profile),design});
    const logo=paper.querySelector('.printed-logo');
    if (logo) {
      try { await logo.decode(); }
      catch { throw new Error('The pharmacy logo could not be loaded. Please try printing again.'); }
    }
    if (!control.isConnected || !dialog.open) return;
    output.replaceChildren(paper);
    let height=paperSizes[size].height;
    if (thermalSize(size)) {
      output.classList.add('print-measuring');
      height=Math.ceil(paper.getBoundingClientRect().height*25.4/96)+2;
      output.classList.remove('print-measuring');
    }
    const margin=thermalSize(size)?0:size==='a5'?9:14;
    document.querySelector('#live-paper-rule').textContent=pageRule(size,height,margin);
    window.print();
  } catch(error) {
    if (target?.isConnected) target.textContent=error.message;
    else if (!preview) toast(error.message);
  } finally {
    if (!preview) {
      printPreparing=false;
      if (button) button.disabled=false;
    }
  }
}

function printReceipt(id,preview=false) {
  const order=workspaceRecord('orders',id);
  if (!order || !['paid','credit'].includes(order.status) || (!canPay() && !canCreateSale())) return;
  const payments=[];
  if (order.exchange_applied>0) {
    payments.push({label:`Return credit from ${orderNo(order.exchange_from)}`,value:cash(order.exchange_applied)});
    payments.push({label:'Amount collected',value:cash(order.total-order.exchange_applied)});
  }
  if (order.discount_rate) payments.push({label:'Sale discount',value:`${order.discount_rate/100}%`});
  if (order.payment==='On account') {
    payments.push({label:'Payment',value:order.due?'On account':'Settled through customer ledger'});
    for (const entry of order.activity.filter(item=>item.status==='receipt')) {
      payments.push({label:`Received by ${entry.name}`,value:entry.details});
    }
  } else {
    payments.push({label:'Paid by',value:order.payment});
    if (order.bank) payments.push({label:'Bank',value:order.bank});
    if (order.cash_drawer) payments.push({label:'Cash drawer',value:order.cash_drawer});
    const payer=order.activity.find(entry=>entry.status==='paid');
    if (payer) payments.push({label:'Payment recorded by',value:payer.name});
  }
  const doctorSlip=order.slip_type==='doctor';
  printDocument('invoice',{
    title:doctorSlip?'Doctor Slip':'Sales invoice',doctorSlip,reference:orderNo(order.id),date:dateTime(order.completed_at || order.created),
    contactLabel:'Customer',contact:order.customer,enteredBy:order.entered_by,total:order.total,returned:order.returned,due:order.due,payments,
    items:order.lines.map(line=>({name:line.name,quantity:line.quantity,rate:line.price,amount:line.price*line.quantity,directions:line.directions,
      batch:order.batches.filter(batch=>batch.product_id===line.product_id).map(batch=>`${batch.lot} × ${batch.quantity}`).join(' · ')}))
  },preview);
}

function printPurchase(id,preview=false) {
  const purchase=workspaceRecord('purchases',id);
  if (!purchase || !isAdmin()) return;
  const payments=purchase.payments.map(payment=>({label:cash(payment.amount),value:paymentLabel(payment.method,payment.bank)||'Recorded payment'}));
  for (const entry of purchase.activity.filter(item=>item.action==='Recorded supplier payment')) {
    payments.push({label:'Payment recorded by',value:entry.staff_name});
  }
  if (!payments.length) payments.push({label:'Payment status',value:purchase.due?'Unpaid':'No balance due'});
  printDocument('invoice',{
    title:'Purchase invoice',reference:purchase.invoice,date:dateTime(purchase.created),
    contactLabel:'Supplier',contact:purchase.supplier,enteredBy:purchase.entered_by,total:purchase.total,returned:purchase.returned,due:purchase.due,payments,
    items:purchase.lines.map(line=>({name:line.name,batch:line.lot,quantity:line.quantity,rate:line.cost,amount:line.line_total??line.cost*line.quantity}))
  },preview);
}

async function showInvoiceReturns(kind,id) {
  if (!isAdmin()) return;
  const sale=kind==='sale';
  const title=sale?'Sales returns':'Purchase returns';
  modal(title,'Returns against the original invoice.','<p>Loading returns…</p>',null,'',true);
  const loading=dialog.querySelector('.modal-body');
  try {
    const response=await fetch(branchApi('/api/invoice-returns?'+new URLSearchParams({kind,id})));
    const result=await response.json();
    if (!loading.isConnected || !dialog.open) return;
    if (response.status===401) {await loadSession();return;}
    if (!response.ok) throw new Error(result.error);
    const available=result.lines.filter(item=>item.max_quantity>0);
    const refund=Math.max(0,-result.balance.balance);
    const notes=result.returns.map(note=>`<div class="return-note">
      <div class="detail-status"><strong>${esc(note.reference)}</strong><span>${dateLabel(note.created)} · ${esc(note.staff_name||'Unavailable')}</span></div>
      <p>${esc(note.reason)}</p>
      <ul>${note.lines.map(line=>`<li>${esc(line.name)} × ${line.quantity}${line.lot?` · ${esc(line.lot)}`:''}
         ${sale?` · ${line.stock_change?'Restocked':'Not restocked'}`:''}</li>`).join('')}</ul>
      <div class="order-total">Return total <strong>${cash(note.total)}</strong></div>
      ${btn('Print return note','print',`data-print-return="${note.id}"`,'small')}</div>`).join('');
    const refunds=result.refunds.map(entry=>`<tr><td>RF-${String(entry.id).padStart(4,'0')}</td><td>${dateLabel(entry.created)}</td>
      <td>${esc(entry.staff_name||'Unavailable')}</td><td>${esc(paymentLabel(entry.method,entry.bank||entry.cash_drawer))}</td>
      <td class="primary-cell">${cash(entry.amount)}</td></tr>`).join('');
    modal(title,`Original invoice ${esc(result.invoice)}`,`
      <div class="detail-status"><span>Returned ${cash(result.balance.returned)}</span>
        <span>Invoice balance ${cash(Math.max(0,result.balance.balance))}</span><strong>Refund due ${cash(refund)}</strong></div>
      <div class="heading-actions">${available.length?btn(sale?'New sales return':'New purchase return','plus','id="start-return"','primary'):''}
        ${sale&&refund?btn('Use credit for replacement','cart','id="start-replacement"','primary'):''}
        ${refund?btn(sale?'Record customer refund':'Record supplier refund',null,'id="start-refund"'):''}</div>
      ${notes?`${printControls('invoice',null,'','Return note paper size')}${notes}`:'<p>No returns recorded for this invoice.</p>'}
      ${result.exchanges?.length?`<div class="inner-table">${table(['Replacement invoice','Credit used','Applied by'],
        result.exchanges.map(item=>`<tr><td>${orderNo(item.target_order_id)}</td><td>${cash(item.amount)}</td><td>${esc(item.staff_name)}</td></tr>`).join(''))}</div>`:''}
      ${refunds?`<div class="inner-table">${table(['Refund','Date','Recorded by','Method','Amount'],refunds)}</div>`:''}`,
      null,'',true);
    bindPrintOptions();
    const back=()=>showInvoiceReturns(kind,id);
    dialog.querySelector('#start-return')?.addEventListener('click',()=>invoiceReturnForm(kind,id,result.invoice,available,back));
    dialog.querySelector('#start-replacement')?.addEventListener('click',()=>{
      const source=workspaceRecord('orders',id);
      if (source) orderForm(undefined,undefined,{...source,refund_due:refund});
    });
    dialog.querySelector('#start-refund')?.addEventListener('click',()=>invoiceRefundForm(kind,id,result.invoice,refund,back));
    for (const button of dialog.querySelectorAll('[data-print-return]')) {
      const note=result.returns.find(item=>item.id===Number(button.dataset.printReturn));
      button.addEventListener('click',()=>printReturnNote(kind,id,result.invoice,note));
    }
  } catch(error) {
    if (loading.isConnected) loading.textContent=error.message;
  }
}

function invoiceReturnForm(kind,invoiceId,reference,items,back) {
  const sale=kind==='sale';
  const request_key=crypto.randomUUID();
  const rows=items.map((item,index)=>`<tr><td class="primary-cell">${esc(item.name)}<small class="cell-sub">
    ${item.lot?`Batch ${esc(item.lot)}`:'Batch unavailable'}</small></td>
    <td>${item.max_quantity}</td><td class="nowrap">${cash(item.price)}</td>
    <td><input class="return-quantity" name="return-${index}" aria-label="${esc(item.name)} return quantity, ${esc(item.lot||'unverified batch')}"
      type="number" min="0" max="${item.max_quantity}" step="1" value="0"></td>
    ${sale?`<td>${item.can_restock?`<label class="return-restock"><input name="restock-${index}" type="checkbox"> Restock</label>`:
    '<small>Unavailable</small>'}</td>`:''}</tr>`).join('');
  modal(sale?'New sales return':'New purchase return',`Original invoice ${esc(reference)}`,`
    <p class="form-help">${sale?'Mark saleable units for restocking. Other returned units are recorded without increasing stock.':
      'Returned units are deducted from the original batch. Reserved stock is excluded from the eligible quantity.'}</p>
    <div class="inner-table">${table(['Item','Eligible','Unit price','Return quantity',...(sale?['Stock']:[])],rows)}</div>
    ${textField('reason','Reason for return','','required maxlength="250"')}
    <div class="order-total">Return value <strong id="return-total">Rs 0</strong></div>`,form=>{
      const lines=items.map((item,index)=>({key:item.key,quantity:Number(form.elements[`return-${index}`].value),
        restock:form.elements[`restock-${index}`]?.checked===true})).filter(line=>line.quantity>0);
      if (!lines.length) {form.querySelector('.form-error').textContent='Enter a return quantity for at least one item.';return;}
      submit('invoice-returns',{kind,invoice_id:invoiceId,reason:form.elements.reason.value,lines,request_key},
        'Return recorded. Stock and balances updated.',back);
    },'Record return',true);
  const form=dialog.querySelector('form');
  form.addEventListener('input',()=>{
    const total=items.reduce((sum,item,index)=>{
      const quantity=Number(form.elements[`return-${index}`].value);
      if (!Number.isSafeInteger(quantity)||quantity<=0) return sum;
      if (sale) return sum+item.price*quantity;
      const total=BigInt(item.line_total), units=BigInt(item.quantity), prior=BigInt(item.returned_quantity);
      return sum+Number((prior+BigInt(quantity))*total/units-prior*total/units);
    },0);
    form.querySelector('#return-total').textContent=cash(total);
  });
}

function openSaleReturns() {
  modal('Open cash returns','Review refunds recorded without an original invoice.',`
    <div class="inner-table">${table(['Reference','Customer','Recorded by','Date','Refund'],(data.open_sale_returns||[]).map(row=>
      `<tr><td>OSR-${String(row.id).padStart(4,'0')}<small class="cell-sub">${esc(row.reason)}</small></td><td>${esc(row.customer)}</td>
      <td>${esc(row.staff_name||'Unavailable')}</td><td>${dateTime(row.created)}</td><td>${cash(row.total)}</td></tr>`).join(''),
      'No open cash returns recorded yet.')}</div>${btn('New open cash return','plus',action('new-open-return'),'primary')}`,null,'',true);
}

async function openSaleReturnForm() {
  if (!await requireCatalogue()) return;
  const customers=data.contacts.filter(contact=>contact.kind==='customer');
  const products=data.products;
  const request_key=crypto.randomUUID();
  modal('Open cash return','Record a cash refund when the original invoice cannot be found.',`
    <label>Customer<select name="customer_id">${option('','Walk-in customer')}${customers.map(c=>option(c.id,c.name)).join('')}</select></label>
    ${textField('reason','Reason for refund','','required maxlength="250"')}
    <div id="lines"></div>${btn('Add item','plus',action('add-line'),'small')}
    <p class="form-help">Returned items stay out of saleable stock until their batch is verified and adjusted in Inventory.</p>
    <div class="order-total">Refund total <strong id="line-total">Rs 0</strong></div>`,form=>{
      const rows=[...form.querySelectorAll('.line-item')].filter(row=>row.querySelector('.product-picker').value.trim());
      const lines=readSaleLines(products);
      if (!lines) return;
      for (const [index,line] of lines.entries()) line.price=rows[index].querySelector('[name="refund_price"]').value;
      submit('open-sale-returns',{...formData(form),lines,request_key},'Open cash return recorded.',openSaleReturns);
    },'Record cash refund',true);
  configureLines(false,products);
}

function invoiceRefundForm(kind,invoiceId,reference,refund,back) {
  const sale=kind==='sale';
  const request_key=crypto.randomUUID();
  modal(sale?'Record customer refund':'Record supplier refund',`Invoice ${esc(reference)} · ${cash(refund)} refundable`,
    `<p class="form-help">${sale?'Record money paid back to the customer.':'Record money received back from the supplier.'}</p>
    ${textField('amount','Refund amount (Rs)',refund/100,`required type="number" min="0.01" max="${refund/100}" step="0.01"`)}
    ${methodField()}`,form=>submit('invoice-refunds',{...formData(form),kind,invoice_id:invoiceId,request_key},
    'Refund recorded.',back),'Confirm refund');
}

function printReturnNote(kind,id,reference,note) {
  const sale=kind==='sale';
  const document=workspaceRecord(sale?'orders':'purchases',id);
  if (!document) return;
  printDocument('invoice',{title:sale?'Sales return note':'Purchase return note',reference:note.reference,
    originalInvoice:reference,date:dateTime(note.created),contactLabel:sale?'Customer':'Supplier',
    contact:sale?document.customer:document.supplier,enteredBy:note.staff_name,reason:note.reason,total:note.total,
    items:note.lines.map(line=>({name:line.name,batch:line.lot,quantity:line.quantity,rate:line.price,amount:line.amount??line.price*line.quantity}))});
}

function inventoryCategories() {
  const counts=new Map();
  for (const item of data.products) counts.set(item.category,(counts.get(item.category)||0)+1);
  modal('Inventory categories','Organize products and use categories to filter inventory.',`
    <div class="inner-table">${table(['Category','Products'],data.inventory_categories.map(category=>
      `<tr><td class="primary-cell">${esc(category.name)}</td><td>${counts.get(category.name)||0}</td></tr>`).join(''),'No product categories yet.')}</div>
    ${btn('Add category','plus',action('new-inventory-category'),'primary')}`,null,'');
}

function addInventoryCategory() {
  modal('Add category','The category will appear in product forms and inventory filters.',
    textField('name','Category name','','required maxlength="250"'),
    form=>submit('inventory-categories',formData(form),'Category added.',inventoryCategories),'Create category');
}

function productForm(id,afterSave,onBack) {
  const item = data.products.find(p=>p.id===id);
  modal(item?'Edit product':'Add product','Set product details, selling price and reorder level.',`
    <div class="form-grid">${textField('name','Product name',item?.name,'required maxlength="250"')}
    <label>SKU or barcode<input name="sku" value="${esc(item?.sku??'')}" maxlength="250" placeholder="Leave blank to generate" autocomplete="off" spellcheck="false"><small>Scan the box barcode, or leave blank and Pharmadesk creates one.</small></label>
    ${textField('category','Category',item?.category,'required maxlength="250" list="inventory-category-options"')}
    <datalist id="inventory-category-options">${data.inventory_categories.map(category=>option(category.name,category.name)).join('')}</datalist>
    ${textField('unit','Selling unit',item?.unit,'required maxlength="250" placeholder="e.g. Strip"')}
    ${textField('pack_size','Selling units per pack',item?.pack_size??1,'required type="number" min="1" max="10000000" step="1"')}
    ${textField('manufacturer','Manufacturer',item?.manufacturer,'maxlength="250"')}
    ${textField('price','Sale price 1 (Rs)',item?item.price/100:'','required type="number" min="0" step="0.01"')}
    ${textField('price_2','Sale price 2 (Rs)',item?.price_2==null?'':item.price_2/100,'type="number" min="0" step="0.01"')}
    ${textField('price_3','Sale price 3 (Rs)',item?.price_3==null?'':item.price_3/100,'type="number" min="0" step="0.01"')}
    ${textField('reorder','Reorder level',item?.reorder??10,'required type="number" min="0"')}</div>
    <label class="return-restock controlled-option"><input type="checkbox" name="controlled" ${item?.controlled?'checked':''}> Controlled medicine · require pharmacist approval</label>
    <details class="form-disclosure" ${item&&(medicineDescription(item)||item.shelf_location)?'open':''}>
      <summary>Medicine details and shelf <small>Optional</small></summary>
      <div class="form-disclosure-body form-grid">
        ${textField('generic_name','Generic name',item?.generic_name,'maxlength="250" placeholder="e.g. Paracetamol"')}
        ${textField('strength','Strength',item?.strength,'maxlength="250" placeholder="e.g. 500 mg"')}
        ${textField('dosage_form','Dosage form',item?.dosage_form,'maxlength="250" placeholder="e.g. Tablet"')}
        ${textField('shelf_location','Shelf location',item?.shelf_location,'maxlength="250" placeholder="e.g. A-03"')}
      </div>
    </details>`,
    form=>submit('products',{...formData(form),id,controlled:form.elements.controlled.checked},item?'Product updated.':'Product added.',result=>{
      if (afterSave) { afterSave(result);return; }
      navigate('inventory');
      if (!item && !form.elements.sku.value.trim()) productDetails(result.id);
    }),afterSave?'Save & return':'Save');
  if (onBack) {
    for (const button of dialog.querySelectorAll('[data-action="close"]')) {
      delete button.dataset.action;
      button.addEventListener('click',onBack);
    }
  }
}

function bulkProducts() {
  const columns='name,sku,category,unit,price,reorder,batch,expiry,quantity,cost,generic_name,strength,dosage_form,shelf_location';
  let validated=false;
  let workbook=null;
  let loadingFile=false;
  modal('Bulk add products','Upload a file, review the rows, then import.',`
    <div class="import-guide">
      <div class="heading-actions">
        <a class="btn small" href="/pharmadesk-product-template.xlsx" download>Download Excel template</a>
        <a class="btn small" href="/pharmadesk-product-template.csv" download>Download CSV template</a>
      </div>
      <p>Enter one product per row. Leave SKU blank to generate a barcode. A blank reorder level defaults to 10.</p>
      <p>For opening stock, fill in batch, expiry (YYYY-MM-DD), quantity and unit cost in PKR. Medicine details and shelf location are optional.</p>
    </div>
    <label>Excel or CSV file<input name="file" type="file" accept=".xlsx,.csv,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"></label>
    <details class="form-disclosure"><summary>Paste CSV text</summary><div class="form-disclosure-body">
      <label>CSV text<textarea name="csv" rows="5" wrap="off" spellcheck="false" placeholder="${columns}"></textarea></label></div></details>
    <div id="import-result" aria-live="polite"></div>`,async form=>{
      if (requestInProgress||loadingFile) return;
      const importing=validated;
      const error=form.querySelector('.form-error');
      const button=form.querySelector('[type="submit"]');
      const file=form.elements.file;
      const source=form.elements.csv;
      error.textContent='';
      if (!workbook&&!source.value.trim()) {
        error.textContent='Choose an Excel or CSV file, or paste CSV text.';
        error.focus();
        return;
      }
      requestInProgress=true;
      button.disabled=true;
      file.disabled=true;
      source.readOnly=true;
      try {
        const payload=workbook?{xlsx:workbook}:{csv:source.value};
        const result=await post('product-import',{mode:importing?'import':'preview',...payload});
        if (importing) {
          dialog.close();
          toast(`${result.count.toLocaleString()} ${result.count===1?'product':'products'} added.`);
          await refresh();
        } else {
          showImportResult(result);
          validated=!result.issue_count;
          button.textContent=validated?`Import ${result.count.toLocaleString()} ${result.count===1?'product':'products'}`:'Review products';
        }
      } catch (problem) {
        if (problem.status===401) await loadSession();
        else {
          if (problem.details?.issues && dialog.open) showImportResult(problem.details);
          validated=false;
          button.textContent='Review products';
          error.textContent=problem.message;
          error.focus();
        }
      } finally {
        requestInProgress=false;
        button.disabled=false;
        file.disabled=false;
        source.readOnly=false;
      }
    },'Review products',true);
  const form=dialog.querySelector('form');
  const source=form.elements.csv;
  const fileInput=form.elements.file;
  const button=form.querySelector('[type="submit"]');
  function resetPreview() {
    validated=false;
    workbook=null;
    form.querySelector('#import-result').replaceChildren();
    form.querySelector('.form-error').textContent='';
    button.textContent='Review products';
  }
  source.addEventListener('input',()=>{
    fileInput.value='';
    loadingFile=false;
    button.disabled=false;
    resetPreview();
  });
  fileInput.addEventListener('change',async ()=>{
    const file=fileInput.files[0];
    resetPreview();
    source.value='';
    loadingFile=button.disabled=!!file;
    if (!file) return;
    try {
      if (file.size>1_500_000) throw new Error('Use an Excel or CSV file of 1.5 MB or less.');
      if (/\.xlsx$/i.test(file.name)) {
        const encoded=await new Promise((resolve,reject)=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(',')[1]);
          reader.onerror=()=>reject(new Error('Could not read the Excel file.'));
          reader.readAsDataURL(file);
        });
        if (fileInput.files[0]===file) workbook=encoded;
      } else if (/\.csv$/i.test(file.name)) {
        const contents=await file.text();
        if (fileInput.files[0]===file) source.value=contents;
      } else throw new Error('Choose an .xlsx or .csv file.');
    } catch(error) {
      if (fileInput.files[0]===file) form.querySelector('.form-error').textContent=error.message;
    } finally {
      if (fileInput.files[0]===file) loadingFile=button.disabled=false;
    }
  });
}

function showImportResult(result) {
  const target=dialog.querySelector('#import-result');
  if (result.issue_count) {
    target.innerHTML=`<div class="import-issues"><strong>${result.issue_count.toLocaleString()} ${result.issue_count===1?'row needs':'rows need'} correction. No products were added.</strong>
      <ul>${result.issues.map(issue=>`<li>Line ${issue.line} · ${esc(issue.message)}</li>`).join('')}</ul>
      ${result.issue_count>result.issues.length?`<p>Showing the first ${result.issues.length} issues.</p>`:''}</div>`;
    return;
  }
  target.innerHTML=`<div class="import-preview"><p><strong>${result.count.toLocaleString()} ${result.count===1?'product':'products'} ready to import</strong>
    ${result.count>result.sample.length?`<small>Showing the first ${result.sample.length} products.</small>`:''}</p>
    <div class="inner-table">${table(['Product','SKU','Sale price','Opening stock'],result.sample.map(product=>`<tr>
    <td class="primary-cell">${esc(product.name)}${medicineDescription(product)?`<small class="cell-sub">${esc(medicineDescription(product))}</small>`:''}
    ${product.shelf_location?`<small class="cell-sub">Shelf ${esc(product.shelf_location)}</small>`:''}</td><td>${product.sku?esc(product.sku):'<small class="cell-sub">Generated on import</small>'}</td><td>${cash(product.price)}</td><td>${product.quantity}</td></tr>`).join(''))}</div></div>`;
}

function productDetails(id) {
  const item = data.products.find(p=>p.id===id);
  if (!item) return;
  const batches = data.batches.filter(b=>b.product_id===id);
  const manage = isAdmin();
  modal(esc(item.name),`${esc(item.sku)} · ${esc(item.category)} · ${esc(item.unit)}`,`
    ${medicineDescription(item)||item.shelf_location?`<div class="detail-status">
      ${medicineDescription(item)?`<span>${esc(medicineDescription(item))}</span>`:''}
      ${item.shelf_location?`<strong>Shelf ${esc(item.shelf_location)}</strong>`:''}</div>`:''}
    <div class="product-barcode">${barcodeSvg(item.sku)}${btn('Print labels','receipt',action('print-labels',id),'small')}</div>
    <div class="detail-status">${badge('ready',item.available+' available')}<span>${item.reserved} reserved · ${item.stock} in stock</span></div>
    <div class="inner-table">${table(manage?['Batch','Expiry','Count','Unit cost','']:['Batch','Expiry','Count'],batches.map(b=>`<tr>
    <td class="primary-cell">${esc(b.lot)}</td><td>${dateLabel(b.expiry)}${b.expiry<data.today?'<small class="cell-sub">Expired</small>':''}</td>
    <td>${b.quantity}</td>${manage?`<td>${cash(b.cost)}</td><td>${btn('Adjust',null,action('adjust',b.id),'small')}</td>`:''}</tr>`).join(''),'No batches received.')}</div>
    ${manage?`<div class="heading-actions">${btn('Edit product','edit',action('edit-product',id))}${btn('Receive stock','plus',action('new-purchase'))}</div>`:''}`,null,'',true);
}

const labelSizes = {
  a4:{name:'A4 sheet · 3 × 8 labels',page:'@page {size: 210mm 297mm; margin: 10mm 6mm;}'},
  roll50:{name:'Label roll · 50 × 25 mm',page:'@page {size: 50mm 25mm; margin: 0;}'},
  roll38:{name:'Label roll · 38 × 25 mm',page:'@page {size: 38mm 25mm; margin: 0;}'},
};

function labelDialog(id) {
  const item = data.products.find(p=>p.id===id);
  if (!item) return;
  const preview = barcodeSvg(item.sku);
  if (!preview) {
    modal('Print labels','This SKU contains characters that cannot be printed as a barcode.','<p>Edit the product and clear the SKU to generate a barcode.</p>',null,'');
    return;
  }
  modal('Print labels',`${esc(item.name)} · ${esc(item.sku)}`,`
    <div class="product-barcode">${preview}</div>
    <div class="form-grid">
      <label>Label paper<select name="size">${Object.entries(labelSizes).map(([key,size])=>option(key,size.name)).join('')}</select></label>
      ${textField('copies','Number of labels',Math.min(Math.max(item.stock||1,1),24),'required type="number" min="1" max="500"')}
      <label class="checkbox"><input type="checkbox" name="show_price" ${item.price===undefined?'disabled':'checked'}> Show sale price</label>
    </div>`,form=>{
      const size = labelSizes[form.elements.size.value] ? form.elements.size.value : 'a4';
      const copies = Math.min(Math.max(Number(form.elements.copies.value)||1,1),500);
      const price = form.elements.show_price.checked && item.price!==undefined ? `<span class="label-price">${cash(item.price)}</span>` : '';
      const label = `<div class="product-label"><strong>${esc(item.name)}</strong>${barcodeSvg(item.sku,{height:40})}${price}</div>`;
      const sheet = document.createElement('article');
      sheet.className = `label-sheet label-${size}`;
      sheet.innerHTML = label.repeat(copies);
      document.querySelector('#print-receipt').replaceChildren(sheet);
      document.querySelector('#live-paper-rule').textContent = labelSizes[size].page;
      window.print();
    },'Print labels');
}

function adjustmentForm(id) {
  const batch = data.batches.find(b=>b.id===id);
  if (!batch) return;
  modal('Adjust stock count',`Batch ${esc(batch.lot)} · Current count ${batch.quantity}`,
    textField('quantity','New physical count',batch.quantity,'required type="number" min="0"')+
    textField('reason','Reason','','required maxlength="250" placeholder="e.g. Physical count correction"'),
    form=>submit('adjustments',{...formData(form),batch_id:id},'Stock count adjusted.',()=>productDetails(batch.product_id)),'Save adjustment');
}

function purchaseDetails(id) {
  const purchase = workspaceRecord('purchases',id);
  if (!purchase) return fetchWorkspaceRecord('purchases',id,purchaseDetails);
  const payments = purchase.payments.length?`<div class="inner-table">${table(['Payment date','Method','Amount'],
    purchase.payments.map(payment=>`<tr><td>${dateLabel(payment.created)}</td>
    <td>${esc(paymentLabel(payment.method,payment.bank)||'Recorded payment')}</td><td>${cash(payment.amount)}</td></tr>`).join(''))}</div>`:'';
  const activity = purchase.activity.length?`<div class="order-activity"><strong>Invoice activity</strong><ul>
    ${purchase.activity.map(entry=>`<li>${esc(entry.action)} by ${esc(entry.staff_name)} · ${dateLabel(entry.created)} at ${timeLabel(entry.created)}${entry.details?` · ${esc(entry.details)}`:''}</li>`).join('')}</ul></div>`:'';
  modal(esc(purchase.invoice),`${esc(purchase.supplier)} · ${dateLabel(purchase.created)}`,`${invoiceOrigin(purchase.entered_by)}
    <div class="inner-table">${table(['Product','Batch','Expiry','Quantity','Cost'],
    purchase.lines.map(l=>{
      const terms=l.purchase_terms;
      return `<tr><td class="primary-cell">${esc(l.name)}${terms?`<small class="cell-sub">${terms.quantity} purchased · ${terms.bonus} bonus · ${terms.pack_size} per ${esc(terms.purchase_unit)}</small>`:''}</td>
      <td>${esc(l.lot)}</td><td>${dateLabel(l.expiry)}</td><td>${l.quantity}</td><td>${cash(l.line_total??l.cost*l.quantity)}
      ${terms&&(terms.gst_amount||terms.advance_amount||terms.discount_amount)?`<small class="cell-sub">Discount ${cash(terms.discount_amount)} · GST ${cash(terms.gst_amount)} · Advance tax ${cash(terms.advance_amount)}</small>`:''}</td></tr>`;
    }).join(''))}</div>
    <div class="order-total">Total <strong>${cash(purchase.total)}</strong></div>
    <div class="detail-status">${purchaseStatus(purchase)}<span>${cash(purchase.amount_paid)} paid · ${cash(purchase.due)} due</span></div>
    ${purchase.returned?`<p class="detail-note">Returned ${cash(purchase.returned)} · Net invoice ${cash(purchase.net_total)}</p>`:''}
    ${purchase.refund_due?`<p class="detail-note">Supplier refund due ${cash(purchase.refund_due)}</p>`:''}
    ${btn('Purchase returns','receipt',action('purchase-returns',id))}
    ${payments}${activity}${printControls('invoice','Print invoice',action('print-purchase',id))}
    ${btn('Supplier ledger','receipt',action('contact-ledger',purchase.supplier_id))}`,
    purchase.due>0?()=>paymentForm('supplier',[{id,reference:purchase.invoice,entered_by:purchase.entered_by,due:purchase.due}],()=>purchaseDetails(id)):null,
    'Record payment',true);
  bindPrintOptions(preview=>printPurchase(id,preview));
}

function contactForm(kind,id) {
  const contact = data.contacts.find(c=>c.id===id);
  modal((contact?'Edit ':'Add ')+kind,`Save the contact details for this ${kind}.`,
    textField('name','Name',contact?.name,'required maxlength="250"')+
    textField('phone','Phone (optional)',contact?.phone,'type="tel" maxlength="250"')+
    textField('address','Address (optional)',contact?.address,'maxlength="250"')+
    (kind==='supplier'?textField('contact_person','Contact person',contact?.contact_person,'maxlength="250"')+
      textField('alias','Short name',contact?.alias,'maxlength="250"'):''),
    form=>submit('contacts',{...formData(form),kind,id},`${kind==='customer'?'Customer':'Supplier'} saved.`,()=>navigate(kind+'s')));
}

function ledgerForm(kind) {
  const capital = kind==='equity';
  modal('Add '+(capital?'capital':kind),capital?'Record an owner contribution or withdrawal.':
    `Record ${kind==='income'?'money received':'money paid out'}.`,
    textField('description','Description','','required maxlength="250"')+
    `<div class="form-grid"><label>Account<select name="account_id" aria-label="Account" required>
      ${option('','Choose an account')}${data.finance_accounts.filter(a=>a.kind===kind).map(a=>option(a.id,a.name)).join('')}</select></label>
      ${textField('amount','Amount (Rs)','','type="number" min="0.01" step="0.01" required')}</div>
      ${capital?'<label>Capital movement<select name="direction" aria-label="Capital movement"><option value="contribution">Contribution</option><option value="withdrawal">Withdrawal</option></select></label>':''}${methodField()}`,
    form=>submit('ledger',{...formData(form),kind},`${capital?'Capital entry':financeHeads[kind]} recorded.`,()=>{
      financeTab=kind;
      navigate('finance');
    }),capital?'Record capital':'Record '+kind);
}

function financeAccounts() {
  const sections = Object.entries(financeHeads).map(([kind,label])=>`<section class="finance-account-head">
    <h3>${label}</h3><ul>${data.finance_accounts.filter(account=>account.kind===kind).map(account=>`<li>${esc(account.name)}</li>`).join('')}</ul></section>`).join('');
  modal('Accounts','Choose one of these accounts when recording a transaction.',`
    <div class="finance-account-list">${sections}</div>${btn('Add account','plus',action('new-finance-account'))}`,null,'',true);
}

function addFinanceAccount() {
  modal('Add account','Create an account under the appropriate head.',`
    ${textField('name','Account name','','required maxlength="250"')}
    <label>Account head<select name="kind" aria-label="Account head">${Object.entries(financeHeads).map(([key,label])=>option(key,label)).join('')}</select></label>`,
    form=>submit('finance-accounts',formData(form),'Account added.',financeAccounts),'Create account');
}

function bankForm() {
  modal('Add bank','Enter a bank name and its balance at the start of tracking.',
    textField('name','Bank name','','required maxlength="250" placeholder="e.g. Meezan Bank"')+
    textField('opening_balance','Opening balance (Rs)','','required type="number" step="0.01"'),
    form=>submit('banks',formData(form),'Bank added.'),'Add bank');
}

function openingBalanceForm(id) {
  const account=data.cash_accounts.find(item=>item.id===id);
  if (!account) return;
  modal('Opening balance',esc(account.name),
    '<p class="form-help">Enter the balance from before the first transaction tracked by this software.</p>'+
    textField('opening_balance','Opening balance (Rs)',account.opening_balance===null?'':account.opening_balance/100,
      'required type="number" step="0.01" '+(account.kind==='cash'?'min="0"':'')),
    form=>submit('cash-opening',{...formData(form),id},'Opening balance saved.'));
}

function addCashDrawer() {
  modal('Add cash drawer','Assign this drawer to a staff group from Users & roles.',
    textField('name','Drawer name','','required maxlength="250"')+
    textField('opening_balance','Opening cash (Rs)',0,'required type="number" min="0" step="0.01"'),
    form=>submit('cash-drawers',formData(form),'Cash drawer added.'));
}

function fundTransferForm() {
  const accounts=data.cash_accounts.filter(account=>account.opening_balance!==null);
  if (accounts.length<2) {
    modal('Transfer funds','Set opening balances for at least two accounts before transferring funds.','');
    return;
  }
  const choices=accounts.map(account=>option(account.id,account.name)).join('');
  modal('Transfer funds','Record a transfer between the cash drawer and a bank or between two banks.',`
    <div class="form-grid"><label>From<select name="from_id" aria-label="From account" required>${option('','Choose source')}${choices}</select></label>
    <label>To<select name="to_id" aria-label="To account" required>${option('','Choose destination')}${choices}</select></label></div>
    ${textField('amount','Amount (Rs)','','required type="number" min="0.01" step="0.01"')}
    ${textField('description','Description','','required maxlength="250"')}`,
    form=>submit('cash-transfer',formData(form),'Transfer recorded.'),'Record transfer');
}

async function showContactLedger(id) {
  const contact = data.contacts.find(item=>item.id===id);
  if (!contact) return;
  const customer = contact.kind==='customer';
  const title = customer?'Customer ledger':'Supplier ledger';
  modal(title,esc(contact.name),'<p>Loading account activity…</p>',null,'',true);
  const loading = dialog.querySelector('.modal-body');
  try {
    const response = await fetch(branchApi('/api/contact-ledger?id='+id));
    const result = await response.json();
    if (!loading.isConnected || !dialog.open) return;
    if (response.status===401) {await loadSession();return;}
    if (!response.ok) throw new Error(result.error);
    const rows = result.rows.map(entry=>`<tr><td class="nowrap">${dateLabel(entry.created)}</td>
      <td class="primary-cell">${esc(entry.reference)}${entry.invoice_reference?`<small class="cell-sub">Invoice ${esc(entry.invoice_reference)}</small>`:''}${invoiceOrigin(entry.entered_by)}</td>
      <td>${ledgerActivity(entry,customer)}
      ${entry.method?`<small class="cell-sub">${esc(paymentLabel(entry.method,entry.bank||entry.cash_drawer))}</small>`:''}</td>
      <td class="nowrap">${ledgerIncreasesBalance(entry)?cash(entry.amount):'—'}</td>
      <td class="nowrap">${ledgerIncreasesBalance(entry)?'—':cash(entry.amount)}</td>
      <td class="primary-cell nowrap">${cash(entry.balance)}</td></tr>`).join('');
    modal(title,esc(contact.name),`<div class="detail-status">${badge('ready',customer?'Accounts receivable':'Accounts payable')}</div>
      <div class="inner-table">${table(['Date','Reference','Activity','Debit to balance','Payments / credits','Balance'],rows,'No transactions for this contact.')}</div>
      <div class="order-total">${result.balance<0?'Credit balance':'Balance due'} <strong>${cash(Math.abs(result.balance))}</strong></div>
      ${printControls('ledger','Print ledger','id="print-contact-ledger"')}`,
      result.outstanding.length?()=>paymentForm(contact.kind,result.outstanding,()=>showContactLedger(id)):null,
      customer?'Record receipt':'Record payment',true);
    bindPrintOptions(preview=>printContactLedger(contact,result,preview));
    dialog.querySelector('#print-contact-ledger').addEventListener('click',()=>printContactLedger(contact,result));
  } catch(error) {
    if (loading.isConnected) loading.textContent=error.message;
  }
}

function ledgerActivity(entry,customer) {
  const labels = customer?{invoice:'Sale',payment:'Payment received',return:'Sales return',refund:'Customer refund',credit_applied:'Credit applied to replacement'}:
    {invoice:'Purchase invoice',payment:'Payment made',return:'Purchase return',refund:'Supplier refund'};
  return labels[entry.type];
}

const ledgerIncreasesBalance = entry => ['invoice','refund','credit_applied'].includes(entry.type);

function printContactLedger(contact,result,preview=false) {
  if (!isAdmin()) return;
  const customer=contact.kind==='customer';
  const title=customer?'Customer ledger':'Supplier ledger';
  const first=result.rows[0]?.created;
  const last=result.rows.at(-1)?.created;
  const period=first?dateLabel(first)+(first.slice(0,10)===last.slice(0,10)?'':` to ${dateLabel(last)}`):'No recorded transactions';
  const rows=result.rows.map(entry=>{
    const charge=ledgerIncreasesBalance(entry);
    const payment=paymentLabel(entry.method,entry.bank||entry.cash_drawer);
    const activity=[ledgerActivity(entry,customer),payment,entry.invoice_reference?`Invoice ${entry.invoice_reference}`:''].filter(Boolean).join(' · ');
    return {date:dateLabel(entry.created,{day:'numeric',month:'short'}),reference:entry.reference,
      enteredBy:entry.entered_by,activity,charge:charge?entry.amount:0,payment:charge?0:entry.amount,balance:entry.balance};
  });
  if (first) rows.unshift({date:dateLabel(first,{day:'numeric',month:'short'}),reference:'—',activity:'Opening balance',charge:0,payment:0,balance:0});
  printDocument('ledger',{title,period,contact:contact.name,
    contactLines:[`${customer?'Customer':'Supplier'} ID ${contact.id}`,contact.phone,contact.address].filter(Boolean),
    balanceLabel:result.balance<0?'Credit balance':customer?'Receivable balance':'Payable balance',
    chargeLabel:'Debits',creditLabel:'Credits',balance:result.balance,rows,printDate:dateLabel(data.today),preparedBy:data.user.name},preview);
}

function paymentForm(kind, documents, after) {
  const customer = kind==='customer';
  const first = documents[0];
  modal(customer?'Receive customer payment':'Pay supplier invoice',
    'Record a full or partial payment against the selected invoice.',`
    <label>${customer?'Sale':'Invoice'}<select name="document" aria-label="${customer?'Sale':'Invoice'}">
    ${documents.map(doc=>option(doc.id,`${doc.reference} · ${cash(doc.due)} due`)).join('')}</select></label>
    <div id="payment-invoice-origin">${invoiceOrigin(first.entered_by)}</div>
    <div class="form-grid">${textField('amount','Payment amount (Rs)',first.due/100,`required type="number" min="0.01" max="${first.due/100}" step="0.01"`)}
    ${methodField()}</div>`,form=>{
      const fields=formData(form);
      submit(customer?'customer-payment':'purchase-payment',{...fields,id:fields.document},
        customer?'Customer payment recorded.':'Supplier payment recorded.',after);
    },'Confirm payment');
  const form=dialog.querySelector('form');
  form.elements.document.addEventListener('change',()=>{
    const selected=documents.find(doc=>String(doc.id)===form.elements.document.value);
    form.elements.amount.max=selected.due/100;
    form.elements.amount.value=selected.due/100;
    form.querySelector('#payment-invoice-origin').innerHTML=invoiceOrigin(selected.entered_by);
  });
}

function navigate(route) {
  if (!data.pages.includes(route)) return;
  document.body.classList.remove('nav-open');
  const changed=page!==route;
  if (location.hash!=='#'+route) history.pushState(null,'','#'+route);
  if (changed) { page=route; filter=''; }
  render();
  if (changed&&!dialog.open) main.focus();
}

function openSalesList(tab) {
  if (salesTabs[data.user.role].includes(tab)) salesTab=tab;
  filter='';
  navigate('sales');
}

function openStockList(tab='all', category='') {
  inventoryTab=tab;
  inventoryCategory=category;
  filter='';
  navigate('inventory');
}

function openReport(kind) {
  if (!data.pages.includes('reports')) return;
  reportType=kind;
  if (page==='reports') main.replaceChildren();
  navigate('reports');
}

function localSearch() {
  return main.querySelector('#queue-search,#filter,#activity-search,#report-form [name="preset"]');
}

function focusLocalSearch() {
  const field=localSearch();
  if (!field) { quickFind(); return; }
  field.focus();
  field.select?.();
}

function workspaceShortcuts() {
  if (!data) return [];
  const orders=tab=>{ openSalesList(tab); focusLocalSearch(); };
  return [
    ...(canCreateSale()?[{key:'N',label:'New sale',hint:'Enter a customer order',icon:'cart',run:()=>orderForm()}]:[]),
    ...(canPick()?[{key:'P',label:'Picking queue',hint:'Orders waiting for preparation',icon:'box',run:()=>orders('picking')}]:[]),
    ...(canPay()?[{key:'C',label:'Cash counter',hint:'Orders ready for payment',icon:'wallet',run:()=>orders('ready')}]:[]),
    ...(isAdmin()&&data.pages.includes('purchases')?[{key:'R',label:'Receive stock',hint:'Enter a supplier invoice',icon:'truck',run:()=>purchaseForm()},
      {key:'O',label:'Purchases',icon:'receipt',run:()=>{navigate('purchases');focusLocalSearch();}}]:[]),
    ...(data.pages.includes('inventory')?[{key:'I',label:'Inventory',icon:'stack',run:()=>{openStockList();focusLocalSearch();}}]:[]),
    {key:'H',label:'Home dashboard',icon:'dashboard',run:()=>navigate(data.pages[0])},
  ];
}

function keyboardHelp() {
  if (dialog.open) return;
  const shortcuts=[['Ctrl / ⌘ + K','Find an action, invoice, product, or contact'],['/','Search the current screen'],
    ...workspaceShortcuts().map(task=>[`Alt + Shift + ${task.key}`,task.label]),
    ['↑ / ↓','Move through results, table actions, or filter tabs'],['Enter','Open a result or advance through a line item'],
    ['F4','Open product choices in a product field'],['Ctrl / ⌘ + I','Add an item'],
    ['Alt + Shift + D','Remove the current item'],['Ctrl / ⌘ + Enter','Run the form’s main action'],
    ...(data.pages.includes('purchases')?[['Ctrl / ⌘ + S','Save a purchase draft']]:[]),
    ['Alt + Shift + T','Print the current document'],['Esc','Close product choices or the active dialog']];
  modal('Keyboard shortcuts','Use Tab and Shift + Tab to move between fields and actions.',
    `<dl class="keyboard-shortcuts">${shortcuts.map(([keys,label])=>`<dt><kbd>${esc(keys)}</kbd></dt><dd>${esc(label)}</dd>`).join('')}</dl>`);
}

async function quickFind() {
  if (!data || dialog.open) return;
  if (!await requireCatalogue()) return;
  const access=route=>data.pages.includes(route);
  const shortcuts=[
    ...workspaceShortcuts().map(task=>[task.label,`${task.hint?task.hint+' · ':''}Alt Shift ${task.key}`,task.icon,task.run]),
    ...(access('customers')&&staffRight('customers')?[['Add customer','Create a contact','users',()=>contactForm('customer')]]:[]),
    ...(isAdmin()?[['Add product','Create an inventory item','plus',()=>productForm()]]:[]),
    ...(access('reports')&&has('reports')?[['Sales report','View sales totals','trend',()=>openReport('sales')]]:[]),
    ...nav.filter(([route])=>access(route)).map(([route,label,image])=>[label,'Open page',image,()=>navigate(route)])
  ];
  modal('Quick find','Search by action, order number, product, or contact.',`
    <label class="searchbox command-search">${icon('search',18)}<input id="command-search" aria-label="Quick find search" placeholder="Search the pharmacy" autocomplete="off"></label>
    <div id="command-results" class="command-results"></div>`);
  const input=dialog.querySelector('#command-search');
  const results=dialog.querySelector('#command-results');
  input.setAttribute('role','combobox');
  input.setAttribute('aria-autocomplete','list');
  input.setAttribute('aria-controls',results.id);
  results.setAttribute('role','listbox');
  results.setAttribute('aria-label','Quick find results');
  let displayed=[];
  let selected=0;
  function highlight(index) {
    selected=index;
    for (const [position,option] of [...results.querySelectorAll('[role="option"]')].entries()) {
      option.setAttribute('aria-selected',String(position===index));
    }
    const current=results.querySelector(`[data-command-index="${index}"]`);
    input.setAttribute('aria-expanded',String(!!current));
    if (current) {
      input.setAttribute('aria-activedescendant',current.id);
      current.scrollIntoView({block:'nearest'});
    } else input.removeAttribute('aria-activedescendant');
  }
  function update() {
    const query=input.value.trim().toLowerCase();
    const words=query.split(/\s+/).filter(Boolean);
    const medicineTerms=medicineWords(query);
    const match=(...fields)=>words.every(word=>fields.join(' ').toLowerCase().includes(word));
    const records=[];
    if (query) {
      for (const order of data.orders) {
        const number=orderNo(order.id);
        if (match(number,order.customer)) records.push([number,`${order.customer} · ${statusLabels[order.status]}`,'receipt',()=>orderDetails(order.id)]);
        if (records.length>=5) break;
      }
      for (const product of data.products) {
        if ((match(product.name,product.sku)||matchesMedicine(medicineIndex(product),medicineTerms)) &&
            (access('inventory') || (canCreateSale()&&product.available>0))) {
          records.push([product.name,[medicineDescription(product),product.sku,`${product.available} available`].filter(Boolean).join(' · '),'pill',
            ()=>access('inventory')?productDetails(product.id):orderForm(product.id)]);
        }
        if (records.length>=8) break;
      }
      for (const contact of data.contacts) {
        if (match(contact.name,contact.phone)) records.push([contact.name,contact.kind==='customer'?'Customer':'Supplier','users',
          ()=>isAdmin()?showContactLedger(contact.id):staffRight('customers')?contactForm('customer',contact.id):navigate('customers')]);
        if (records.length>=10) break;
      }
      if (isAdmin()) for (const receipt of data.purchases) {
        if (match(receipt.invoice,receipt.supplier)) records.push([receipt.invoice,receipt.supplier,'truck',()=>purchaseDetails(receipt.id)]);
        if (records.length>=10) break;
      }
      if (isAdmin()&&access('purchases')) for (const draft of data.purchase_drafts||[]) {
        if (match(draft.invoice,draft.supplier)) records.push([draft.invoice,'Purchase draft · '+draft.supplier,'truck',()=>purchaseForm(undefined,draft)]);
        if (records.length>=10) break;
      }
    }
    displayed=[...records,...shortcuts.filter(([name,description])=>match(name,description))].slice(0,10);
    results.innerHTML=displayed.map(([label,description,image],index)=>`<button type="button" tabindex="-1" id="command-option-${index}" role="option" data-command-index="${index}">
      ${icon(image,17)}<span><strong>${esc(label)}</strong><small>${esc(description)}</small></span>${icon('chevron',14)}</button>`).join('')||
      '<p class="empty">No results found.</p>';
    highlight(0);
  }
  function choose(index) {
    const entry=displayed[index];
    if (!entry) return;
    dialog.close();
    entry[3]();
  }
  results.addEventListener('click',event=>{
    const result=event.target.closest('[data-command-index]');
    if (result) choose(Number(result.dataset.commandIndex));
  });
  input.addEventListener('input',update);
  input.addEventListener('keydown',event=>{
    if (event.isComposing||event.ctrlKey||event.metaKey||event.altKey) return;
    if (event.key==='Enter') {event.preventDefault();choose(selected);}
    if (['ArrowDown','ArrowUp'].includes(event.key)&&displayed.length) {
      event.preventDefault();
      highlight(Math.min(displayed.length-1,Math.max(0,selected+(event.key==='ArrowDown'?1:-1))));
    }
  });
  update();
  input.focus();
}

function userForm(id) {
  const user = data.users.find(item=>item.id===id);
  const own = !!user && user.id===data.user.id;
  modal(user?'Edit user':'Add user','Assign the permissions this staff member needs.',`
    <div class="form-grid">${textField('name','Full name',user?.name,'required maxlength="80"')}
    ${textField('username','Username',user?.username,'required minlength="3" maxlength="32" autocomplete="off" autocapitalize="none" '+(own?'readonly':''))}
    <label>Role<select name="role" ${own?'disabled':''}>${Object.entries(data.roles).map(([key,label])=>option(key,label,key===(user?.role||'sales'))).join('')}</select></label>
    <label>Staff group<select name="group_id"></select></label>
    ${user?`<label>Account status<select name="active" ${own?'disabled':''}>${option('yes','Active',user.active)}${option('no','Inactive',!user.active)}</select></label>`:''}</div>
    <fieldset id="staff-branch-access"><legend>Branch access</legend>
      ${(data.branches||[]).map(branch=>`<label class="return-restock"><input type="checkbox" name="branch_ids" value="${branch.id}"
        ${(user?.branch_ids||[0]).includes(branch.id)?'checked':''}> ${esc(branch.name)}</label>`).join('')}</fieldset>
    <label class="return-restock controlled-option" id="pharmacist-permission"><input type="checkbox" name="can_approve_controlled" ${user?.can_approve_controlled?'checked':''}> Authorize this pharmacist to approve controlled-medicine orders</label>
    ${own?'':textField('password',user?'New password (optional)':'Password','','type="password" minlength="10" maxlength="128" autocomplete="new-password" '+(user?'':'required'))}
    <small class="form-help">${own?'Use My account to change your password.':user?'Leave the password blank to keep the current one.':'Use at least 10 characters. Share the password privately with the staff member.'}</small>`,form=>{
      const fields = formData(form);
      const branch_ids=new FormData(form).getAll('branch_ids').map(Number);
      submit('users',{...fields,id,role:own?user.role:fields.role,branch_ids,active:own || fields.active!=='no',can_approve_controlled:!form.elements.can_approve_controlled.disabled&&form.elements.can_approve_controlled.checked},
        user?'Staff account updated.':'Staff account added.');
    });
  const form=dialog.querySelector('form');
  const groups=form.elements.group_id;
  function updateGroupOptions(selected) {
    groups.innerHTML=option('','Default role permissions')+(data.staff_groups||[])
      .filter(group=>group.role===form.elements.role.value)
      .map(group=>option(group.id,group.name,group.id===selected)).join('');
  }
  function updateApprovalOption() {
    const role=own?user.role:form.elements.role.value;
    const disabled=!['admin','sales'].includes(role);
    form.elements.can_approve_controlled.disabled=disabled;
    form.querySelector('#pharmacist-permission').hidden=disabled;
    const branch=form.querySelector('#staff-branch-access');
    branch.hidden=branch.disabled=role==='admin';
  }
  updateGroupOptions(user?.group_id);
  updateApprovalOption();
  form.elements.role.addEventListener('change',()=>{updateGroupOptions(null);updateApprovalOption();});
}

function staffGroupForm(id) {
  const group=data.staff_groups.find(item=>item.id===id);
  const initialPrices=group?.sale_price_bases||['sale_1'];
  const drawers=data.cash_accounts.filter(account=>account.kind==='cash');
  modal(group?'Edit staff group':'Add staff group','Choose which actions this group can use within its base role.',`
    ${textField('name','Group name',group?.name,'required maxlength="250"')}
    <label>Base role<select name="role" ${group?'disabled':''}>${Object.keys(data.group_rights)
      .map(role=>option(role,data.roles[role],role===(group?.role||'sales'))).join('')}</select></label>
    <div id="group-actions"></div>${textField('discount_limit','Maximum sale discount (%)',(group?.discount_limit??0)/100,
      'type="number" min="0" max="100" step="0.01"')}
    <fieldset id="group-pricing"><legend>Sale pricing permissions</legend>
      ${Object.entries(data.price_rule_options).map(([key,label])=>`<label class="return-restock"><input type="checkbox" name="sale_price_bases" value="${key}" ${initialPrices.includes(key)?'checked':''}> ${esc(label)}</label>`).join('')}
      <label>Default pricing method<select name="default_price_basis"></select></label></fieldset>
    <fieldset id="group-cash-routes"><legend>Cash accounts by module</legend>
      ${textField('cash_route_remarks','Remarks',group?.cash_route_remarks,'maxlength="250"')}
      <div class="form-grid">
      ${Object.entries(data.cash_route_options).map(([key,label])=>`<label>${esc(label)}<select name="cash_${key}">${option('','Default cash drawer')}
        ${drawers.map(drawer=>option(drawer.id,drawer.name,drawer.id===group?.cash_routes?.[key])).join('')}</select></label>`).join('')}
    </div><small class="form-help">Routes apply when a group member posts a cash transaction. A credit sale sets the default drawer for later collection.</small></fieldset>`,form=>{
      const fields=formData(form);
      const choices=new FormData(form);
      const rights=choices.getAll('rights');
      const selected=choices.getAll('sale_price_bases');
      const defaultPrice=fields.default_price_basis;
      const sale_price_bases=selected.includes(defaultPrice)?[defaultPrice,...selected.filter(basis=>basis!==defaultPrice)]:selected;
      const cash_routes=Object.fromEntries(Object.keys(data.cash_route_options).map(key=>[key,fields[`cash_${key}`]||'']));
      submit('staff-groups',{...fields,id,role:group?.role||fields.role,rights,sale_price_bases,cash_routes},'Staff group saved.');
    },'Save group',true);
  const form=dialog.querySelector('form');
  const priceFields=form.querySelector('#group-pricing');
  const defaultPrice=form.elements.default_price_basis;
  function updateDefaultPrice(preferred) {
    const prices=[...priceFields.querySelectorAll('input:checked')].map(input=>input.value);
    defaultPrice.innerHTML=prices.map(key=>option(key,data.price_rule_options[key],key===preferred)).join('');
  }
  priceFields.addEventListener('change',event=>{
    if (event.target!==defaultPrice) updateDefaultPrice(defaultPrice.value);
  });
  updateDefaultPrice(initialPrices[0]);
  function updatePermissions() {
    const role=form.elements.role.value;
    const choices=data.group_rights[role];
    form.querySelector('#group-actions').innerHTML=Object.entries(choices).map(([key,label])=>
      `<label class="return-restock"><input type="checkbox" name="rights" value="${esc(key)}" ${(!group||group.rights.includes(key))?'checked':''}> ${esc(label)}</label>`).join('');
    function updateDiscountField() {
      const enabled=!!form.querySelector('[value="orders"]:checked');
      form.elements.discount_limit.disabled=!enabled;
      form.elements.discount_limit.closest('label').hidden=!enabled;
      priceFields.hidden=!enabled&&role!=='admin';
      priceFields.disabled=priceFields.hidden;
    }
    form.querySelector('#group-actions').onchange=updateDiscountField;
    updateDiscountField();
  }
  form.elements.role.addEventListener('change',updatePermissions);
  updatePermissions();
}

function accountDialog() {
  const user = data.user;
  modal('My account',`${esc(user.name)} · ${esc(data.roles[user.role])}`,`
    <p class="detail-note">Username · ${esc(user.username)}</p>
    <div class="heading-actions">${btn('Change password','edit',action('password'))}${btn('Sign out',null,action('sign-out'),'danger')}</div>`);
}

function passwordDialog() {
  modal('Change password','Use at least 10 characters for your new password.',
    textField('current_password','Current password','','required type="password" maxlength="128" autocomplete="current-password"')+
    textField('password','New password','','required type="password" minlength="10" maxlength="128" autocomplete="new-password"'),
    form=>submit('password',formData(form),'Password updated.'),'Update password');
}

async function fetchPharmacyProfile() {
  const response=await fetch(branchApi('/api/pharmacy-profile'));
  if (response.status===401) {
    await loadSession();
    return null;
  }
  if (!response.ok) throw new Error('Could not load pharmacy details.');
  return response.json();
}

function pharmacySettings() {
  return heading('Pharmacy settings','Manage branches, printing, inventory alerts, and backups.',
    btn('Branches','store',action('branch-overview')))+
    `<section class="panel" id="pharmacy-profile" aria-live="polite"><p class="empty">Loading pharmacy details…</p></section>
    <section class="panel"><div class="list-toolbar"><div><h2>Expiry alerts</h2><p class="form-help">Warn ${data.expiry_alert_days??60} days before expiry.</p></div>
    ${btn('Edit alerts','edit',action('expiry-alert-settings'))}</div></section>
    <section class="panel"><div class="list-toolbar"><div><h2>Pharmacy data backup</h2><p class="form-help">${data.last_backup?
      `Last exported ${dateTime(data.last_backup)}.`:'Export a copy of your pharmacy records as part of closing.'}</p></div>
    <div class="heading-actions"><a class="btn secondary" href="${esc(branchApi('/api/pharmacy-backup'))}" download>Download backup</a>
    ${btn('Restore process',null,action('backup-restore-help'))}</div></div></section>`;
}

function expiryAlertSettings() {
  modal('Expiry alerts','Set when stocked batches appear under Expiring soon.',
    textField('expiry_alert_days','Days before expiry',data.expiry_alert_days??60,'type="number" min="1" max="730" required'),
    form=>submit('inventory-preferences',formData(form),'Expiry alerts updated.'));
}

function voucherTemplateList() {
  modal('Voucher templates','Choose accounts and staff groups for recurring cash payments or receipts.',`
    <div class="inner-table">${table(['Template','Account','Staff group',''],(data.voucher_templates||[]).map(v=>`<tr>
      <td>${esc(v.name)}</td><td>${esc(v.account_name)}</td><td>${esc(data.staff_groups.find(group=>group.id===v.group_id)?.name||'Administrators')}</td>
      <td>${btn('Edit','edit',action('edit-voucher-template',v.id),'small')}</td></tr>`).join(''),'No voucher templates yet.')}</div>
    ${btn('Add voucher template','plus',action('new-voucher-template'),'primary')}`);
}

function voucherTemplateForm(id) {
  const item=(data.voucher_templates||[]).find(v=>v.id===id);
  modal(item?'Edit voucher template':'Add voucher template','Posting uses the selected finance account and the cash drawer.',`
    ${textField('name','Template name',item?.name,'required maxlength="250"')}
    <label>Account<select name="account_id" required>${option('','Choose an account')}
      ${data.finance_accounts.map(account=>option(account.id,account.name+' · '+financeHeads[account.kind],account.id===item?.account_id)).join('')}</select></label>
    <label id="voucher-direction">Equity movement<select name="direction">${option('contribution','Contribution',item?.direction==='contribution')}
      ${option('withdrawal','Withdrawal',item?.direction==='withdrawal')}</select></label>
    <label>Staff group<select name="group_id">${option('','Administrators only')}
      ${data.staff_groups.map(group=>option(group.id,group.name,group.id===item?.group_id)).join('')}</select></label>`,
    form=>submit('voucher-templates',{...formData(form),id},'Voucher template saved.',voucherTemplateList));
  const form=dialog.querySelector('form');
  function updateDirections() {
    const equity=data.finance_accounts.some(a=>a.id===Number(form.elements.account_id.value)&&a.kind==='equity');
    form.querySelector('#voucher-direction').hidden=!equity;
    form.elements.direction.disabled=!equity;
  }
  form.elements.account_id.addEventListener('change',updateDirections);
  updateDirections();
}

function voucherForm() {
  const templates=data.voucher_templates||[];
  if (!templates.length) return;
  const request_key=crypto.randomUUID();
  modal('Post cash voucher','Record a payment or receipt using an approved template.',`
    <label>Voucher<select name="voucher_id" required>${templates.map(v=>option(v.id,v.name)).join('')}</select></label>
    ${textField('description','Description','','required maxlength="250"')}
    ${textField('amount','Amount (Rs)','','required type="number" min="0.01" step="0.01"')}`,
    form=>submit('vouchers',{...formData(form),request_key},'Cash voucher posted.'),'Post voucher');
}

function printBranding(profile) {
  const shopLines=[...profile.address.split(/\r?\n/),profile.phone].map(line=>line.trim()).filter(Boolean);
  return {shop:profile.name,shopLines,shopAddress:profile.address.split(/\r?\n/).map(line=>line.trim()),shopPhone:profile.phone,
    logo:profile.logo,theme:profile.print_settings};
}

async function loadPharmacySettings() {
  const panel=main.querySelector('#pharmacy-profile');
  if (!panel) return;
  try {
    const profile=await fetchPharmacyProfile();
    if (!profile || !panel.isConnected) return;
    pharmacyProfile=profile;
    panel.innerHTML=`<div class="panel-head compact"><h2>Printed pharmacy details</h2>
      <div class="heading-actions">${btn('Edit print templates','print',action('edit-print-settings'))}
      ${btn('Edit pharmacy details','edit',action('edit-pharmacy-profile'))}</div></div>
      <div class="profile-preview"><div class="profile-logo">${profile.logo?
        `<img src="${esc(profile.logo)}" alt="Pharmacy logo">`:'<span>No logo added</span>'}</div>
        <dl><dt>Pharmacy name</dt><dd>${esc(profile.name)}</dd><dt>Address</dt>
        <dd class="profile-address">${esc(profile.address||'—')}</dd><dt>Phone number</dt><dd>${esc(profile.phone||'—')}</dd></dl></div>`;
  } catch(error) {
    if (panel.isConnected) panel.textContent=error.message;
  }
}

function editPrintSettings() {
  if (!isAdmin() || !pharmacyProfile) return;
  const profile=pharmacyProfile;
  const settings=profile.print_settings;
  const fonts={system:'System default',sans:'Arial / Sans serif',serif:'Georgia / Serif',mono:'Courier / Monospace'};
  const layoutSizes=['50','80','a4','a5'];
  const visibility={logo:'Logo',address:'Address',phone:'Phone',barcode:'Invoice barcode',signatures:'Signature lines'};
  const layouts=structuredClone(settings.layouts||{});
  let tab='general';
  let previewSize=settings.invoice_size;
  modal('Edit print templates','Set the design for each paper size and check it against the live preview.',`
    <div class="print-template-editor">
      <div class="print-editor-fields">
        <div class="tabs" aria-label="Template settings">
          ${['general',...layoutSizes].map(size=>`<button type="button" data-paper-tab="${size}" aria-pressed="${size==='general'}">${size==='general'?'General':paperSizes[size].label}</button>`).join('')}
        </div>
        <div class="print-general">
          <div class="form-grid">
            <label>Default invoice paper<select name="invoice_size">${paperOptions(printSizes.invoice,settings.invoice_size)}</select></label>
            <label>Default ledger paper<select name="ledger_size">${paperOptions(printSizes.ledger,settings.ledger_size)}</select></label>
            <label>Default sales template<select name="sale_template">${option('normal','Normal Slip',settings.sale_template==='normal')}${option('doctor','Doctor Slip',settings.sale_template==='doctor')}</select></label>
            <label>Print font<select name="font">${Object.entries(fonts).map(([key,label])=>option(key,label,key===settings.font)).join('')}</select></label>
            ${textField('color','Accent color',settings.color,'type="color" required')}
          </div>
          ${textField('invoice_text','Invoice footer text',settings.invoice_text,'maxlength="240"')}
          ${textField('return_text','Return note footer text',settings.return_text,'maxlength="240"')}
          ${textField('ledger_text','Ledger footer text',settings.ledger_text,'maxlength="240"')}
          ${textField('promotion','Software or company promotion',settings.promotion,'maxlength="240"')}
        </div>
        <div class="print-size-editor" hidden></div>
      </div>
      <section class="print-editor-preview" aria-label="Print preview">
        <div class="form-grid preview-controls">
          <label>Template<select data-preview-template aria-label="Template">
            ${Object.entries(templates).map(([key,label])=>option(key,label,key===(settings.sale_template==='doctor'?'doctor':'invoice'))).join('')}</select></label>
          <label>Paper size<select data-preview-size aria-label="Preview paper size"></select></label>
        </div>
        <div class="preview-stage"><article data-preview-paper aria-label="Template preview"></article></div>
      </section>
    </div>`,
    form=>submit('print-settings',{...formData(form),layouts},'Print templates updated.',loadPharmacySettings),'Save print settings',true);
  dialog.querySelector('.print-template-editor').closest('form').classList.add('print-editor-form');
  const form=dialog.querySelector('form');
  const general=form.querySelector('.print-general');
  const editor=form.querySelector('.print-size-editor');
  const type=form.querySelector('[data-preview-template]');
  const sizeControl=form.querySelector('[data-preview-size]');
  const paper=form.querySelector('[data-preview-paper]');
  const stage=paper.parentElement;
  function renderSizeEditor() {
    const layout=layouts[tab]||{};
    const style=layout.style||'classic';
    const palette=printDesigns[style];
    editor.innerHTML=`
      <fieldset><legend>Design for ${paperSizes[tab].label}</legend><div class="print-design-cards">
        ${Object.entries(printDesigns).map(([key,design])=>`<button type="button" class="btn" data-design-card="${key}" aria-pressed="${key===style}">
          <span class="design-swatch" style="--swatch:${design.primary};--swatch-accent:${design.secondary}"></span>${design.label}</button>`).join('')}
      </div></fieldset>
      <div class="form-grid">
        <label>Primary color<input data-print-field="primary" type="color" value="${esc(layout.primary||palette.primary)}"></label>
        <label>Secondary color<input data-print-field="secondary" type="color" value="${esc(layout.secondary||palette.secondary)}"></label>
        <label>Paper font<select data-print-field="font">${option('','Use general font',!layout.font)}
          ${Object.entries(fonts).map(([key,label])=>option(key,label,key===layout.font)).join('')}</select></label>
        <label>Text size (%)<input data-print-field="scale" type="number" min="80" max="125" value="${layout.scale||100}" required></label>
      </div>
      ${[['title','Sales invoice title'],['header','Extra header line'],['footer','Footer for this size'],['terms','Terms or additional note']]
        .map(([key,label])=>`<label>${label}<input data-print-field="${key}" value="${esc(layout[key]||'')}" maxlength="240"></label>`).join('')}
      <fieldset><legend>Show on print</legend><div class="form-grid">
        ${Object.entries(visibility).filter(([key])=>key!=='signatures'||!thermalSize(tab)).map(([key,label])=>
          `<label class="return-restock"><input type="checkbox" data-print-show="${key}" ${(layout.show?.[key]??['logo','address','phone'].includes(key))?'checked':''}> ${label}</label>`).join('')}
      </div></fieldset>`;
  }
  function paintPreview() {
    let sizes=templateSizes(type.value);
    if (!sizes.includes(previewSize)) previewSize=templateKind(type.value)==='ledger'?form.elements.ledger_size.value:form.elements.invoice_size.value;
    sizeControl.innerHTML=paperOptions(sizes,previewSize);
    const theme={...formData(form),layouts};
    renderPrintLayout(paper,templateKind(type.value),previewSize,{...sampleTemplate(type.value),...printBranding(profile),theme});
    fitPrintPreview(paper,previewSize,stage);
  }
  form.querySelectorAll('[data-paper-tab]').forEach(button=>button.addEventListener('click',()=>{
    tab=button.dataset.paperTab;
    for (const sibling of form.querySelectorAll('[data-paper-tab]')) sibling.setAttribute('aria-pressed',String(sibling===button));
    general.hidden=tab!=='general';
    editor.hidden=tab==='general';
    if (tab!=='general') {
      previewSize=tab;
      if (!templateSizes(type.value).includes(tab)) type.value=form.elements.sale_template.value==='doctor'?'doctor':'invoice';
      renderSizeEditor();
    } else {
      editor.replaceChildren();
    }
    paintPreview();
  }));
  form.addEventListener('input',event=>{
    const input=event.target;
    if (input===sizeControl) previewSize=input.value;
    if (input.name==='invoice_size'||input.name==='ledger_size') {
      previewSize=input.value;
      if (input.name==='ledger_size') type.value='customer';
      else if (templateKind(type.value)==='ledger') type.value=form.elements.sale_template.value==='doctor'?'doctor':'invoice';
    }
    if (input.name==='sale_template') type.value=input.value==='doctor'?'doctor':'invoice';
    if (input.dataset.printField||input.dataset.printShow) {
      if (!input.validity.valid) return;
      const layout=layouts[tab]||={};
      const field=input.dataset.printField;
      if (field) layout[field]=field==='scale'?Number(input.value):input.value;
      else (layout.show||={})[input.dataset.printShow]=input.checked;
    }
    paintPreview();
  });
  editor.addEventListener('click',event=>{
    const card=event.target.closest('[data-design-card]');
    if (!card) return;
    const style=card.dataset.designCard;
    const {primary,secondary}=printDesigns[style];
    Object.assign(layouts[tab]||={},{style,primary,secondary});
    renderSizeEditor();
    editor.querySelector(`[data-design-card="${style}"]`)?.focus();
    paintPreview();
  });
  type.addEventListener('change',paintPreview);
  const observer=new ResizeObserver(()=>fitPrintPreview(paper,previewSize,stage));
  observer.observe(stage);
  dialog.addEventListener('close',()=>observer.disconnect(),{once:true});
  paintPreview();
}

async function logoData(file) {
  if (file.size>10*1024*1024) throw new Error('Choose an image smaller than 10 MB.');
  if (!['image/png','image/jpeg','image/webp'].includes(file.type)) throw new Error('Choose a PNG, JPEG, or WebP image.');
  let bitmap;
  try { bitmap=await createImageBitmap(file); }
  catch { throw new Error('This logo image could not be opened.'); }
  try {
    const canvas=document.createElement('canvas');
    const scale=Math.min(1,320/Math.max(bitmap.width,bitmap.height));
    canvas.width=Math.max(1,Math.round(bitmap.width*scale));
    canvas.height=Math.max(1,Math.round(bitmap.height*scale));
    canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
    return canvas.toDataURL('image/png');
  } finally {
    bitmap.close();
  }
}

function editPharmacyProfile() {
  if (!isAdmin() || !pharmacyProfile) return;
  const profile=pharmacyProfile;
  let replacement;
  let selection=0;
  modal('Edit pharmacy details','These details will print on sales invoices, purchase invoices, and ledgers.',`
    ${textField('name','Pharmacy name',profile.name,'required maxlength="100"')}
    <label>Address<textarea name="address" aria-label="Address" rows="3" maxlength="350" placeholder="Enter the pharmacy address">${esc(profile.address)}</textarea></label>
    ${textField('phone','Phone number',profile.phone,'type="tel" maxlength="60"')}
    <label>Pharmacy logo<input type="file" name="logo_file" accept="image/png,image/jpeg,image/webp"></label>
    <div class="heading-actions"><div id="edit-logo-preview" class="profile-logo"></div>
    <button type="button" id="remove-pharmacy-logo" class="btn small danger">Remove logo</button></div>
    <small class="form-help">PNG, JPEG, or WebP. Choose an image smaller than 10 MB.</small>`,form=>{
      const {name,address,phone}=formData(form);
      const details={name,address,phone};
      if (replacement!==undefined) details.logo=replacement;
      submit('pharmacy-profile',details,'Pharmacy details saved.',loadPharmacySettings);
    },'Save pharmacy details');
  const form=dialog.querySelector('form');
  const input=form.elements.logo_file;
  const error=form.querySelector('.form-error');
  const preview=form.querySelector('#edit-logo-preview');
  const remove=form.querySelector('#remove-pharmacy-logo');
  const save=form.querySelector('[type="submit"]');
  function showLogo(value) {
    preview.replaceChildren();
    if (value) {
      const logo=document.createElement('img');
      logo.src=value;
      logo.alt='Pharmacy logo preview';
      preview.append(logo);
    } else {
      preview.textContent='No logo added';
    }
    remove.hidden=!value;
  }
  showLogo(profile.logo);
  input.addEventListener('change',async ()=>{
    const file=input.files[0];
    if (!file) return;
    const number=++selection;
    error.textContent='';
    save.disabled=true;
    try {
      const encoded=await logoData(file);
      if (number!==selection) return;
      replacement=encoded;
      showLogo(encoded);
    } catch(problem) {
      if (number!==selection) return;
      error.textContent=problem.message;
      input.value='';
    } finally {
      if (number===selection) save.disabled=false;
    }
  });
  remove.addEventListener('click',()=>{
    selection++;
    replacement=null;
    input.value='';
    error.textContent='';
    save.disabled=false;
    showLogo(null);
  });
}

async function branchOverview() {
  if (!isAdmin()) return;
  modal('Branches','Review today’s activity by location. Stock and balances are tracked separately.',
    '<p id="branch-overview-loading" role="status">Loading branches…</p>',null,'',true);
  const loading=dialog.querySelector('#branch-overview-loading');
  try {
    const result=await workspaceGet('branches');
    if (!dialog.open||!loading.isConnected) return;
    modal('Branches','Review today’s activity by location. Stock and balances are tracked separately.',`
      <div class="inner-table">${table(['Branch','Open sales','Completed today','Sales today','Stock units','Cash','Bank',''],
        result.branches.map(branch=>`<tr><td class="primary-cell">${esc(branch.name)}
          <small class="cell-sub">${esc(branch.code)}${branch.address?' · '+esc(branch.address):''}</small></td>
          <td>${fmt.format(branch.pending)}</td><td>${fmt.format(branch.completed)}</td><td>${cash(branch.sales)}</td><td>${fmt.format(branch.stock_units)}</td>
          <td>${branch.cash===null?'Opening cash needed':cash(branch.cash)}</td><td>${cash(branch.bank)}</td>
          <td>${branch.id===data.branch.id?'Active':btn('Open branch',null,action('switch-branch',branch.id),'small')}</td></tr>`).join(''))}</div>
      ${btn('Add branch','plus',action('new-branch'),'primary')}`,null,'',true);
  } catch(error) { if (loading.isConnected) loading.textContent=error.message; }
}

function branchForm() {
  if (!isAdmin()) return;
  modal('Add branch','The new location starts with the shared catalogue and its own stock, sales, and cash balances.',`
    ${textField('name','Branch name','','required maxlength="100"')}
    ${textField('code','Branch code','','required minlength="2" maxlength="20" pattern="[A-Za-z0-9][A-Za-z0-9\\-]{1,19}"')}
    ${textField('address','Branch address','','maxlength="250"')}
    ${textField('phone','Branch phone','','type="tel" maxlength="60"')}`,
    form=>submit('branches',formData(form),'Branch created.',branchOverview),'Create branch');
}

async function cashClosing() {
  if (!data.can_close_cash||!has('finance')) return;
  const stillOpen=dialog.open?dialog.querySelector('form'):null;
  try {
    const result=await workspaceGet('cash-closing');
    if (stillOpen?!stillOpen.isConnected:dialog.open) return;
    const drawers=result.drawers;
    const ready=drawers.filter(drawer=>drawer.expected!==null);
    const request_key=crypto.randomUUID();
    modal('Cash closing','Count the physical cash in the drawer and record any difference.',`
      ${ready.length?`<label>Cash drawer<select name="account_id">${ready.map(drawer=>option(drawer.id,drawer.name)).join('')}</select></label>
      <div class="detail-status" aria-live="polite" id="closing-comparison"></div>
      ${textField('counted','Counted cash (Rs)','','type="number" min="0" step="0.01" required')}
      ${textField('note','Note (optional)','','maxlength="250"')}`:'<p class="detail-note">Set an opening balance for an assigned drawer before closing it.</p>'}
      <div class="inner-table">${table(['Closed','Drawer','Recorded by','Expected','Counted','Difference','Note'],result.history.map(entry=>`<tr>
        <td>${dateTime(entry.created)}</td><td>${esc(entry.name)}</td><td>${esc(entry.staff_name)}</td>
        <td>${cash(entry.expected)}</td><td>${cash(entry.counted)}</td><td>${cash(entry.counted-entry.expected)}</td><td>${esc(entry.note||'—')}</td></tr>`).join(''),
        'No cash shifts have been closed.')}</div>`,ready.length?form=>{
          const fields=formData(form);
          const drawer=ready.find(item=>item.id===Number(fields.account_id));
          submit('cash-closing',{...fields,request_key,expected:drawer.expected,movement_id:drawer.movement_id},'Cash closing recorded.',cashClosing);
      }:null,'Record cash closing',true);
    const form=dialog.querySelector('form');
    const comparison=form.querySelector('#closing-comparison');
    if (comparison) {
      function compareCash() {
        const drawer=ready.find(item=>item.id===Number(form.elements.account_id.value));
        const counted=form.elements.counted.value;
        comparison.textContent=`Expected ${cash(drawer.expected)}${counted===''?'':` · Difference ${cash(Math.round(Number(counted)*100)-drawer.expected)}`}`;
      }
      form.elements.account_id.addEventListener('change',()=>{
        form.elements.counted.value='';
        compareCash();
      });
      form.addEventListener('input',compareCash);
      compareCash();
    }
  } catch(error) { toast(error.message); }
}

async function bulkReceive() {
  if (!isAdmin()||!has('purchases')) return;
  const suppliers=data.contacts.filter(contact=>contact.kind==='supplier');
  if (!suppliers.length) {
    modal('Bulk receive','Add a supplier before uploading an invoice.',btn('Add supplier','plus',action('new-supplier'),'primary'));
    return;
  }
  let preview=null;
  modal('Bulk receive','Upload one supplier invoice for medicines already in your catalogue.',`
    <div class="import-guide"><a class="btn small" href="/pharmadesk-receiving-template.csv" download>Download receiving template</a>
      <p>Upload a CSV or Excel file with up to 100 batch rows. Enter one row per product and batch. Retain leading zeros in SKUs by formatting them as text in Excel.</p></div>
    <div class="form-grid"><label>Supplier<select name="supplier_id" aria-label="Supplier" required>${option('','Choose supplier')}${suppliers.map(contact=>option(contact.id,contact.name)).join('')}</select></label>
      ${textField('invoice','Supplier invoice number','','maxlength="250" required')}</div>
    <label>Payment status<select name="payment_status">${option('unpaid','Unpaid')}${option('paid','Paid in full')}</select></label>
    <fieldset id="bulk-payment" hidden disabled>${methodField()}</fieldset>
    <label>Receiving file<input name="file" type="file" accept=".xlsx,.csv" required></label>
    <div id="receiving-review" aria-live="polite"></div>`,async form=>{
    if (requestInProgress) return;
    if (preview) {
      submit('bulk-receive',{...preview,mode:'post'},'Purchase posted and stock received.',()=>navigate('purchases'));
      return;
    }
    const file=form.elements.file.files[0];
    const error=form.querySelector('.form-error');
    const button=form.querySelector('button[type="submit"]');
    button.disabled=true;
    requestInProgress=true;
    error.textContent='';
    try {
      if (!file||file.size>1_500_000||!/\.(csv|xlsx)$/i.test(file.name)) throw new Error('Choose a CSV or Excel file of 1.5 MB or less.');
      const fields=formData(form);
      delete fields.file;
      const payload={...fields,paid:fields.payment_status==='paid'};
      if (/\.xlsx$/i.test(file.name)) {
        payload.xlsx=await new Promise((resolve,reject)=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(',')[1]);
          reader.onerror=()=>reject(new Error('Could not read the Excel file.'));
          reader.readAsDataURL(file);
        });
      } else payload.csv=await file.text();
      const result=await post('bulk-receive',{...payload,mode:'preview'});
      if (!form.isConnected||form.elements.file.files[0]!==file||JSON.stringify({...formData(form),file:undefined})!==JSON.stringify(fields)) return;
      if (result.issues.length) {
        form.querySelector('#receiving-review').innerHTML=`<div class="import-issues"><strong>Fix these rows before posting.</strong><ul>
          ${result.issues.map(issue=>`<li>Row ${issue.row} · ${esc(issue.message)}</li>`).join('')}</ul></div>`;
      } else {
        preview={...payload,reviewed_rows:result.rows};
        form.querySelector('#receiving-review').innerHTML=`<p><strong>${result.count} ${result.count===1?'batch row':'batch rows'} · ${cash(result.total)}</strong></p>
          ${table(['SKU / Product','Batch','Received units','Line total'],result.rows.map(row=>`<tr>
            <td>${esc(row.sku)} · ${esc(row.name)}</td><td>${esc(row.batch)}</td><td>${row.quantity}</td><td>${cash(row.total)}</td></tr>`).join(''))}`;
        button.textContent='Post purchase';
      }
    } catch(problem) { error.textContent=problem.message; }
    finally { requestInProgress=false;button.disabled=false; }
  },'Review receipt',true);
  const form=dialog.querySelector('form');
  const payment=form.querySelector('#bulk-payment');
  form.addEventListener('change',()=>{
    payment.hidden=payment.disabled=form.elements.payment_status.value!=='paid';
    preview=null;
    form.querySelector('#receiving-review').replaceChildren();
    form.querySelector('button[type="submit"]').textContent='Review receipt';
  });
  form.addEventListener('input',()=>{
    preview=null;
    form.querySelector('#receiving-review').replaceChildren();
    form.querySelector('button[type="submit"]').textContent='Review receipt';
  });
}

function backupRestoreHelp() {
  modal('Backup restore process','Recovery is performed by the database operator into a new schema.',`
    <ol><li>Download the latest backup and identify an active administrator username from the pharmacy.</li>
      <li>Have the database operator run the repository’s restore command in an isolated recovery database. They set a new administrator password.</li>
      <li>Review the recovered stock, invoices and balances before switching the pharmacy to the recovery database.</li></ol>`);
}

function controlledRegister() {
  if (!isAdmin()) return;
  modal('Controlled medicine register','Compare recorded balances with the physical count by batch.',`
    <label>Medicine<select name="register_product">${option('','All medicines')}
      ${data.products.map(product=>option(product.id,product.name)).join('')}</select></label>
    <div id="controlled-register-results" aria-live="polite"></div>`,null,'',true);
  const form=dialog.querySelector('form');
  const output=form.querySelector('#controlled-register-results');
  const select=form.elements.register_product;
  let sequence=0;
  async function load(before=0) {
    const request=++sequence;
    output.textContent='Loading register…';
    try {
      const response=await fetch(branchApi('/api/controlled-register?'+new URLSearchParams({before,product:select.value})));
      const result=await response.json();
      if (!response.ok) throw new Error(result.error||'Could not load the register.');
      if (!output.isConnected||sequence!==request) return;
      output.innerHTML=`<section><h3>Current recorded stock</h3>
        ${table(['Medicine','Batch','In stock'],result.balances.map(row=>`<tr><td>${esc(row.name)}</td><td>${esc(row.lot)}</td><td>${fmt.format(row.quantity)}</td></tr>`).join(''),'No controlled stock matches this filter.')}</section>
        <section><h3>Register entries</h3>${table(['Time / staff','Medicine / batch','Movement / reference','Quantity','Stock change','Stock after'],result.entries.map(row=>`<tr>
          <td>${dateTime(row.created)}<small class="cell-sub">${esc(row.staff_name)}</small></td>
          <td>${esc(row.product_name)}<small class="cell-sub">${esc(row.batch||'Batch unverified')}</small></td>
          <td>${esc(row.operation)}<small class="cell-sub">${esc(row.reference)}</small></td>
          <td>${fmt.format(row.quantity)}</td><td>${row.stock_change>0?'+':''}${fmt.format(row.stock_change)}</td><td>${row.stock_after??'—'}</td>
        </tr>`).join(''),'No controlled-medicine movements recorded.')}</section>
        <div class="heading-actions">${before?'<button type="button" class="btn small" id="register-latest">Latest</button>':''}
        ${result.next?'<button type="button" class="btn small" id="register-older">Older entries</button>':''}</div>`;
      output.querySelector('#register-latest')?.addEventListener('click',()=>load());
      output.querySelector('#register-older')?.addEventListener('click',()=>load(result.next));
    } catch(error) {
      if (output.isConnected&&sequence===request) output.textContent=error.message;
    }
  }
  select.addEventListener('change',()=>load());
  load();
}

const actions = {
  'branch-overview':branchOverview,'new-branch':branchForm,'switch-branch':chooseBranch,
  'cash-closing':cashClosing,'bulk-receive':bulkReceive,'backup-restore-help':backupRestoreHelp,
  'controlled-approval':reviewControlledOrder,'controlled-register':controlledRegister,'refresh-order-details':async id=>{
    const trigger=dialog.querySelector('[data-action="refresh-order-details"]');
    try {
      await refresh();
      if (trigger?.isConnected&&dialog.open) orderDetails(id);
    } catch(error) { toast(error.message); }
  },
  'add-cash-drawer':addCashDrawer,
  'open-sale-returns':openSaleReturns,'new-open-return':openSaleReturnForm,
  'new-staff-group':staffGroupForm,'edit-staff-group':staffGroupForm,
  'voucher-templates':voucherTemplateList,'new-voucher-template':voucherTemplateForm,'edit-voucher-template':voucherTemplateForm,'post-voucher':voucherForm,
  'expiry-alert-settings':expiryAlertSettings,
  'new-sale':orderForm,'new-purchase':purchaseForm,'order':orderDetails,'print-order':printReceipt,'print-purchase':printPurchase,
  'edit-purchase-draft':id=>{
    const draft=data.purchase_drafts?.find(item=>item.id===id);
    if (draft) purchaseForm(undefined,draft);
  },
  'new-product':()=>productForm(),'bulk-products':bulkProducts,'edit-product':productForm,'product-details':productDetails,'print-labels':labelDialog,'adjust':adjustmentForm,
  'inventory-categories':inventoryCategories,'new-inventory-category':addInventoryCategory,
  'purchase':purchaseDetails,'new-customer':()=>contactForm('customer'),'new-supplier':()=>contactForm('supplier'),
  'edit-contact':id=>contactForm(data.contacts.find(c=>c.id===id)?.kind,id),
  'new-user':()=>userForm(),'edit-user':userForm,'account':accountDialog,'password':passwordDialog,'sign-out':signOut,
  'edit-pharmacy-profile':editPharmacyProfile,
  'edit-print-settings':editPrintSettings,
  'sale-returns':id=>showInvoiceReturns('sale',id),'purchase-returns':id=>showInvoiceReturns('purchase',id),
  'new-expense':()=>ledgerForm('expense'),'new-income':()=>ledgerForm('income'),'new-capital':()=>ledgerForm('equity'),
  'finance-accounts':financeAccounts,'new-finance-account':addFinanceAccount,'contact-ledger':showContactLedger,
  'add-bank':bankForm,'cash-opening':openingBalanceForm,'fund-transfer':fundTransferForm,
  'refresh-activity':()=>loadActivity(),'more-activity':loadActivity,
  'report-page':loadReport,
  'download-report':downloadReport,
  'report-order':id=>openReportInvoice('sale',id),'report-purchase':id=>openReportInvoice('purchase',id),
  'quick-find':quickFind,
  'keyboard-help':keyboardHelp,
  'theme':()=>applyTheme(currentTheme()==='dark'?'light':'dark'),
  'go-customers':()=>navigate('customers'),'go-sales':()=>openSalesList(salesTabs[data.user.role][0]),
  'go-finance':()=>navigate('finance'),'go-purchases':()=>navigate('purchases'),
  'go-inventory':()=>openStockList(),'go-inventory-dashboard':()=>navigate('inventory-dashboard'),
  'sales-active':()=>openSalesList('active'),'sales-picking':()=>openSalesList('picking'),
  'sales-ready':()=>openSalesList('ready'),'sales-completed':()=>openSalesList(data.user.role==='cashier'?'paid':'completed'),
  'desk-picking':()=>{queueTab='picking';queueSearch='';render();},
  'desk-ready':()=>{queueTab='ready';queueSearch='';render();},
  'desk-low-stock':()=>{stockAlertsTab='low';render();},
  'desk-expiring-stock':()=>{stockAlertsTab='expiry';render();},
  'desk-expired-stock':()=>{stockAlertsTab='expired';render();},
  'view-low-stock':()=>openStockList('low'),'view-expiring-stock':()=>openStockList('expiry'),
  'view-expired-stock':()=>openStockList('expired'),
  'inventory-group':id=>openStockList('all',data.inventory_categories.find(category=>category.id===id)?.name.toLowerCase()||''),
  'receive-item':purchaseForm,'report-sales':()=>openReport('sales'),'report-inventory':()=>openReport('inventory'),
  'report-sales-returns':()=>openReport('sales-returns'),'report-purchase-returns':()=>openReport('purchase-returns'),
  'credit-order':id=>modal('Complete sale on account','This releases the medicines and adds the amount to the customer’s balance.',
    '',()=>submit('order-status',{id,action:'credit'},'Sale added to the customer ledger.',()=>{salesTab='credit';navigate('sales');orderDetails(id);}),
    'Confirm on-account sale'),
  'older-history':()=>refreshHistory(1),'newer-history':()=>refreshHistory(-1),
  'close':()=>dialog.close(),'menu':()=>{
    const open=document.body.classList.toggle('nav-open');
    document.querySelector('.mobile-menu').setAttribute('aria-expanded',String(open));
  },
  'cancel-order':id=>modal('Cancel '+orderNo(id),'This releases the reserved stock.', '',
    ()=>submit('order-status',{id,action:'cancelled'},'Order cancelled.'),'Cancel order')
};

document.addEventListener('click',event=>{
  const control=event.target.closest('[data-action]');
  if (control&&allowedAction(control.dataset.action)) actions[control.dataset.action]?.(control.dataset.id ? Number(control.dataset.id) : undefined);
  const tab=event.target.closest('[data-tab]');
  if (tab) {
    if (tab.dataset.tab==='sales') salesTab=tab.dataset.value;
    if (tab.dataset.tab==='inventory') inventoryTab=tab.dataset.value;
    if (tab.dataset.tab==='inventory-view') inventoryView=tab.dataset.value;
    if (tab.dataset.tab==='finance') financeTab=tab.dataset.value;
    if (tab.dataset.tab==='queue') queueTab=tab.dataset.value;
    if (tab.dataset.tab==='stock-alerts') stockAlertsTab=tab.dataset.value;
    if (tab.dataset.tab==='reports'&&tab.dataset.value!==reportType) {
      reportType=tab.dataset.value;
      main.replaceChildren();
    }
    render();
    main.querySelector(`[data-tab="${tab.dataset.tab}"][data-value="${tab.dataset.value}"]`)?.focus();
  }
});
main.addEventListener('submit',event=>{
  if (event.target.id!=='report-form') return;
  event.preventDefault();
  reportFilters[reportType]=formData(event.target);
  loadReport();
});
document.addEventListener('input',event=>{
  if (event.target.id==='filter') { filter=event.target.value;render(); }
  if (event.target.id==='queue-search') {queueSearch=event.target.value;render();}
  if (event.target.id==='activity-search') {
    activitySequence++;
    clearTimeout(activityTimer);
    activityTimer=setTimeout(()=>loadActivity(),250);
  }
});
document.querySelector('#skip-workspace').addEventListener('click',event=>{
  event.preventDefault();
  main.focus();
});

function listKeyboard(event) {
  const field=event.target;
  const step=event.key==='ArrowDown'||event.key==='ArrowRight'?1:-1;
  if (field.matches('[data-tab]')&&['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) {
    const options=[...field.closest('.tabs').querySelectorAll('[data-tab]')];
    const index=event.key==='Home'?0:event.key==='End'?options.length-1:(options.indexOf(field)+step+options.length)%options.length;
    event.preventDefault();
    options[index].click();
    return;
  }
  if (field.matches('#filter,#queue-search,#activity-search')&&['ArrowDown','Enter','Escape'].includes(event.key)) {
    if (event.key==='Escape'&&field.value) {
      event.preventDefault();
      field.value='';
      field.dispatchEvent(new Event('input',{bubbles:true}));
      return;
    }
    const scope=field.closest('.panel')||main;
    const first=scope.querySelector('tbody button[data-action]:enabled');
    if (!first||(event.key!=='ArrowDown'&&(event.key!=='Enter'||!field.value.trim()))) return;
    event.preventDefault();
    first.focus();
    if (event.key==='Enter') first.click();
    return;
  }
  if (!field.matches('tbody button[data-action]')||!['ArrowDown','ArrowUp','Home','End'].includes(event.key)) return;
  const row=field.closest('tr');
  const target=event.key==='Home'?row.parentElement.firstElementChild:event.key==='End'?row.parentElement.lastElementChild:
    step===1?row.nextElementSibling:row.previousElementSibling;
  if (!target&&step===-1) {
    const search=(field.closest('.panel')||main).querySelector('#filter,#queue-search,#activity-search');
    if (search) {event.preventDefault();search.focus();}
    return;
  }
  const actionName=CSS.escape(field.dataset.action);
  const next=target?.querySelector(`button[data-action="${actionName}"]:enabled`)||target?.querySelector('button[data-action]:enabled');
  if (next) {event.preventDefault();next.focus();}
}

document.addEventListener('keydown',event=>{
  if (event.defaultPrevented||event.isComposing||!data) return;
  const key=event.key.toLowerCase();
  if ((event.ctrlKey||event.metaKey)&&!event.altKey) {
    if (key==='k'&&!dialog.open) {event.preventDefault();quickFind();return;}
    if (!dialog.open&&key!=='enter') return;
    if (key==='i'&&dialog.open) {
      const add=dialog.querySelector('[data-action="add-line"]');
      if (add) {event.preventDefault();if (!requestInProgress&&!event.repeat) add.click();}
      return;
    }
    const submitter=key==='s'&&dialog.open?dialog.querySelector('#save-purchase-draft'):
      key==='enter'?(dialog.open?dialog.querySelector('.modal-footer [type="submit"].primary'):main.querySelector('#report-form [type="submit"]')):null;
    if (submitter) {
      event.preventDefault();
      if (!submitter.disabled&&!requestInProgress&&!event.repeat) submitter.form.requestSubmit(submitter);
    }
    return;
  }
  if (event.altKey&&event.shiftKey&&!event.ctrlKey&&!event.metaKey) {
    const letter=event.code.startsWith('Key')?event.code.slice(3):'';
    if (dialog.open) {
      if (letter==='D') {
        const remove=event.target.closest('.line-item')?.querySelector('.remove-line:enabled');
        if (remove) {event.preventDefault();if (!requestInProgress&&!event.repeat) remove.click();}
      }
      if (letter==='T') {
        const buttons=[...dialog.querySelectorAll('.print-controls button:enabled,[data-print-return]:enabled')];
        if (!buttons.length) return;
        event.preventDefault();
        if (printPreparing||event.repeat) return;
        const focused=buttons.find(button=>button===document.activeElement);
        if (focused||buttons.length===1) (focused||buttons[0]).click();
        else buttons[0].focus();
      }
    } else {
      const task=workspaceShortcuts().find(task=>task.key===letter);
      if (task) {event.preventDefault();if (!requestInProgress&&!event.repeat) task.run();}
    }
    return;
  }
  if (dialog.open||event.altKey||event.ctrlKey||event.metaKey) return;
  if (!event.target.closest('input,select,textarea,[contenteditable="true"]')) {
    if (key==='?'||(event.code==='Slash'&&event.shiftKey)) {event.preventDefault();keyboardHelp();return;}
    if (key==='/') {event.preventDefault();focusLocalSearch();return;}
  }
  listKeyboard(event);
});
document.addEventListener('change',event=>{
  if (event.target.id==='branch-picker') chooseBranch(event.target.value);
  const reportForm=event.target.closest('#report-form');
  if (reportForm && event.target.name==='preset' && event.target.value!=='custom') {
    for (const [name,value] of Object.entries(reportDates(event.target.value))) reportForm.elements[name].value=value;
  }
  if (reportForm && ['start','end'].includes(event.target.name)) reportForm.elements.preset.value='custom';
  if (event.target.id==='period') {
    chartPeriod=Number(event.target.value);
    document.querySelector('.chart-wrap').outerHTML=chart();
  }
  if (event.target.id==='inventory-category') {
    inventoryCategory=event.target.value;
    render();
    document.querySelector('#inventory-category')?.focus();
  }
});
window.addEventListener('hashchange',()=>{
  if (!data) return;
  const next=pageFromHash();
  const changed=page!==next;
  if (changed) {page=next;filter='';}
  document.body.classList.remove('nav-open');
  render();
  if (changed&&!dialog.open) main.focus();
});
window.addEventListener('afterprint',()=>{
  document.querySelector('#print-receipt').replaceChildren();
  document.querySelector('#live-paper-rule').textContent='';
});
document.addEventListener('visibilitychange',()=>{
  if (data&&document.visibilityState==='visible'&&!dialog.open&&!requestInProgress) refresh().catch(()=>{});
});
loadSession().catch(error=>{main.textContent=error.message;});
setInterval(()=>{
  if (data&&!dialog.open&&!requestInProgress&&document.visibilityState==='visible'&&document.activeElement?.id!=='period') refresh().catch(()=>{});
},12000);
