import { api } from './api.js';

export const BUILTIN = {
  food: 'Ăn uống', housing: 'Nhà ở', transport: 'Đi lại', shopping: 'Mua sắm', entertainment: 'Giải trí',
  education: 'Học tập', other: 'Khác', salary: 'Lương', parttime: 'Làm thêm', other_income: 'Thu nhập khác',
};
export const INCOME = ['salary', 'parttime', 'other_income'];
export const KINDS = { cash: 'Tiền mặt', bank: 'Ngân hàng', ewallet: 'Ví điện tử' };

/* state: dữ liệu từ /api/state. summary: số liệu của tháng đang xem từ /api/summary. Cả hai chỉ nằm trong RAM. */
export const store = { state: null, summary: null, month: null };

export const expenseCategories = () => [...Object.keys(BUILTIN).filter(c => !INCOME.includes(c)), ...store.state.categories.map(c => c.id)];
export const categoriesOf = type => type === 'income' ? INCOME : expenseCategories();
const custom = id => store.state.categories.find(c => c.id === id);
export const catName = id => BUILTIN[id] || custom(id)?.name || 'Khác';
export const catIcon = id => BUILTIN[id] ? id : custom(id)?.icon || 'other';
export const walletName = id => store.state.wallets.find(w => w.id === id)?.name || 'Ví đã xóa';

export const fold = s => s.toLowerCase().replace(/đ/g, 'd').normalize('NFD').replace(/\p{M}/gu, '').replace(/\s+/g, ' ').trim();

/* Các khoản tự ghi trước đây, gộp theo loại + mô tả, mới nhất đứng trước. Số tiền, danh mục, ví lấy theo lần gần nhất. */
export function pastEntries() {
  const groups = new Map(), since = new Date(Date.parse(store.state.today) - 90 * 864e5).toISOString().slice(0, 10);
  for (const t of store.state.transactions) {          // đã xếp từ mới tới cũ
    if (t.recurringId || t.date > store.state.today) continue;
    const key = `${t.type}|${fold(t.description)}`;
    const group = groups.get(key) || groups.set(key, { key, type: t.type, description: t.description, amount: t.amount, category: t.category, walletId: t.walletId, count: 0 }).get(key);
    if (t.date >= since) group.count += 1;
  }
  return [...groups.values()];
}
export const frequentEntries = () => pastEntries().filter(p => p.type === 'expense' && p.count >= 3).sort((a, b) => b.count - a.count).slice(0, 4);

export async function loadSummary() {
  const month = store.month;
  const summary = await api('GET', `/summary?month=${month}`);
  if (month === store.month) store.summary = summary;   // bỏ kết quả cũ nếu người dùng đã chuyển tháng
}

export async function loadAll() {
  store.state = await api('GET', '/state');
  store.month ||= store.state.today.slice(0, 7);
  await loadSummary();
}
