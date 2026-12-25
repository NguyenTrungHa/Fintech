import { store, KINDS, walletName } from '../store.js';
import { html, icon, money, day } from '../format.js';

export function wallets() {
  const { wallets: list, transfers } = store.state;
  const total = list.reduce((a, w) => a + w.balance, 0);
  return html`<div class="head"><h1>Ví và tài khoản</h1><div><button type="button" class="btn" data-action="transfer">${icon('transfer')}Chuyển tiền</button><button type="button" class="btn main" data-action="add-wallet">${icon('plus')}Thêm ví</button></div></div>
    <div class="left-to-spend"><div><p>Tổng số dư</p><strong>${money(total)}</strong></div></div>
    <section style="margin-top:20px">${list.map(w => html`<button type="button" class="entry" data-action="edit-wallet" data-id="${w.id}">${icon(w.kind)}<span>${w.name}<small>${KINDS[w.kind]}, ban đầu ${money(w.opening)}</small></span><strong class="${w.balance < 0 ? 'bad' : ''}">${money(w.balance)}</strong></button>`)}
      <p class="soft" style="margin-top:10px"><small>Số dư là số bạn tự ghi, SmartSpend không kết nối với ngân hàng. Nếu lệch so với thực tế, sửa số dư ban đầu của ví.</small></p></section>
    <section><h2>Chuyển tiền gần đây</h2>${transfers.length ? transfers.slice(0, 15).map(t => html`<div class="entry">${icon('transfer')}<span>${t.note || 'Chuyển tiền'}<small>${day(t.date)}, ${walletName(t.fromWallet)} sang ${walletName(t.toWallet)}</small></span><span><strong>${money(t.amount)}</strong> <button type="button" class="link danger" data-action="remove-transfer" data-id="${t.id}">Xóa</button></span></div>`)
      : html`<p class="empty">Chưa có lần chuyển nào. Dùng khi rút tiền mặt hoặc nạp ví, để khoản đó không bị tính nhầm là chi tiêu.</p>`}</section>`;
}
