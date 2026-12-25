import { store, catName, catIcon } from '../store.js';
import { html, icon, money, monthName } from '../format.js';
import { monthHead, notices, barClass } from './shared.js';

const nearestMonth = () => store.state.budgetMonths.filter(m => m < store.month).at(-1) || store.state.budgetMonths.find(m => m > store.month);

export function budgets() {
  const s = store.summary, rows = s.budgetCategories, source = nearestMonth();
  const buttons = html`<button type="button" class="btn main" data-action="add-budget">${icon('plus')}Đặt hạn mức</button>`;
  const elsewhere = s.categories.filter(c => !c.limit && c.spent > 0);
  return html`${monthHead(buttons, 'Ngân sách')}
    ${!rows.length ? html`<div class="empty"><p>${monthName(store.month)} chưa có hạn mức nào.</p>${source && html`<button type="button" class="btn main" data-action="copy-budget" data-month="${source}" data-empty="1">Dùng hạn mức ${monthName(source).toLowerCase()}</button>`}</div>` : html`
    <table class="stack"><thead><tr><th>Danh mục</th><th style="width:26%">Tiến độ</th><th class="num">Đã chi</th><th class="num">Hạn mức</th><th class="num">Còn lại</th><th><span class="sr">Thao tác</span></th></tr></thead><tbody>
      ${rows.map(b => html`<tr><td><span class="cat">${icon(catIcon(b.category))}<b style="font-weight:500">${catName(b.category)}</b></span></td>
        <td class="full"><div class="bar" title="${Math.round(b.spent / b.limit * 100)}% hạn mức"><i class="${barClass(b)}" style="width:${Math.min(100, b.spent / b.limit * 100)}%"></i>${s.today && html`<b style="left:${s.today / s.days * 100}%"></b>`}</div></td>
        <td class="num" data-l="Đã chi">${money(b.spent)}</td><td class="num" data-l="Hạn mức">${money(b.limit)}</td>
        <td class="num ${b.spent > b.limit ? 'bad' : ''}" data-l="Còn">${money(b.limit - b.spent)}</td>
        <td class="actions"><button type="button" class="link" data-action="edit-budget" data-id="${b.category}" aria-label="Sửa hạn mức ${catName(b.category)}">Sửa</button> <button type="button" class="link danger" data-action="remove-budget" data-id="${b.category}" aria-label="Xóa hạn mức ${catName(b.category)}">Xóa</button></td></tr>`)}
      </tbody><tfoot><tr><td>Tổng</td><td></td><td class="num" data-l="Đã chi">${money(rows.reduce((a, b) => a + b.spent, 0))}</td><td class="num" data-l="Hạn mức">${money(s.budgetTotal)}</td><td class="num" data-l="Còn">${money(s.budgetTotal - rows.reduce((a, b) => a + b.spent, 0))}</td><td></td></tr></tfoot></table>
    <p class="soft" style="margin-top:10px"><small>${s.today && 'Vạch đen là hôm nay. Thanh màu vượt qua vạch nghĩa là bạn đang chi nhanh hơn dự định. '}${source && html`<button type="button" class="link" data-action="copy-budget" data-month="${source}">Dùng lại hạn mức ${monthName(source).toLowerCase()}</button>`}</small></p>
    ${notices(s)}`}
    ${elsewhere.length > 0 && html`<section><h2>Có chi nhưng chưa đặt hạn mức</h2>${elsewhere.map(c => html`<div class="entry">${icon(catIcon(c.category))}<span>${catName(c.category)}<small>${money(c.spent)}</small></span><button type="button" class="link" data-action="edit-budget" data-id="${c.category}">Đặt hạn mức</button></div>`)}</section>`}`;
}
