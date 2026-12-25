/* Các form thêm/sửa dùng ở nhiều trang. Lưu xong đều tải lại số liệu từ máy chủ. */
import { api } from './api.js';
import { store, KINDS, categoriesOf, catName, catIcon, walletName, expenseCategories, pastEntries, fold } from './store.js';
import { formDialog, confirmDialog, closeDialog, toast, tiles } from './ui.js';
import { html, money, day, monthName, groupTyped } from './format.js';
import { refresh } from './main.js';

const TYPES = [['expense', 'Chi'], ['income', 'Thu']];
const categoryOptions = type => categoriesOf(type).map(c => [c, catName(c)]);
const walletOptions = () => store.state.wallets.map(w => [w.id, w.name]);
const lastWallet = () => store.state.transactions.find(t => !t.recurringId)?.walletId || store.state.wallets[0].id;

export async function save(method, path, body, message, action) {
  const result = await api(method, path, body);
  closeDialog();
  await refresh();
  if (message) toast(message, action);
  return result;
}

/* Đổi Chi/Thu thì đổi luôn danh sách danh mục. */
function linkCategories(form) {
  form.addEventListener('change', event => {
    if (event.target.name !== 'type') return;
    const select = form.querySelector('select[name=category]'), box = form.querySelector('[data-tiles=category]');
    if (select) select.innerHTML = html`${categoryOptions(event.target.value).map(([v, l]) => html`<option value="${v}">${l}</option>`)}`;
    if (box) box.innerHTML = html`${tiles('category', categoryTiles(event.target.value), categoriesOf(event.target.value)[0])}`;
  });
}

const minimum = v => { if (v < 1000) throw new Error('Số tiền tối thiểu 1.000 ₫.'); };
const categoryTiles = type => categoriesOf(type).map(c => [c, catName(c), catIcon(c)]);

/* Chỉ cần số tiền. Danh mục tự đoán theo mô tả; ngày và ví có sẵn giá trị thường dùng, bấm "Đổi" khi cần. */
export function transactionForm(t = {}) {
  const type = t.type || 'expense', walletId = t.walletId || lastWallet(), date = t.date || store.state.today;
  const past = pastEntries();
  const form = formDialog({
    title: t.id ? 'Sửa giao dịch' : 'Ghi giao dịch',
    intro: t.id && t.recurringId ? 'Khoản này do lịch định kỳ tự ghi. Sửa ở đây chỉ đổi riêng lần này.' : '',
    fields: [
      { name: 'type', type: 'switch', label: 'Loại', options: TYPES, value: type },
      { name: 'amount', type: 'money', label: 'Số tiền', value: t.amount, keys: true },
      { name: 'description', label: 'Mô tả (có thể bỏ trống)', value: t.description, optional: true, list: past.slice(0, 40).map(p => p.description) },
      { name: 'category', type: 'tiles', label: 'Danh mục', options: categoryTiles(type), value: t.category },
      { more: `${date === store.state.today ? 'Hôm nay' : day(date)}, ${walletName(walletId)}`, open: Boolean(t.id), fields: [[
        { name: 'date', type: 'date', label: 'Ngày', value: date },
        { name: 'walletId', type: 'select', label: 'Ví', options: walletOptions(), value: walletId }]] },
    ],
    submit: async v => {
      minimum(v.amount);
      v.description = v.description.trim() || catName(v.category);
      store.month = v.date.slice(0, 7);
      await save(t.id ? 'PUT' : 'POST', '/transactions' + (t.id ? '/' + t.id : ''), v, t.id ? 'Đã sửa giao dịch.' : 'Đã ghi giao dịch.');
    },
    remove: t.id && { run: () => removeTransaction(t) },
  });
  linkCategories(form);
  if (!t.id) suggest(form, past);
}

/* Gõ mô tả xong thì chọn sẵn danh mục, trừ khi người dùng đã tự chọn.
   Mô tả đã từng ghi và ô tiền còn trống thì điền luôn số tiền lần trước (giống QuickFill của GnuCash). */
function suggest(form, past) {
  const { description, amount } = form.elements;
  let timer, chosen = false, filled = '';
  form.addEventListener('change', e => { if (e.target.name === 'category') chosen = true; if (e.target.name === 'type') chosen = false; });
  description.addEventListener('input', () => {
    clearTimeout(timer);
    const text = description.value.trim();
    const match = past.find(p => p.type === form.elements.type.value && fold(p.description) === fold(text));
    if (amount.value === filled) { amount.value = match ? groupTyped(String(match.amount)) : ''; filled = amount.value; }
    timer = setTimeout(async () => {
      if (chosen || !text) return;
      const guess = await api('GET', '/quick-entry?text=' + encodeURIComponent(text)).catch(() => null);
      if (guess && !chosen && guess.source !== 'default' && guess.type === form.elements.type.value && text === description.value.trim()) form.elements.category.value = guess.category;
    }, 300);
  });
}

