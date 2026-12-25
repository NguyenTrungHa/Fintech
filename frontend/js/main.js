/* Điểm bắt đầu: tải dữ liệu, chọn trang theo địa chỉ (#/...), nhận thao tác của người dùng. */
import { api } from './api.js';
import { store, loadAll, loadSummary } from './store.js';
import { html, icon, money, readAmount, monthName, shiftMonth } from './format.js';
import { toast, confirmDialog } from './ui.js';
import * as forms from './forms.js';
import { overview } from './pages/overview.js';
import { transactions, setFilter, clearFilter, exportCsv } from './pages/transactions.js';
import { importDialog } from './pages/import.js';
import { budgets } from './pages/budgets.js';
import { wallets } from './pages/wallets.js';
import { recurring } from './pages/recurring.js';
import { reports } from './pages/reports.js';
import { settings, settingsActions } from './pages/settings.js';

const PAGES = {
  '': [overview, 'Tổng quan', 'home'],
  'giao-dich': [transactions, 'Giao dịch', 'list'],
  'ngan-sach': [budgets, 'Ngân sách', 'budget'],
  'bao-cao': [reports, 'Báo cáo', 'report'],
  'vi': [wallets, 'Ví', 'wallet'],
  'dinh-ky': [recurring, 'Định kỳ', 'repeat'],
  'cai-dat': [settings, 'Cài đặt', 'gear'],
};
const $ = selector => document.querySelector(selector);
const current = () => { const key = location.hash.replace(/^#\/?/, ''); return PAGES[key] ? key : ''; };
const link = key => html`<a href="#/${key}" ${key === current() ? html`aria-current="page"` : ''}>${icon(PAGES[key][2])}${PAGES[key][1]}</a>`;

function render() {
  const { wallets: list, user } = store.state, [page, title] = PAGES[current()];
  document.title = `${title} – SmartSpend`;
  $('#nav').innerHTML = html`<div>${Object.keys(PAGES).slice(0, 4).map(link)}</div><div>${Object.keys(PAGES).slice(4).map(link)}</div>`;
  $('#tabs').innerHTML = html`${link('')}${link('giao-dich')}<button type="button" data-action="add-transaction">${icon('plus')}Ghi</button>${link('ngan-sach')}<button type="button" data-action="menu">${icon('menu')}Menu</button>`;
  $('#side-wallets').innerHTML = html`<ul>${list.map(w => html`<li><span class="soft">${w.name}</span><span class="${w.balance < 0 ? 'bad' : ''}">${money(w.balance)}</span></li>`)}</ul><p><span>Tổng</span><span>${money(list.reduce((a, w) => a + w.balance, 0))}</span></p>`;
  $('#side-user').innerHTML = html`<div><strong>${user.fullName}</strong><small>@${user.username}</small></div><button type="button" class="link" data-action="logout">Đăng xuất</button>`;
  $('#page').innerHTML = page();
  page.after?.();
}

export async function refresh() { await loadAll(); render(); }
async function goMonth(month) {
  if (month < '2000-01' || month > '2099-12') return;
  store.month = month;
  await loadSummary();
  render();
}
const find = (list, el) => store.state[list].find(x => x.id === el.dataset.id);

const actions = {
  month: el => goMonth(shiftMonth(store.month, Number(el.dataset.delta))),
  'this-month': () => goMonth(store.state.today.slice(0, 7)),
  reload: () => location.reload(),
  menu: () => document.body.classList.toggle('menu-open'),
  logout: async () => { await api('POST', '/auth/logout'); location.replace('auth.html'); },
  'add-transaction': () => forms.transactionForm(),
  'edit-transaction': el => forms.transactionForm(find('transactions', el)),
  filters: el => { const box = $('#filters'); box.hidden = !box.hidden; el.setAttribute('aria-expanded', String(!box.hidden)); },
  import: importDialog, csv: exportCsv, print: () => window.print(),
  'repeat-entry': el => forms.repeatEntry(el.dataset.id),
  transfer: forms.transferForm, 'remove-transfer': el => forms.removeTransfer(el.dataset.id),
  'add-wallet': () => forms.walletForm(), 'edit-wallet': el => forms.walletForm(find('wallets', el)),
  'add-budget': () => forms.budgetForm(), 'edit-budget': el => forms.budgetForm(el.dataset.id), 'remove-budget': el => forms.removeBudget(el.dataset.id),
  'copy-budget': el => {
    const copy = () => forms.save('POST', `/budgets/${store.month}/copy`, { source: el.dataset.month }, 'Đã chép hạn mức.');
    return el.dataset.empty ? copy() : confirmDialog('Thay hạn mức tháng này?', `Hạn mức ${monthName(store.month).toLowerCase()} sẽ được thay bằng hạn mức ${monthName(el.dataset.month).toLowerCase()}. Giao dịch không thay đổi.`, 'Thay hạn mức', copy);
  },
  'add-category': () => forms.categoryForm(), 'edit-category': el => forms.categoryForm(find('categories', el)),
  'add-recurring': () => forms.recurringForm(), 'edit-recurring': el => forms.recurringForm(find('recurring', el)),
  'toggle-recurring': el => { const r = find('recurring', el); return forms.save('PATCH', '/recurring/' + r.id, { active: !r.active }, r.active ? 'Đã tạm dừng.' : 'Đã bật lại.'); },
  ...settingsActions,
};

/* Phiên hết hạn thì về trang đăng nhập; lỗi khác hiện thông báo. */
function fail(error) {
  if (error.status === 401) location.replace('auth.html');
  else toast(error.message);
}

document.addEventListener('click', async event => {
  const el = event.target.closest('[data-action]');
  if (document.body.classList.contains('menu-open') && el?.dataset.action !== 'menu' && (!event.target.closest('#side') || event.target.closest('a'))) document.body.classList.remove('menu-open');
  if (!el) return;
  try { await actions[el.dataset.action](el); } catch (e) { fail(e); }
});
document.addEventListener('input', event => {
  if (event.target.dataset.filter) setFilter(event.target.dataset.filter, event.target.value);
});
document.addEventListener('submit', async event => {
  if (event.target.dataset.submit === 'setup') {
    event.preventDefault();
    const { monthly, cash, bank } = event.target.elements, error = event.target.querySelector('.error');
    try { await forms.save('POST', '/setup', { monthly: readAmount(monthly.value), cash: readAmount(cash.value), bank: readAmount(bank.value) }, 'Xong. Giờ hãy ghi khoản chi đầu tiên.'); }
    catch (e) { error.textContent = e.message; error.hidden = false; }
    return;
  }
  if (event.target.dataset.submit !== 'quick') return;
  event.preventDefault();
  const input = event.target.elements.text, button = event.target.querySelector('button');
  if (!input.value.trim()) { input.focus(); return; }
  button.disabled = true;
  try { if (await forms.quickEntry(input.value.trim())) $('.quick input')?.focus(); } catch (e) { fail(e); } finally { button.disabled = false; }
});
addEventListener('hashchange', () => { if (!store.state) return; clearFilter(); render(); scrollTo(0, 0); $('#page').focus({ preventScroll: true }); });
let width = innerWidth;
addEventListener('resize', () => { if (store.state && width !== innerWidth) { width = innerWidth; PAGES[current()][0].after && render(); } });
/* Quay lại tab sang ngày mới: cập nhật "hôm nay" và khoản định kỳ. */
addEventListener('focus', () => {
  const now = new Date(), iso = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  if (store.state && store.state.today < iso && !$('#dialog').open) { if (store.month === store.state.today.slice(0, 7)) store.month = null; refresh().catch(fail); }
});

refresh().then(() => { if (store.state.posted) toast(`Đã tự ghi ${store.state.posted} khoản định kỳ đến hạn.`); }, error => {
  if (error.status === 401) location.replace('auth.html');
  else $('#page').innerHTML = html`<p class="error">${error.message}</p><button type="button" class="btn" data-action="reload">Thử lại</button>`;
});
