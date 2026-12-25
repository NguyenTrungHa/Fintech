/* Nhập sao kê: chọn file, xem lại từng dòng, rồi mới lưu. */
import { api } from '../api.js';
import { store, categoriesOf, catName } from '../store.js';
import { openDialog } from '../ui.js';
import { save } from '../forms.js';
import { html, signed, day } from '../format.js';

const SOURCES = { history: 'theo lịch sử', keyword: 'theo từ khóa', file: 'theo file', default: 'chưa đoán được' };

export function importDialog() {
  const dialog = openDialog('Nhập sao kê ngân hàng', html`
    <p class="note">Chọn file CSV tải từ ngân hàng hoặc xuất từ Excel. File cần có cột Ngày, Mô tả và Số tiền (hoặc Ghi nợ, Ghi có). Bạn sẽ xem lại trước khi lưu.</p>
    <div class="field" style="margin-top:16px"><label for="csv-file">File CSV</label><input id="csv-file" type="file" accept=".csv,.txt,text/csv"></div>
    <p class="error" role="alert" hidden></p>`);
  dialog.querySelector('#csv-file').onchange = async event => {
    const file = event.target.files[0], error = dialog.querySelector('.error');
    if (!file) return;
    error.hidden = true;
    try {
      if (file.size > 2_000_000) throw new Error('File lớn hơn 2 MB. Hãy chia nhỏ theo tháng.');
      const text = await file.text();
      if (text.includes('\u0000') || text.startsWith('PK')) throw new Error('Đây có vẻ là file Excel. Hãy lưu lại dưới dạng “CSV UTF-8” rồi thử lại.');
      const result = await api('POST', '/import/preview', { text });
      if (!result.rows.length) throw new Error('Không đọc được giao dịch nào trong file.');
      review(result);
    } catch (e) { error.textContent = e.message; error.hidden = false; }
  };
}

function review({ rows, skipped, truncated }) {
  const duplicates = rows.filter(r => r.duplicate).length, similar = rows.filter(r => r.similar).length;
  const dialog = openDialog(`Xem lại ${rows.length} giao dịch`, html`
    <p class="note">${duplicates > 0 && `${duplicates} dòng trùng với giao dịch đã có nên được bỏ chọn sẵn. `}${similar > 0 && `${similar} dòng có thể trùng cũng được bỏ chọn, hãy xem lại. `}${skipped > 0 && `${skipped} dòng không có ngày hoặc số tiền hợp lệ đã bị bỏ qua. `}${truncated && 'Chỉ đọc 2.000 dòng đầu.'}</p>
    <div class="field" style="max-width:260px;margin-top:12px"><label for="import-wallet">Lưu vào ví</label><select id="import-wallet">${store.state.wallets.map(w => html`<option value="${w.id}" ${w.kind === 'bank' ? 'selected' : ''}>${w.name}</option>`)}</select></div>
    <table class="stack"><thead><tr><th>Lưu</th><th>Ngày</th><th>Mô tả</th><th>Danh mục</th><th class="num">Số tiền</th></tr></thead><tbody>
      ${rows.map((r, i) => html`<tr><td class="tick"><input type="checkbox" data-row="${i}" ${r.duplicate || r.similar ? '' : 'checked'} aria-label="Lưu dòng ${i + 1}"></td><td>${day(r.date)}</td>
        <td class="full">${r.description}${r.duplicate && html`<br><small class="near">trùng giao dịch đã có</small>`}${r.similar && html`<br><small class="near">có thể trùng “${r.similar.description}” ngày ${day(r.similar.date)}</small>`}</td>
        <td><select data-category="${i}" aria-label="Danh mục dòng ${i + 1}">${categoriesOf(r.type).map(c => html`<option value="${c}" ${c === r.category ? 'selected' : ''}>${catName(c)}</option>`)}</select><small>${SOURCES[r.source]}</small></td>
        <td class="num ${r.type === 'income' ? 'in' : ''}">${signed(r.amount, r.type)}</td></tr>`)}</tbody></table>
    <p class="error" role="alert" hidden style="margin-top:14px"></p>
    <div class="buttons"><button type="button" class="btn" data-close>Hủy</button><button type="button" class="btn main" id="import-save"></button></div>`, true);
  const button = dialog.querySelector('#import-save'), boxes = [...dialog.querySelectorAll('[data-row]')];
  const count = () => { const n = boxes.filter(b => b.checked).length; button.textContent = `Lưu ${n} giao dịch`; button.disabled = !n; };
  boxes.forEach(b => { b.onchange = count; });
  count();
  button.onclick = async () => {
    const walletId = dialog.querySelector('#import-wallet').value, error = dialog.querySelector('.error');
    const chosen = boxes.filter(b => b.checked).map(b => {
      const r = rows[b.dataset.row];
      return { type: r.type, amount: r.amount, description: r.description, date: r.date, walletId, category: dialog.querySelector(`[data-category="${b.dataset.row}"]`).value };
    });
    button.disabled = true;
    try {
      store.month = chosen.map(t => t.date).sort().at(-1).slice(0, 7);
      await save('POST', '/transactions/bulk', { transactions: chosen }, `Đã nhập ${chosen.length} giao dịch.`);
    } catch (e) { error.textContent = e.message; error.hidden = false; button.disabled = false; }
  };
}