async function removeTransaction(t) {
  await save('DELETE', '/transactions/' + t.id, undefined, `Đã xóa “${t.description}”.`, {
    label: 'Hoàn tác',
    run: () => save('POST', '/transactions', { type: t.type, category: t.category, amount: t.amount, description: t.description, date: t.date, walletId: t.walletId }, 'Đã khôi phục giao dịch.').catch(e => toast(e.message)),
  });
}

const undoEntry = id => ({ label: 'Hoàn tác', run: () => save('DELETE', '/transactions/' + id, undefined, 'Đã hoàn tác.').catch(e => toast(e.message)) });

/* Ghi lại một khoản hay dùng bằng một lần bấm. */
export async function repeatEntry(key) {
  const p = pastEntries().find(x => x.key === key);
  if (!p) return;
  store.month = store.state.today.slice(0, 7);
  const walletId = store.state.wallets.some(w => w.id === p.walletId) ? p.walletId : lastWallet();
  const { id } = await save('POST', '/transactions', { type: p.type, category: p.category, amount: p.amount, description: p.description, date: store.state.today, walletId });
  toast(`Đã ghi ${p.description}, ${money(p.amount)}.`, undoEntry(id));
}

/* Ghi nhanh: đủ số tiền thì lưu ngay và cho hoàn tác, thiếu thì mở form điền sẵn. */
export async function quickEntry(text) {
  const { source, ...guess } = await api('GET', '/quick-entry?text=' + encodeURIComponent(text));
  const t = { ...guess, walletId: lastWallet() };
  if (!t.amount || t.amount < 1000 || !t.description) { transactionForm(t); return false; }
  store.month = t.date.slice(0, 7);
  const { id } = await save('POST', '/transactions', t);
  const done = `Đã ghi ${t.type === 'income' ? 'thu' : 'chi'} ${money(t.amount)} vào ${catName(t.category)}`;
  const edit = () => transactionForm({ ...t, id });
  if (source === 'default') toast(`${done} vì chưa đoán được danh mục.`, { label: 'Chọn danh mục', run: edit });
  else toast(`${done}.`, { label: 'Sửa', run: edit });
  return true;
}

export function transferForm() {
  const wallets = walletOptions();
  if (wallets.length < 2) { toast('Cần có ít nhất hai ví để chuyển tiền.'); return; }
  formDialog({
    title: 'Chuyển tiền giữa các ví', intro: 'Rút tiền mặt, nạp ví điện tử… Khoản này không tính là thu hay chi.',
    fields: [
      [{ name: 'fromWallet', type: 'select', label: 'Từ ví', options: wallets, value: wallets.find(([id]) => id !== wallets[0][0])[0] },
       { name: 'toWallet', type: 'select', label: 'Đến ví', options: wallets, value: wallets[0][0] }],
      { name: 'amount', type: 'money', label: 'Số tiền (₫)' },
      [{ name: 'date', type: 'date', label: 'Ngày', value: store.state.today }, { name: 'note', label: 'Ghi chú', optional: true }],
    ],
    submit: v => { minimum(v.amount); return save('POST', '/transfers', v, 'Đã chuyển tiền.'); },
  });
}

export function removeTransfer(id) {
  confirmDialog('Xóa lần chuyển tiền?', 'Số dư hai ví sẽ trở lại như trước khi chuyển.', 'Xóa', () => save('DELETE', '/transfers/' + id, undefined, 'Đã xóa lần chuyển tiền.'));
}

export function walletForm(w = {}) {
  formDialog({
    title: w.id ? 'Sửa ví' : 'Thêm ví',
    fields: [
      { name: 'name', label: 'Tên ví', value: w.name, max: 35 },
      { name: 'kind', type: 'select', label: 'Loại', options: Object.entries(KINDS), value: w.kind },
      { name: 'opening', type: 'money', label: 'Số dư ban đầu (₫)', value: w.opening ?? 0, negative: true, hint: 'Số tiền có trong ví trước giao dịch đầu tiên bạn ghi.' },
    ],
    submit: v => save(w.id ? 'PUT' : 'POST', '/wallets' + (w.id ? '/' + w.id : ''), v, 'Đã lưu ví.'),
    remove: w.id && { label: 'Xóa ví', run: () => save('DELETE', '/wallets/' + w.id, undefined, 'Đã xóa ví.') },
  });
}

