import { PATHS } from './icons.js';

/* html`...` tự escape mọi giá trị chèn vào, nên mô tả do người dùng nhập không thể thành mã HTML. */
class Safe { constructor(text) { this.text = text; } toString() { return this.text; } }
const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const render = v => v instanceof Safe ? v.text
  : Array.isArray(v) ? v.map(render).join('')
  : v === null || v === undefined || v === false ? ''
  : String(v).replace(/[&<>"']/g, c => ESCAPES[c]);
export const html = (parts, ...values) => new Safe(parts.reduce((out, part, i) => out + render(values[i - 1]) + part));
export const icon = name => new Safe(`<svg class="icon" viewBox="0 0 256 256" aria-hidden="true"><path d="${PATHS[name] || PATHS.other}"/></svg>`);

const group = n => String(Math.abs(Math.round(n))).replace(/\B(?=(\d{3})+$)/g, '.');
export const money = n => `${n < 0 ? '−' : ''}${group(n)} ₫`;
export const signed = (n, type) => `${type === 'income' ? '+' : '−'}${group(n)} ₫`;
export const short = n => n >= 1e9 ? `${+(n / 1e9).toFixed(1)} tỷ`.replace('.', ',') : n >= 1e6 ? `${+(n / 1e6).toFixed(1)} tr`.replace('.', ',') : `${Math.round(n / 1000)}k`;
export const typedMoney = text => Number(text.replace(/\D/g, '')) * (/^\s*[-−]/.test(text) ? -1 : 1);
/* Ô tiền hiểu phép tính và đơn vị như nhiều app thu chi: "35k", "1tr5", "20k+15k", "120.000/3".
   Tự đọc từng ký hiệu, không dùng eval. Không hiểu được thì trả NaN. */
function readTerm(term) {
  let m = term.match(/^(\d+)(?:tr|triệu)(\d{1,3})$/);
  if (m) return Number(m[1]) * 1e6 + Number(m[2].padEnd(3, '0')) * 1000;
  m = term.match(/^(\d[\d.,]*)(k|nghìn|ngàn|tr|triệu)?$/);
  if (!m) return NaN;
  const [, digits, unit] = m;
  const plain = Number(digits.replace(/[.,]/g, ''));
  if (!unit) return plain;
  const value = /^\d+[.,]\d{1,2}$/.test(digits) ? Number(digits.replace(',', '.')) : plain;
  return value * (unit === 'tr' || unit === 'triệu' ? 1e6 : 1000);
}
export function readAmount(text) {
  let s = String(text).normalize('NFC').toLowerCase().replace(/\s|₫|đ|vnd|vnđ/g, '').replace(/×|x/g, '*').replace(/÷|:/g, '/').replace(/−/g, '-');
  if (!s) return 0;
  const negative = s.startsWith('-');
  if (negative) s = s.slice(1);
  const parts = s.split(/([+*/-])/);
  if (parts.length % 2 === 0) return NaN;
  const sum = [];                       // nhân chia trước, cộng trừ sau
  let value = readTerm(parts[0]);
  for (let i = 1; i < parts.length; i += 2) {
    const op = parts[i], next = readTerm(parts[i + 1]);
    if (op === '*') value *= next;
    else if (op === '/') value /= next;
    else { sum.push(value); value = op === '-' ? -next : next; }
  }
  const total = Math.round(sum.reduce((a, b) => a + b, value));
  return Number.isFinite(total) ? (negative ? -total : total) : NaN;
}
export const isPlainAmount = text => /^\s*[-−]?[\d.\s]*$/.test(text);
export const groupTyped = text => { const n = typedMoney(text); return text.replace(/\D/g, '') ? `${/^\s*[-−]/.test(text) ? '-' : ''}${group(n)}` : text.trim() === '-' ? '-' : ''; };

const WEEKDAYS = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
export const weekday = iso => WEEKDAYS[new Date(iso + 'T12:00').getDay()];
export const day = iso => { const [y, m, d] = iso.split('-'); return `${d}/${m}/${y}`; };
export const dayShort = iso => day(iso).slice(0, 5);
export const monthName = m => `Tháng ${Number(m.slice(5))}, ${m.slice(0, 4)}`;
export const shiftMonth = (month, delta) => {
  const n = Number(month.slice(0, 4)) * 12 + Number(month.slice(5)) - 1 + delta;
  return `${Math.floor(n / 12)}-${String(n % 12 + 1).padStart(2, '0')}`;
};
