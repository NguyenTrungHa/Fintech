import { store, catName, catIcon, walletName } from '../store.js';
import { html, icon, money, signed, day, weekday } from '../format.js';

export function recurring() {
  const list = store.state.recurring;
  const monthly = type => list.filter(r => r.active && r.type === type).reduce((a, r) => a + (r.frequency === 'weekly' ? r.amount * 52 / 12 : r.amount), 0);
  return html`<div class="head"><h1>Khoản định kỳ</h1><div><button type="button" class="btn main" data-action="add-recurring">${icon('plus')}Thêm khoản định kỳ</button></div></div>
    <p class="note">Tiền phòng, gói cước, lương… Đến ngày, SmartSpend tự ghi vào sổ khi bạn mở ứng dụng. Ứng dụng không chuyển tiền thật.</p>
    ${!list.length ? html`<p class="empty">Chưa có khoản định kỳ nào.</p>` : html`<table class="stack" style="margin-top:18px"><thead><tr><th>Khoản</th><th>Lặp lại</th><th>Lần tới</th><th class="num">Số tiền</th><th><span class="sr">Thao tác</span></th></tr></thead><tbody>
      ${list.map(r => html`<tr class="${r.active ? '' : 'soft'}"><td><span class="cat">${icon(catIcon(r.category))}<span>${r.description}<br><small>${catName(r.category)}, ${walletName(r.walletId)}</small></span></span></td>
        <td>${r.frequency === 'monthly' ? 'Mỗi tháng' : weekday(r.nextDate) + ' mỗi tuần'}</td><td>${r.active ? day(r.nextDate) : 'Đang tạm dừng'}</td><td class="num ${r.type === 'income' ? 'in' : ''}">${signed(r.amount, r.type)}</td>
        <td class="actions full"><button type="button" class="link" data-action="toggle-recurring" data-id="${r.id}">${r.active ? 'Tạm dừng' : 'Bật lại'}</button> <button type="button" class="link" data-action="edit-recurring" data-id="${r.id}">Sửa</button></td></tr>`)}</tbody></table>
      <p class="soft" style="margin-top:12px">Trung bình mỗi tháng: thu ${money(monthly('income'))}, chi ${money(monthly('expense'))}.</p>`}`;
}