export function budgetForm(category) {
  const month = store.month, current = store.summary.budgetCategories;
  const existing = current.find(b => b.category === category);
  const missing = expenseCategories().filter(c => !current.some(b => b.category === c));
  const form = formDialog({
    title: existing ? `Sửa hạn mức ${catName(category)}` : 'Đặt hạn mức',
    intro: `Chỉ áp dụng cho ${monthName(month).toLowerCase()}. Các tháng đã có hạn mức không thay đổi.`,
    fields: [
      ...(category ? [] : [{ name: 'category', type: 'select', label: 'Danh mục', options: [...missing.map(c => [c, catName(c)]), ['new', 'Tạo danh mục mới…']] },
        { name: 'name', label: 'Tên danh mục mới', max: 35, optional: true }]),
      { name: 'amount', type: 'money', label: 'Hạn mức tháng (₫)', value: existing?.limit },
    ],
    submit: async v => {
      minimum(v.amount);
      let id = category || v.category;
      if (id === 'new') id = (await api('POST', '/categories', { name: v.name, icon: 'card' })).id;
      await save('PUT', `/budgets/${month}/${id}`, { amount: v.amount }, 'Đã lưu hạn mức.');
    },
  });
  if (category) return;
  const nameField = form.elements.name.closest('.field'), select = form.elements.category;
  const toggle = () => { nameField.hidden = select.value !== 'new'; form.elements.name.required = !nameField.hidden; };
  select.addEventListener('change', toggle);
  toggle();
}

export function removeBudget(category) {
  confirmDialog(`Xóa hạn mức ${catName(category)}?`, `Chỉ xóa hạn mức của ${monthName(store.month).toLowerCase()}. Giao dịch và các tháng khác giữ nguyên.`, 'Xóa hạn mức',
    () => save('DELETE', `/budgets/${store.month}/${category}`, undefined, 'Đã xóa hạn mức.'));
}

const ICON_CHOICES = [['travel', 'Du lịch'], ['pet', 'Thú cưng'], ['health', 'Sức khỏe'], ['gift', 'Quà tặng'], ['coffee', 'Cà phê'],
  ['sport', 'Thể thao'], ['clothes', 'Quần áo'], ['phone', 'Điện thoại'], ['baby', 'Trẻ em'], ['card', 'Thẻ, phí']];

export function categoryForm(c = {}) {
  formDialog({
    title: c.id ? 'Sửa danh mục' : 'Thêm danh mục chi',
    fields: [{ name: 'name', label: 'Tên danh mục', value: c.name, max: 35 }, { name: 'icon', type: 'select', label: 'Biểu tượng', options: ICON_CHOICES, value: c.icon }],
    submit: v => save(c.id ? 'PUT' : 'POST', '/categories' + (c.id ? '/' + c.id : ''), v, 'Đã lưu danh mục.'),
    remove: c.id && { label: 'Xóa danh mục', run: () => save('DELETE', '/categories/' + c.id, undefined, 'Đã xóa danh mục.') },
  });
}

export function recurringForm(r = {}) {
  const type = r.type || 'expense';
  const form = formDialog({
    title: r.id ? 'Sửa khoản định kỳ' : 'Thêm khoản định kỳ',
    intro: r.id ? 'Thay đổi chỉ áp dụng cho các lần ghi sau.' : '',
    fields: [
      { name: 'type', type: 'switch', label: 'Loại', options: TYPES, value: type },
      { name: 'description', label: 'Mô tả', value: r.description },
      { name: 'amount', type: 'money', label: 'Số tiền (₫)', value: r.amount },
      [{ name: 'category', type: 'select', label: 'Danh mục', options: categoryOptions(type), value: r.category },
       { name: 'walletId', type: 'select', label: 'Ví', options: walletOptions(), value: r.walletId || lastWallet() }],
      [{ name: 'frequency', type: 'select', label: 'Lặp lại', options: [['monthly', 'Mỗi tháng'], ['weekly', 'Mỗi tuần']], value: r.frequency },
       { name: 'nextDate', type: 'date', label: r.id ? 'Lần tới' : 'Bắt đầu từ', value: r.nextDate || store.state.today }],
    ],
    submit: v => { minimum(v.amount); return save(r.id ? 'PUT' : 'POST', '/recurring' + (r.id ? '/' + r.id : ''), v, 'Đã lưu khoản định kỳ.'); },
    remove: r.id && { label: 'Xóa lịch', run: () => save('DELETE', '/recurring/' + r.id, undefined, 'Đã xóa lịch. Các giao dịch đã ghi vẫn còn.') },
  });
  linkCategories(form);
}
