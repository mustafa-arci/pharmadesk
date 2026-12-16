// Barcode rendering for product labels: EAN-13 for valid 13-digit codes, Code 128 for any other printable SKU.

const EAN_L = ['0001101','0011001','0010011','0111101','0100011','0110001','0101111','0111011','0110111','0001011'];
const EAN_G = ['0100111','0110011','0011011','0100001','0011101','0111001','0000101','0010001','0001001','0010111'];
const EAN_R = ['1110010','1100110','1101100','1000010','1011100','1001110','1010000','1000100','1001000','1110100'];
const EAN_PARITY = ['LLLLLL','LLGLGG','LLGGLG','LLGGGL','LGLLGG','LGGLLG','LGGGLL','LGLGLG','LGLGGL','LGGLGL'];

const CODE128 = ('212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 '+
  '122231 113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 '+
  '212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 '+
  '113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 '+
  '431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 '+
  '241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 '+
  '131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 211232').split(' ');
const CODE128_STOP = '2331112';
const START_B = 104;
const START_C = 105;
const SWITCH_B = 100;
const SWITCH_C = 99;

export function eanCheckDigit(digits12) {
  const sum = [...digits12].reduce((total,digit,index)=>total+Number(digit)*(index%2?3:1),0);
  return String((10-sum%10)%10);
}

export function isEan13(code) {
  return /^\d{13}$/.test(code) && eanCheckDigit(code.slice(0,12))===code[12];
}

function ean13Modules(code) {
  const first = Number(code[0]);
  let bits = '101';
  for (let i=1;i<=6;i++) bits += (EAN_PARITY[first][i-1]==='L'?EAN_L:EAN_G)[Number(code[i])];
  bits += '01010';
  for (let i=7;i<=12;i++) bits += EAN_R[Number(code[i])];
  return bits + '101';
}

function widthsToModules(widths) {
  let bits = '';
  [...widths].forEach((width,index)=>{ bits += (index%2?'0':'1').repeat(Number(width)); });
  return bits;
}

function code128Values(text) {
  // Code C packs digit pairs; use it for long all-digit runs, otherwise Code B.
  const values = [];
  let index = 0;
  let mode = null;
  const digitRun = from => { let end=from; while (end<text.length && /\d/.test(text[end])) end++; return end-from; };
  while (index < text.length) {
    const run = digitRun(index);
    if (run>=4) {
      const pairs = Math.floor(run/2);
      if (mode!=='C') { values.push(mode===null?START_C:SWITCH_C); mode='C'; }
      for (let i=0;i<pairs;i++) { values.push(Number(text.slice(index,index+2))); index+=2; }
      continue;
    }
    const code = text.charCodeAt(index);
    if (code<32 || code>126) return null;
    if (mode!=='B') { values.push(mode===null?START_B:SWITCH_B); mode='B'; }
    values.push(code-32);
    index++;
  }
  const check = values.reduce((sum,value,position)=>sum+value*(position||1),0)%103;
  return [...values,check];
}

function code128Modules(text) {
  const values = code128Values(text);
  if (!values) return null;
  return values.map(value=>widthsToModules(CODE128[value])).join('') + widthsToModules(CODE128_STOP);
}

export function barcodeModules(code) {
  if (typeof code!=='string' || !code) return null;
  return isEan13(code) ? ean13Modules(code) : code128Modules(code);
}

const escapeXml = text => text.replace(/[&<>"]/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[char]));

export function barcodeSvg(code, {height=48, module=2, label=true}={}) {
  const bits = barcodeModules(code);
  if (!bits) return '';
  const quiet = 10;
  const width = (bits.length+quiet*2)*module;
  const text = label ? 14 : 0;
  let bars = '';
  for (let i=0;i<bits.length;) {
    if (bits[i]!=='1') { i++; continue; }
    let run = 1;
    while (bits[i+run]==='1') run++;
    bars += `M${(i+quiet)*module} 0h${run*module}v${height}h-${run*module}z`;
    i += run;
  }
  const caption = label ? `<text x="${width/2}" y="${height+12}" text-anchor="middle" font-family="monospace" font-size="12">${escapeXml(code)}</text>` : '';
  return `<svg class="barcode" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height+text}" role="img" aria-label="Barcode ${escapeXml(code)}">`+
    `<rect width="100%" height="100%" fill="#fff"/><path d="${bars}" fill="#000"/>${caption}</svg>`;
}
