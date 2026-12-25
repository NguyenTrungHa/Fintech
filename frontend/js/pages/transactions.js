import { store, catName, catIcon, walletName, expenseCategories, fold, INCOME } from '../store.js';
import { html, icon, money, signed, weekday, dayShort } from '../format.js';
import { monthHead, quickBox } from './shared.js';
import { toast } from '../ui.js';

const filter = { text: '', type: '', category: '', wallet: '' };

const redraw = () => { document.querySelector('#ledger').innerHTML = ledger(); };
export function setFilter(name, value) { filter[name] = value; redraw(); }
export function clearFilter() { Object.keys(filter).forEach(k => { filter[k] = ''; }); }

const matching = () => store.state.transactions.filter(t => t.date.startsWith(store.month)
  && (!filter.type || t.type === filter.type) && (!filter.category || t.category === filter.category)
  && (!filter.wallet || t.walletId === filter.wallet) && fold(t.description).includes(fold(filter.text)));

function ledger() {
  const rows = matching();
  const today = store.state.today;
  // Lần chuyển tiền chỉ hiện khi không lọc theo loại, danh mục hay chữ.
  const transfers = filter.text || filter.type || filter.category ? [] : store.state.transfers.filter(t => t.date.startsWith(store.month)
    && (!filter.wallet || [t.fromWallet, t.toWallet].includes(filter.wallet)));
  const days = [...new Set([...rows, ...transfers].map(t => t.date))].sort().reverse();
  if (!days.length) return html`<p class="empty">${Object.values(filter).some(Boolean) ? 'Không có giao dịch nào khớp bộ lọc.' : 'Tháng này chưa có giao dịch. Ghi khoản đầu tiên ở ô phía trên, hoặc nhập file sao kê ngân hàng.'}</p>`;
  const total = type => rows.filter(t => t.type === type).reduce((a, t) => a + t.amount, 0);
  return html`<p class="soft" style="margin-top:14px">${rows.length} giao dịch, thu ${money(total('income'))}, chi ${money(total('expense'))}. Bấm vào một dòng để sửa hoặc xóa.</p>
    ${days.map(d => {
      const list = rows.filter(t => t.date === d), spent = list.filter(t => t.type === 'expense').reduce((a, t) => a + t.amount, 0);
      return html`<div class="day ${d === today ? 'now' : ''}"><span>${d === today ? 'Hôm nay' : weekday(d)}, ${dayShort(d)}</span><span>${spent > 0 ? `chi ${money(spent)}` : ''}</span></div>
        ${list.map(t => html`<button type="button" class="entry" data-action="edit-transaction" data-id="${t.id}">${icon(catIcon(t.category))}
          <span>${t.description}<small>${catName(t.category)}, ${walletName(t.walletId)}${t.recurringId ? ', định kỳ' : ''} ${d > today && html`<em>chưa tới ngày</em>`}</small></span>
          <strong class="${t.type === 'income' ? 'in' : ''}">${signed(t.amount, t.type)}</strong></button>`)}
        ${transfers.filter(t => t.date === d).map(t => html`<button type="button" class="entry" data-action="remove-transfer" data-id="${t.id}">${icon('transfer')}
          <span>${t.note || 'Chuyển tiền'}<small>${walletName(t.fromWallet)} sang ${walletName(t.toWallet)}</small></span><strong class="soft">${money(t.amount)}</strong></button>`)}`;
    })}`;
}

export function transactions() {
  const select = (name, label, options) => html`<select data-filter="${name}" aria-label="${label}"><option value="">${label}</option>${options.map(([v, l]) => html`<option value="${v}" ${filter[name] === v ? 'selected' : ''}>${l}</option>`)}</select>`;
  const filtering = filter.type || filter.category || filter.wallet;
  return html`${monthHead(html`<button type="button" class="btn" data-action="import">${icon('upload')}Nhập sao kê</button>
      <button type="button" class="btn" data-action="csv">${icon('download')}Xuất CSV</button>
      <button type="button" class="btn main on-tabs" data-action="add-transaction">${icon('plus')}Ghi giao dịch</button>`)}
    ${quickBox()}
    <div class="search"><input type="search" data-filter="text" value="${filter.text}" placeholder="Tìm theo mô tả" aria-label="Tìm theo mô tả"><button type="button" class="btn" data-action="filters" aria-expanded="${filtering ? 'true' : 'false'}">Lọc</button></div>
    <div class="filters" id="filters" ${filtering ? '' : 'hidden'}>${select('type', 'Thu và chi', [['expense', 'Chỉ khoản chi'], ['income', 'Chỉ khoản thu']])}
      ${select('category', 'Mọi danh mục', [...expenseCategories(), ...INCOME].map(c => [c, catName(c)]))}
      ${select('wallet', 'Mọi ví', store.state.wallets.map(w => [w.id, w.name]))}</div>
    <div id="ledger">${ledger()}</div>`;
}

export function exportCsv() {
  const rows = matching();
  if (!rows.length) { toast('Không có giao dịch nào để xuất.'); return; }
  // Thêm dấu nháy trước ô bắt đầu bằng = + - @ để Excel không chạy như công thức.
  const cell = v => `"${String(v).replace(/^(?=\s*[=+@-])/, "'").replace(/"/g, '""')}"`;
  const lines = [['Ngày', 'Loại', 'Danh mục', 'Ví', 'Mô tả', 'Số tiền'],
    ...rows.map(t => [t.date, t.type === 'income' ? 'Thu' : 'Chi', catName(t.category), walletName(t.walletId), t.description, t.amount])];
  download(`SmartSpend_${store.month}.csv`, '\ufeff' + lines.map(r => r.map(cell).join(',')).join('\r\n'), 'text/csv');
  toast(`Đã xuất ${rows.length} giao dịch.`);
}

export function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type: type + ';charset=utf-8' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
