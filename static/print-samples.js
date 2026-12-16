export const templates = {
  invoice:'Sales invoice', doctor:'Doctor Slip', purchase:'Purchase invoice', 'sale-return':'Sales return note',
  'purchase-return':'Purchase return note', customer:'Customer ledger', supplier:'Supplier ledger'
};

export const templateKind = template => ['customer','supplier'].includes(template)?'ledger':'invoice';

export function templateSizes(template) {
  return templateKind(template)==='ledger'?['a4','a5']:['80','50','a4','a5'];
}

const shop={shop:'Your Pharmacy',shopLines:['Main Market, Lahore','0300 0000000']};

function sampleInvoice(){
  const items=[['Panadol 500 mg',2,9000],['Cetirizine 10 mg',1,12500],['ORS sachet',3,3500]]
    .map(([name,quantity,rate])=>({name,quantity,rate,amount:quantity*rate}));
  return {...shop,title:'Sales invoice',reference:'SO-0042',date:'14 Dec 2026 · 02:35 pm',contactLabel:'Customer',
    contact:'Ayesha Khan',enteredBy:'Sarah Ahmed',items,total:41000,due:0,payments:[
      {label:'Paid ·',value:'Bank transfer'},{label:'Bank ·',value:'Meezan Bank'},
      {label:'Payment recorded by ·',value:'Ali Raza'}]};
}

function sampleLedger(template){
  const customer=template==='customer';
  const opening=customer?25000:250000;
  const entries=customer?[
    ['05 Dec','SO-0031','Sale','Sarah Ahmed',860,0],
    ['05 Dec','SO-0031','Cash received','Sarah Ahmed',0,360],
    ['09 Dec','SO-0031','Bank transfer · Meezan Bank','Sarah Ahmed',0,500],
    ['14 Dec','SO-0042','Sale','Sarah Ahmed',410,0],
    ['14 Dec','SO-0042','Bank transfer · Meezan Bank','Sarah Ahmed',0,410]
  ]:[
    ['03 Dec','INV-1056','Purchase','Sarah Ahmed',12500,0],
    ['06 Dec','INV-1056','Bank transfer · Meezan Bank','Sarah Ahmed',0,6000],
    ['11 Dec','INV-1067','Purchase','Bilal Ahmed',4200,0],
    ['14 Dec','INV-1067','Cash paid','Bilal Ahmed',0,1000]
  ];
  let balance=opening;
  const rows=[{date:'01 Dec',reference:'—',activity:'Opening balance',charge:0,payment:0,balance:opening}];
  for (const [date,reference,activity,enteredBy,charge,payment] of entries) {
    balance+=(charge-payment)*100;
    rows.push({date,reference,activity,enteredBy,charge:charge*100,payment:payment*100,balance});
  }
  return {...shop,title:templates[template],period:'01–14 Dec 2026',contact:customer?'Ayesha Khan':'City Medical Distributors',
    contactLines:customer?['Customer ID C-001','0300 0000001']:['Supplier ID S-001','0300 0000011'],
    balanceLabel:customer?'Receivable balance':'Payable balance',chargeLabel:customer?'Charged':'Billed',
    balance,rows,printDate:'14 Dec 2026',preparedBy:'Ali Raza'};
}
export function sampleTemplate(template) {
  if (template==='invoice') return sampleInvoice();
  if (template==='doctor') {
    const sample=sampleInvoice();
    sample.items[0].directions={schedule:{morning:'1',afternoon:'1',evening:'1'},note:'Sample directions for layout preview'};
    return {...sample,title:'Doctor Slip',doctorSlip:true};
  }
  if (templateKind(template)==='ledger') return sampleLedger(template);
  const purchase=template!=='sale-return';
  const returns=template!=='purchase';
  const item=purchase?{name:'Panadol 500 mg',quantity:returns?2:10,rate:6500,batch:'LOT-2401'}:
    {name:'Panadol 500 mg',quantity:1,rate:9000,batch:'LOT-2401'};
  const amount=item.quantity*item.rate;
  return {...shop,title:templates[template],
    reference:returns?(purchase?'PR-0014':'SR-0027'):'INV-1056',
    ...(returns?{originalInvoice:purchase?'INV-1056':'SO-0042',reason:'Items returned against the original invoice.'}:{due:amount}),
    date:'14 Dec 2026 · 02:35 pm',contactLabel:purchase?'Supplier':'Customer',
    contact:purchase?'City Medical Distributors':'Ayesha Khan',
    enteredBy:'Sarah Ahmed',items:[{...item,amount}],total:amount};
}
