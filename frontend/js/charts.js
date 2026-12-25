/* Biểu đồ SVG tự vẽ, không dùng thư viện. */
import { html, money, short, monthName } from './format.js';

const HEIGHT = 230, TOP = 14, BOTTOM = 26, LEFT = 46;

/* Mốc trục tung tròn số: 1, 2 hoặc 5 nhân lũy thừa của 10. */
function ticks(max) {
  const raw = max / 4, power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].find(n => n * power >= raw) * power;
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, i) => i * step);
}

const grid = (values, y, width) => values.map(v => html`<line x1="${LEFT}" x2="${width}" y1="${y(v)}" y2="${y(v)}" stroke="#e6eae6"/>
  <text x="${LEFT - 8}" y="${y(v) + 4}" text-anchor="end">${v ? short(v) : '0'}</text>`);

/* Chi cộng dồn theo ngày: tháng này, tháng trước, đường ngân sách và phần dự báo. */
export function spendChart(box, s) {
  if (!box.clientWidth) return;
  const width = box.clientWidth, right = width - 6;
  const forecast = s.forecast && s.forecast.daysLeft > 0 ? s.forecast.total : 0;
  const scale = ticks(Math.max(s.budgetTotal, s.daily.at(-1), s.previousDaily.at(-1), forecast, 100000));
  const top = scale.at(-1);
  const x = d => LEFT + (d - 1) / 30 * (right - LEFT);
  const y = v => TOP + (1 - v / top) * (HEIGHT - TOP - BOTTOM);
  const line = values => values.map((v, i) => `${i ? 'L' : 'M'}${x(i + 1).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const last = s.daily.length, spent = s.daily.at(-1);
  box.innerHTML = html`<svg viewBox="0 0 ${width} ${HEIGHT}" height="${HEIGHT}" role="img" aria-label="Chi cộng dồn: ${money(spent)}; tháng trước cả tháng ${money(s.previousExpenses)}; ngân sách ${money(s.budgetTotal)}">
    ${grid(scale, y, right)}
    ${[1, 5, 10, 15, 20, 25, 30].map(d => html`<text x="${x(d)}" y="${HEIGHT - 6}" text-anchor="middle">${d}</text>`)}
    ${s.budgetTotal > 0 && html`<line x1="${LEFT}" x2="${right}" y1="${y(s.budgetTotal)}" y2="${y(s.budgetTotal)}" stroke="#1d2420" stroke-width="1.5"/>`}
    <path d="${line(s.previousDaily)}" fill="none" stroke="#b9c2bc" stroke-width="2"/>
    ${forecast > 0 && html`<path d="M${x(last)},${y(spent)}L${x(s.days)},${y(forecast)}" stroke="#0b6b4f" stroke-width="2" stroke-dasharray="4 4"/>`}
    <path d="${line(s.daily)}" fill="none" stroke="#0b6b4f" stroke-width="3" stroke-linejoin="round"/>
    ${s.today && html`<circle cx="${x(last)}" cy="${y(spent)}" r="5" fill="#0b6b4f" stroke="#fff" stroke-width="2"/>`}
    <line id="cursor" y1="${TOP}" y2="${HEIGHT - BOTTOM}" stroke="#5a655f" visibility="hidden"/>
  </svg>`;
  const cursor = box.querySelector('#cursor'), readout = document.querySelector('#readout'), idle = readout.textContent;
  box.onpointermove = event => {
    const px = event.clientX - box.getBoundingClientRect().left;
    const d = Math.max(1, Math.min(31, Math.round((px - LEFT) / (right - LEFT) * 30) + 1));
    cursor.setAttribute('x1', x(d)); cursor.setAttribute('x2', x(d)); cursor.setAttribute('visibility', 'visible');
    const now = s.daily[d - 1], before = s.previousDaily[d - 1];
    readout.textContent = `Hết ngày ${d}: ${now === undefined ? 'chưa có số liệu tháng này' : `đã chi ${money(now)}`}` + (before === undefined ? '' : `, tháng trước ${money(before)}`);
  };
  box.onpointerleave = () => { cursor.setAttribute('visibility', 'hidden'); readout.textContent = idle; };
}

/* Thu và chi 6 tháng. */
export function trendChart(box, trend) {
  if (!box.clientWidth) return;   // trang đang ẩn, chưa có kích thước để vẽ
  const width = box.clientWidth, right = width - 4;
  const scale = ticks(Math.max(100000, ...trend.flatMap(t => [t.income, t.expenses])));
  const y = v => TOP + (1 - v / scale.at(-1)) * (HEIGHT - TOP - BOTTOM);
  const slot = (right - LEFT) / trend.length, bar = Math.min(34, slot / 3);
  box.innerHTML = html`<svg viewBox="0 0 ${width} ${HEIGHT}" height="${HEIGHT}" role="img" aria-label="Thu và chi 6 tháng gần nhất">
    ${grid(scale, y, right)}
    ${trend.map((t, i) => {
      const mid = LEFT + slot * (i + .5);
      const rect = (v, dx, color, label) => html`<rect x="${mid + dx}" y="${y(v)}" width="${bar}" height="${y(0) - y(v)}" fill="${color}"><title>${monthName(t.month)}: ${label} ${money(v)}</title></rect>`;
      return html`${rect(t.income, -bar - 1, '#0b6b4f', 'thu')}${rect(t.expenses, 1, '#d58a5c', 'chi')}
        <text x="${mid}" y="${HEIGHT - 6}" text-anchor="middle">T${Number(t.month.slice(5))}</text>`;
    })}</svg>`;
}
