export const paperSizes = {
  50:{label:'50 mm',width:50,height:126}, 80:{label:'80 mm',width:80,height:123},
  a5:{label:'A5',width:148,height:210}, a4:{label:'A4',width:210,height:297}
};

const escapeText = value => String(value ?? '').replace(/[&<>"']/g, character =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
const currency = new Intl.NumberFormat('en-PK',{maximumFractionDigits:2});
const money = amount => 'Rs '+currency.format(amount/100);
const field = (label,value) => `<dt>${label}</dt><dd>${escapeText(value)}</dd>`;
const printLogo = data => data.logo?.startsWith('data:image/png;base64,')?
  `<img class="printed-logo" src="${escapeText(data.logo)}" alt="">`:'';
const fonts = {system:'system-ui,sans-serif',sans:'Arial,Helvetica,sans-serif',
  serif:'Georgia,serif',mono:'"Courier New",monospace'};
const promotion = data => data.theme?.promotion?`<p class="print-promotion">${escapeText(data.theme.promotion)}</p>`:'';

export const doseTimes = {morning:'Morning',afternoon:'Afternoon',evening:'Evening'};

export function printMedicineDirections(directions) {
  if (!directions?.schedule && !directions?.note) return '';
  const amounts = directions.schedule;
  return `<div class="medicine-directions">${amounts?`<strong class="dose-sequence">${Object.keys(doseTimes)
    .map(time=>escapeText(amounts[time])).join(' + ')}</strong><div class="dose-times">${Object.entries(doseTimes)
    .map(([time,label])=>`<span>${label} <strong>${escapeText(amounts[time])}</strong></span>`).join('')}</div>`:''}
    ${directions.note?`<p class="dose-note">${escapeText(directions.note)}</p>`:''}</div>`;
}

export function pageRule(size, height=paperSizes[size].height, margin=0) {
  return `@page {size: ${paperSizes[size].width}mm ${height}mm; margin: ${margin}mm;}`;
}

function invoice(data, size) {
  const narrow = size==='50';
  const lines = data.items.map(item=>{
    const name = escapeText(item.name)+(item.batch?`<small class="item-unit">Batch ${escapeText(item.batch)}</small>`:'');
    const directions = data.doctorSlip?printMedicineDirections(item.directions):'';
    return narrow?`<li><strong>${name}</strong><div><span>${item.quantity} × ${money(item.rate)}</span>
      <strong>${money(item.amount)}</strong></div>${directions}</li>`:
      `<tr><td><strong>${name}</strong>${directions}</td><td>${item.quantity}</td><td>${money(item.rate)}</td><td>${money(item.amount)}</td></tr>`;
  }).join('');
  const detail = narrow?`<ul class="compact-items">${lines}</ul>`:
    `<table><thead><tr><th>Item</th><th>Qty</th><th>Rate</th><th>Amount</th></tr></thead><tbody>${lines}</tbody></table>`;
  const payments = (data.payments || []).map(payment=>`<p><strong>${escapeText(payment.label)}</strong>
    ${escapeText(payment.value)}</p>`).join('');
  const footer = data.originalInvoice?data.theme?.return_text:data.theme?.invoice_text;
  return `<header class="sale-header">${printLogo(data)}<h2>${escapeText(data.shop)}</h2>${data.shopLines.map(line=>`<p>${escapeText(line)}</p>`).join('')}</header>
    <div class="sale-title">${escapeText(data.title.toUpperCase())}</div>
    <dl class="sale-meta">${field(data.originalInvoice?'Return note':'Invoice',data.reference)}
    ${data.originalInvoice?field('Original invoice',data.originalInvoice):''}${field('Date',data.date)}
    ${field(data.contactLabel,data.contact)}${field('Entered by',data.enteredBy || 'Unavailable')}</dl>
    ${detail}<section class="sale-total">${data.originalInvoice?'':`<div><span>Subtotal</span><span>${money(data.total)}</span></div>`}
    <div class="grand"><span>${data.originalInvoice?'Return total':'Total'}</span><span>${money(data.total)}</span></div>
    ${data.returned?`<div><span>Returned</span><span>${money(data.returned)}</span></div>`:''}
    ${data.due!==undefined?`<div><span>Balance due</span><span>${money(data.due)}</span></div>`:''}</section>
    ${data.reason?`<p class="sale-payment"><strong>Reason</strong> ${escapeText(data.reason)}</p>`:''}
    ${payments?`<div class="sale-payment">${payments}</div>`:''}
    <footer class="sale-footer"><p>${escapeText(footer ?? 'Please keep this invoice for your records.')}</p>${promotion(data)}</footer>`;
}

function ledger(data) {
  const rows = data.rows.map(row=>`<tr><td>${escapeText(row.date)}</td><td><strong>${escapeText(row.reference)}</strong>
    ${row.reference==='—'?'':`<small>Entered by ${escapeText(row.enteredBy || 'Unavailable')}</small>`}</td>
    <td>${escapeText(row.activity)}</td><td class="money">${row.charge?money(row.charge):'—'}</td>
    <td class="money">${row.payment?money(row.payment):'—'}</td><td class="money">${money(row.balance)}</td></tr>`).join('');
  const charges=data.rows.reduce((total,row)=>total+row.charge,0);
  const payments=data.rows.reduce((total,row)=>total+row.payment,0);
  return `<header class="ledger-heading"><div>${printLogo(data)}<div class="shop-name">${escapeText(data.shop)}</div>
    <p>${data.shopLines.map(escapeText).join('<br>')}</p></div><div><h2>${escapeText(data.title)}</h2>
    <p>${escapeText(data.period)}<br>All amounts in PKR</p></div></header>
    <section class="ledger-meta"><div><h3>${escapeText(data.contact)}</h3><p>${data.contactLines.map(escapeText).join('<br>')}</p></div>
    <div class="ledger-balance"><p>${escapeText(data.balanceLabel)}</p><strong>${money(data.balance)}</strong></div></section>
    <table class="ledger-table"><colgroup><col style="width:12%"><col style="width:22%"><col style="width:22%"><col style="width:14%"><col style="width:14%"><col style="width:16%"></colgroup>
    <thead><tr><th>Date</th><th>Reference</th><th>Activity</th><th class="money">${escapeText(data.chargeLabel)}</th><th class="money">${escapeText(data.creditLabel || 'Payment')}</th><th class="money">Balance</th></tr></thead>
    <tbody>${rows || '<tr><td colspan="6">No transactions recorded.</td></tr>'}</tbody>
    <tfoot><tr><td colspan="3">Period totals</td><td class="money">${money(charges)}</td><td class="money">${money(payments)}</td><td class="money">${money(data.balance)}</td></tr></tfoot></table>
    <footer class="ledger-footer"><p>Printed ${escapeText(data.printDate)} · Prepared by ${escapeText(data.preparedBy)}</p>
    <p>${escapeText(data.theme?.ledger_text ?? 'Contact the pharmacy if any invoice or payment needs correction.')}</p>${promotion(data)}</footer>`;
}

export function renderPrintLayout(paper, kind, size, data) {
  const dimensions=paperSizes[size];
  const thermal=kind==='invoice';
  paper.className='paper '+(thermal?'thermal '+(size==='50'?'narrow':'wide')+(data.doctorSlip?' doctor-slip':''):'ledger '+size);
  paper.style.setProperty('--paper-width',dimensions.width+'mm');
  paper.style.setProperty('--paper-height',dimensions.height+'mm');
  paper.style.setProperty('--print-font',fonts[data.theme?.font] || fonts.system);
  paper.style.setProperty('--print-accent',/^#[\da-f]{6}$/i.test(data.theme?.color || '')?data.theme.color:'#24202c');
  paper.innerHTML=thermal?invoice(data,size):ledger(data);
}
