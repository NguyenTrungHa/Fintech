import { store, catName, catIcon, walletName } from '../store.js';
import { html, icon, money, signed, dayShort, monthName } from '../format.js';
import { monthHead, quickBox, notices, barClass } from './shared.js';
import { spendChart } from '../charts.js';

function headline(s) {
  if (!s.budgetTotal) return html`<div><p>Đã chi trong tháng</p><strong>${money(s.expenses)}</strong><p class="soft">Chưa đặt hạn mức cho tháng này. <a href="#/ngan-sach">Đặt ngân sách</a></p></div>`;
  const over = s.budgetRemaining < 0;
  const amount = html`<strong class="${over ? 'bad' : ''}">${money(Math.abs(s.budgetRemaining))}</strong>`;
  if (!s.today) return html`<div><p>${over ? 'Vượt ngân sách' : 'Còn lại so với ngân sách'}</p>${amount}<p class="soft">Hạn mức ${money(s.budgetTotal)}, đã chi ${money(s.expenses)}</p></div>`;
  const bills = s.upcoming.filter(u => u.type === 'expense').reduce((a, u) => a + u.amount, 0);
  return html`<div><p>${over ? 'Đã chi vượt ngân sách' : 'Còn được chi trong tháng'}</p>${amount}
    <p class="soft">${over ? `Hạn mức cả tháng là ${money(s.budgetTotal)}` : html`Khoảng <b>${money(Math.floor(s.dailyAllowance / 1000) * 1000)}</b> mỗi ngày ${s.daysLeft === 1 ? '(hôm nay là ngày cuối tháng)' : `trong ${s.daysLeft} ngày còn lại`}${bills > 0 ? `, đã chừa ${money(bills)} cho khoản định kỳ` : ''}`}</p></div>`;
}

/* Tài khoản mới: hỏi ba con số thay vì áp sẵn một ngân sách không phải của người dùng. */
const setup = () => html`<div class="head"><h1>Chào ${store.state.user.fullName}, bắt đầu với ba con số</h1></div>
  <form class="setup" data-submit="setup">
    <div class="field"><label for="s-monthly">Mỗi tháng bạn định chi khoảng bao nhiêu?</label><input id="s-monthly" name="monthly" data-money inputmode="numeric" required placeholder="4.000.000"><small>SmartSpend sẽ chia sẵn cho ăn uống, nhà ở, đi lại… Bạn sửa lại được bất cứ lúc nào.</small></div>
    <div class="field"><label for="s-cash">Tiền mặt đang có</label><input id="s-cash" name="cash" data-money inputmode="numeric" placeholder="0"></div>
    <div class="field"><label for="s-bank">Tiền trong thẻ ngân hàng</label><input id="s-bank" name="bank" data-money inputmode="numeric" placeholder="0"><small>Ghi số áng chừng là đủ. Không cần nhập số tài khoản.</small></div>
    <p class="error" role="alert" hidden></p>
    <button class="btn main">Bắt đầu</button> <button type="button" class="link" data-action="add-transaction">Bỏ qua, ghi giao dịch luôn</button></form>`;

export function overview() {
  if (!store.state.transactions.length && !store.summary.budgetTotal && store.state.budgetMonths.length <= 1) return setup();
  const { summary: s, state } = store;
  const recent = state.transactions.filter(t => t.date.startsWith(store.month) && t.date <= state.today).slice(0, 6);
  const spent = s.categories.filter(c => c.spent > 0 || c.limit);
  return html`${monthHead()}
    ${quickBox()}
    <div class="left-to-spend">${headline(s)}
      <dl class="totals"><div><dt>Thu</dt><dd class="in">${money(s.income)}</dd></div><div><dt>Chi</dt><dd>${money(s.expenses)}</dd></div>
        <div><dt>Còn dư</dt><dd class="${s.balance < 0 ? 'bad' : ''}">${money(s.balance)}</dd></div></dl></div>
    ${notices(s, 3)}
    <section><div class="title"><h2>Từ đầu tháng đến nay đã chi</h2>
        <div class="key"><span style="--c:#0b6b4f">${monthName(store.month)}</span>${s.forecast && html`<span class="dash" style="--c:#0b6b4f">Dự báo</span>`}<span style="--c:#b9c2bc">Tháng trước</span><span style="--c:#1d2420">Ngân sách</span></div></div>
      <div class="chart" id="spend-chart"></div>
      <p class="readout soft" id="readout">${s.forecast ? `Dự báo cuối tháng chi khoảng ${money(s.forecast.total)}.` : `Tháng trước chi ${money(s.previousExpenses)}.`}</p></section>
    <div class="cols">
      <section><div class="title"><h2>Tiền đi vào đâu</h2><a href="#/ngan-sach">Xem ngân sách</a></div>
        ${spent.length ? html`<table class="stack"><thead><tr><th>Danh mục</th><th style="width:34%">So với hạn mức</th><th class="num">Đã chi</th></tr></thead><tbody>
          ${spent.map(c => html`<tr><td><span class="cat">${icon(catIcon(c.category))}${catName(c.category)}</span></td>
            <td class="full">${c.limit ? html`<div class="bar" title="Hạn mức ${money(c.limit)}"><i class="${barClass(c)}" style="width:${Math.min(100, c.spent / c.limit * 100)}%"></i></div>` : html`<small>Chưa có hạn mức</small>`}</td>
            <td class="num">${money(c.spent)}</td></tr>`)}</tbody></table>` : html`<p class="empty">Tháng này chưa có khoản chi nào.</p>`}</section>
      <div><section><div class="title"><h2>Vừa ghi</h2><a href="#/giao-dich">Xem tất cả</a></div>
        ${recent.length ? recent.map(t => html`<button type="button" class="entry" data-action="edit-transaction" data-id="${t.id}">${icon(catIcon(t.category))}
          <span>${t.description}<small>${dayShort(t.date)}, ${walletName(t.walletId)}</small></span><strong class="${t.type === 'income' ? 'in' : ''}">${signed(t.amount, t.type)}</strong></button>`)
          : html`<p class="empty">Gõ thử “cơm trưa 35k” vào ô phía trên để ghi khoản đầu tiên.</p>`}</section>
      ${s.upcoming.length > 0 && html`<section><div class="title"><h2>Sắp đến hạn</h2><a href="#/dinh-ky">Khoản định kỳ</a></div>
        ${s.upcoming.map(u => html`<div class="entry">${icon(catIcon(u.category))}<span>${u.description}<small>${dayShort(u.date)}</small></span><strong class="${u.type === 'income' ? 'in' : ''}">${signed(u.amount, u.type)}</strong></div>`)}</section>`}</div>
    </div>`;
}
overview.after = () => { const box = document.querySelector('#spend-chart'); if (box) spendChart(box, store.summary); };
