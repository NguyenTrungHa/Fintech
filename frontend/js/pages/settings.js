import { api } from '../api.js';
import { store, catIcon } from '../store.js';
import { html, icon } from '../format.js';
import { formDialog, confirmDialog, closeDialog, toast } from '../ui.js';
import { save } from '../forms.js';
import { download } from './transactions.js';

const EVENTS = { login: 'Đăng nhập', login_failed: 'Nhập sai mật khẩu', register: 'Tạo tài khoản', password_changed: 'Đổi mật khẩu' };

export function settings() {
  const { user, categories } = store.state;
  return html`<div class="settings"><div class="head" style="margin:0"><h1>Cài đặt</h1></div>
    <section><div><h2>Hồ sơ</h2></div><div><p>${user.fullName}<br><span class="soft">@${user.username}, ${user.email}</span></p><button type="button" class="link" data-action="rename">Đổi tên hiển thị</button></div></section>
    <section><div><h2>Danh mục tự tạo</h2><p class="soft"><small>Dùng được cho mọi tháng. 7 danh mục chi có sẵn không sửa được.</small></p></div><div>${categories.map(c => html`<div class="entry">${icon(catIcon(c.id))}<span>${c.name}</span><button type="button" class="link" data-action="edit-category" data-id="${c.id}">Sửa</button></div>`)}
      <button type="button" class="btn" data-action="add-category" style="margin-top:10px">Thêm danh mục</button></div></section>
    <section><div><h2>Bảo mật</h2><p class="soft"><small>Sai mật khẩu 5 lần sẽ bị khóa đăng nhập 15 phút.</small></p></div><div>
      ${user.isDemo ? html`<p class="soft">Tài khoản demo dùng chung nên không đổi được mật khẩu.</p>` : html`<button type="button" class="btn" data-action="password">Đổi mật khẩu</button>`}
      <h3 style="font-size:15px;font-weight:500;margin-top:16px">Hoạt động gần đây</h3><div id="security-log"><p class="soft">Đang tải…</p></div></div></section>
    <section><div><h2>Dữ liệu của bạn</h2><p class="soft"><small><a href="privacy.html" target="_blank">Thông báo xử lý dữ liệu</a></small></p></div><div style="display:flex;gap:8px;flex-wrap:wrap;align-items:flex-start">
      <button type="button" class="btn" data-action="export-account">${icon('download')}Tải toàn bộ dữ liệu (JSON)</button>
      ${user.isDemo ? html`<button type="button" class="btn danger" data-action="reset-demo">Khôi phục dữ liệu mẫu</button>` : html`<button type="button" class="btn danger" data-action="delete-account">Xóa tài khoản</button>`}</div></section></div>`;
}
settings.after = async () => {
  const box = document.querySelector('#security-log');
  try {
    const log = await api('GET', '/account/security-log');
    box.innerHTML = log.length ? html`${log.slice(0, 8).map(e => html`<div class="entry" style="grid-template-columns:1fr auto"><span class="${e.event === 'login_failed' ? 'bad' : ''}">${EVENTS[e.event] || e.event}<small>IP ${e.ip}</small></span><small>${e.at}</small></div>`)}` : html`<p class="soft">Chưa có hoạt động nào.</p>`;
  } catch (e) { box.textContent = e.message; }
};

export const settingsActions = {
  rename: () => formDialog({ title: 'Đổi tên hiển thị', fields: [{ name: 'fullName', label: 'Họ và tên', value: store.state.user.fullName, max: 70 }], submit: v => save('PATCH', '/account', v, 'Đã đổi tên.') }),
  password: () => formDialog({
    title: 'Đổi mật khẩu', intro: 'Các thiết bị khác đang đăng nhập sẽ bị đăng xuất.',
    fields: [{ name: 'current', type: 'password', label: 'Mật khẩu hiện tại', max: 128, autocomplete: 'current-password' }, { name: 'new', type: 'password', label: 'Mật khẩu mới', max: 128, hint: 'Từ 8 ký tự.', autocomplete: 'new-password' }, { name: 'again', type: 'password', label: 'Nhập lại mật khẩu mới', max: 128, autocomplete: 'new-password' }],
    submit: v => { if (v.new !== v.again) throw new Error('Hai lần nhập mật khẩu mới không giống nhau.'); return save('POST', '/account/password', { current: v.current, new: v.new }, 'Đã đổi mật khẩu.'); },
  }),
  'export-account': async () => { download('SmartSpend_du_lieu_ca_nhan.json', JSON.stringify(await api('GET', '/account/export'), null, 2), 'application/json'); toast('Đã tải dữ liệu.'); },
  'reset-demo': () => confirmDialog('Khôi phục dữ liệu mẫu?', 'Mọi thay đổi trong tài khoản demo sẽ bị thay bằng dữ liệu mẫu ban đầu.', 'Khôi phục', () => save('POST', '/demo/reset', undefined, 'Đã khôi phục dữ liệu mẫu.')),
  'delete-account': () => formDialog({
    title: 'Xóa tài khoản', intro: 'Toàn bộ ví, giao dịch, ngân sách và khoản định kỳ sẽ bị xóa và không lấy lại được. Nên tải dữ liệu về trước.',
    fields: [{ name: 'password', type: 'password', label: 'Nhập mật khẩu để xác nhận', max: 128, autocomplete: 'current-password' }], label: 'Xóa vĩnh viễn', danger: true,
    submit: async v => { await api('DELETE', '/account', v); closeDialog(); location.replace('auth.html'); },
  }),
};
