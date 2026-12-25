import { store, catName, catIcon } from '../store.js';
import { html, icon, money, monthName, shiftMonth } from '../format.js';
import { monthHead } from './shared.js';
import { trendChart } from '../charts.js';

function forecast(f) {
  const basis = f.basis === 'history' ? 'trung bình 3 tháng trước' : 'từ đầu tháng tới nay';
  return html`<section><h2>Dự báo cuối tháng: khoảng ${money(f.total)}</h2><table class="stack" style="margin-top:8px"><tbody>
    <tr><td>Đã chi đến hôm nay</td><td class="num">${money(f.spent)}</td></tr>
    <tr><td>Các khoản sắp đến hạn</td><td class="num">${money(f.known)}</td></tr>
    <tr><td>Chi hằng ngày: ${money(f.pace)} × ${f.daysLeft} ngày còn lại<br><small>Tính ${basis}, không gồm nhà ở và khoản định kỳ</small></td><td class="num">${money(f.pace * f.daysLeft)}</td></tr></tbody></table></section>`;
}

export function reports() {
  const s = store.summary, before = monthName(shiftMonth(store.month, -1)).toLowerCase();
  const diff = s.expenses - s.previousExpenses;
  const rows = s.categories.filter(c => c.spent || c.previous);
  return html`${monthHead(html`<button type="button" class="btn" data-action="print">${icon('print')}In hoặc lưu PDF</button>`, 'Báo cáo')}
    <p style="font-size:18px;max-width:62ch">${!s.count ? 'Tháng này chưa có giao dịch nào.' : html`Bạn chi <b>${money(s.expenses)}</b>${s.previousExpenses > 0 && !s.today ? html`, ${diff > 0 ? 'nhiều hơn' : 'ít hơn'} ${before} <b>${money(Math.abs(diff))}</b>` : ''}${s.income > 0 ? html`${s.balance >= 0 ? ' và giữ lại được' : ' và chi quá thu nhập'} <b>${money(Math.abs(s.balance))}</b>, bằng ${Math.round(Math.abs(s.balance) / s.income * 100)}% thu nhập` : ''}.`}</p>
    <section><div class="title"><h2>Thu và chi 6 tháng</h2><div class="key"><span class="box" style="--c:#0b6b4f">Thu</span><span class="box" style="--c:#d58a5c">Chi</span></div></div><div class="chart" id="trend-chart"></div></section>
    ${s.forecast && forecast(s.forecast)}
    <section><h2>So với ${before}</h2>${s.today && html`<small>Tháng này mới đến ngày ${s.today}, tháng trước tính đủ cả tháng.</small>`}
      ${!rows.length ? html`<p class="empty">Chưa có khoản chi để so sánh.</p>` : html`<table class="stack"><thead><tr><th>Danh mục</th><th class="num">Tháng trước</th><th class="num">Tháng này</th><th class="num">Chênh lệch</th></tr></thead><tbody>
      ${rows.map(c => { const d = c.spent - c.previous; return html`<tr><td><span class="cat">${icon(catIcon(c.category))}${catName(c.category)}</span></td><td class="num soft" data-l="Trước">${money(c.previous)}</td><td class="num" data-l="Nay">${money(c.spent)}</td><td class="num ${d > 0 ? 'bad' : ''}">${d > 0 ? '+' : ''}${money(d)}</td></tr>`; })}</tbody></table>`}</section>`;
}
reports.after = () => trendChart(document.querySelector('#trend-chart'), store.summary.trend);
