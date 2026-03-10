// API_BASE 由 auth.js 定义
let passwords = [];
let lastActivity = Date.now();
const AUTO_LOCK_MINUTES = 5;

async function checkAndLoad() {
  try {
    const r = await fetch(API_BASE + '/password/list', { credentials: 'include' });
    if (r.status === 401) {
      window.location.href = '/login.html';
      return;
    }
    passwords = await r.json();
    document.getElementById('app').classList.remove('hidden');
    document.getElementById('login-redirect').classList.add('hidden');
    renderList();
    startAutoLock();
    bindEvents();
  } catch (e) {
    window.location.href = '/login.html';
  }
}

function startAutoLock() {
  const updateActivity = () => { lastActivity = Date.now(); };
  document.addEventListener('click', updateActivity);
  document.addEventListener('keydown', updateActivity);
  setInterval(() => {
    if (Date.now() - lastActivity >= AUTO_LOCK_MINUTES * 60 * 1000) {
      authService.clearAuth();
      window.location.href = '/login.html';
    }
  }, 60000);
}

function bindEvents() {
  document.getElementById('logout-btn').onclick = () => {
    authService.clearAuth();
    fetch(API_BASE + '/auth/logout', { method: 'POST', credentials: 'include' }).then(() => {
      window.location.href = '/login.html';
    });
  };
  document.getElementById('add-btn').onclick = () => showAddModal();
  document.getElementById('export-btn').onclick = () => showExportModal();
  document.getElementById('import-btn').onclick = () => showImportModal();
  document.getElementById('settings-btn').onclick = () => showSettingsModal();
  document.querySelector('.close-btn').onclick = closeModal;
  document.getElementById('modal').onclick = (e) => { if (e.target.id === 'modal') closeModal(); };
}

function formatDate(s) {
  if (!s) return '--';
  try {
    const d = new Date(s);
    return isNaN(d.getTime()) ? s : d.toLocaleString('zh-CN');
  } catch (e) { return s; }
}

function renderList() {
  const container = document.getElementById('password-list');
  container.innerHTML = '';
  if (passwords.length === 0) {
    container.innerHTML = '<p style="padding:20px;color:#666;">暂无密码记录</p>';
  } else {
    const tpl = document.getElementById('password-item-template');
    passwords.forEach((pwd, index) => {
      const node = tpl.content.cloneNode(true);
      node.querySelector('.username').textContent = pwd.username;
      node.querySelector('.remark').textContent = pwd.remark || '无备注';
      node.querySelector('.password-display').textContent = '********';
      node.querySelector('.created-at').textContent = formatDate(pwd.created_at);
      const itemEl = node.querySelector('.password-item');
      itemEl.querySelector('.view-password-btn').onclick = (e) => {
        e.stopPropagation();
        const disp = itemEl.querySelector('.password-display');
        const btn = itemEl.querySelector('.view-password-btn');
        if (btn.textContent === '查看') {
          disp.textContent = pwd.password;
          btn.textContent = '隐藏';
        } else {
          disp.textContent = '********';
          btn.textContent = '查看';
        }
      };
      itemEl.querySelector('.edit-btn').onclick = (e) => { e.stopPropagation(); showEditModal(index); };
      itemEl.querySelector('.delete-btn').onclick = (e) => { e.stopPropagation(); deleteEntry(index); };
      itemEl.ondblclick = () => showEditModal(index);
      container.appendChild(node);
    });
  }
  document.getElementById('status-count').textContent = '共 ' + passwords.length + ' 条';
  document.getElementById('status-updated').textContent = '最后更新：' + (passwords.length ? formatDate(passwords[passwords.length - 1].created_at) : '--');
}

function closeModal() {
  document.getElementById('modal').classList.remove('show');
}

function showAddModal() {
  document.getElementById('modal-body').innerHTML = `
    <h3>添加密码</h3>
    <div class="form-group"><label>账号</label><input type="text" id="m-username" required></div>
    <div class="form-group"><label>密码</label><input type="password" id="m-password" required></div>
    <div class="form-group"><label>备注</label><input type="text" id="m-remark"></div>
    <button class="primary-btn" id="m-submit">保存</button>
  `;
  document.getElementById('modal').classList.add('show');
  document.getElementById('m-submit').onclick = async () => {
    const username = document.getElementById('m-username').value.trim();
    const password = document.getElementById('m-password').value;
    const remark = document.getElementById('m-remark').value.trim();
    if (!username || !password) { alert('账号和密码必填'); return; }
    const r = await fetch(API_BASE + '/password/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ username, password, remark }),
    });
    const d = await r.json();
    if (r.ok) { closeModal(); await refreshList(); } else { alert(d.error || '添加失败'); }
  };
}

function showEditModal(index) {
  const p = passwords[index];
  document.getElementById('modal-body').innerHTML = `
    <h3>编辑</h3>
    <div class="form-group"><label>账号</label><input type="text" id="m-username" value="${(p.username || '').replace(/"/g, '&quot;')}"></div>
    <div class="form-group"><label>密码</label><input type="password" id="m-password" value="${(p.password || '').replace(/"/g, '&quot;')}"></div>
    <div class="form-group"><label>备注</label><input type="text" id="m-remark" value="${(p.remark || '').replace(/"/g, '&quot;')}"></div>
    <div class="form-group"><label>创建时间</label><span>${formatDate(p.created_at)}</span></div>
    <button class="primary-btn" id="m-submit">保存</button>
  `;
  document.getElementById('modal').classList.add('show');
  document.getElementById('m-submit').onclick = async () => {
    const username = document.getElementById('m-username').value.trim();
    const password = document.getElementById('m-password').value;
    const remark = document.getElementById('m-remark').value.trim();
    if (!username || !password) { alert('账号和密码必填'); return; }
    const r = await fetch(API_BASE + '/password/update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ index, username, password, remark }),
    });
    const d = await r.json();
    if (r.ok) { closeModal(); await refreshList(); } else { alert(d.error || '更新失败'); }
  };
}

async function deleteEntry(index) {
  if (!confirm('确定删除该条？')) return;
  const r = await fetch(API_BASE + '/password/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ index }),
  });
  if (r.ok) await refreshList();
  else { const d = await r.json(); alert(d.error || '删除失败'); }
}

async function refreshList() {
  const r = await fetch(API_BASE + '/password/list', { credentials: 'include' });
  if (r.status === 401) { window.location.href = '/login.html'; return; }
  passwords = await r.json();
  renderList();
}

function showExportModal() {
  document.getElementById('modal-body').innerHTML = `
    <h3>导出</h3>
    <p>选择格式后点击下载。</p>
    <button class="primary-btn" id="export-plain">导出明文 (.txt)</button>
    <button class="primary-btn" id="export-enc" style="margin-top:8px;">导出密文 (.enc)</button>
  `;
  document.getElementById('modal').classList.add('show');
  document.getElementById('export-plain').onclick = () => {
    window.location.href = API_BASE + '/export/plain';
    closeModal();
  };
  document.getElementById('export-enc').onclick = () => {
    window.location.href = API_BASE + '/export/encrypted';
    closeModal();
  };
}

function showImportModal() {
  document.getElementById('modal-body').innerHTML = `
    <h3>导入</h3>
    <div class="drop-zone" id="drop-zone">将文件拖放到此处，或点击选择文件</div>
    <input type="file" id="import-file" accept=".txt,.enc" style="display:none">
    <p style="margin-top:8px;"><label><input type="radio" name="import-format" value="plain" checked> 明文 .txt</label>
    <label><input type="radio" name="import-format" value="encrypted"> 密文 .enc</label></p>
    <div id="import-result" class="login-status"></div>
  `;
  document.getElementById('modal').classList.add('show');
  const dropZone = document.getElementById('drop-zone');
  const fileInput = document.getElementById('import-file');
  dropZone.onclick = () => fileInput.click();
  dropZone.ondragover = (e) => { e.preventDefault(); dropZone.classList.add('dragover'); };
  dropZone.ondragleave = () => dropZone.classList.remove('dragover');
  dropZone.ondrop = (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) doImport(e.dataTransfer.files[0]);
  };
  fileInput.onchange = () => { if (fileInput.files.length) doImport(fileInput.files[0]); };

  async function doImport(file) {
    const format = document.querySelector('input[name="import-format"]:checked').value;
    const resultEl = document.getElementById('import-result');
    resultEl.textContent = '导入中...';
    const form = new FormData();
    form.append('file', file);
    const url = format === 'plain' ? API_BASE + '/import/plain' : API_BASE + '/import/encrypted';
    try {
      const r = await fetch(url, { method: 'POST', credentials: 'include', body: form });
      const d = await r.json();
      if (r.ok) {
        resultEl.textContent = '导入成功' + (d.imported != null ? '，新增 ' + d.imported + ' 条' : '');
        refreshList();
      } else {
        resultEl.textContent = d.error || '导入失败';
      }
    } catch (e) {
      resultEl.textContent = '网络错误';
    }
  }
}

function showSettingsModal() {
  document.getElementById('modal-body').innerHTML = `
    <h3>设置 - 修改密码</h3>
    <div class="form-group"><label>原密码</label><input type="password" id="set-old"></div>
    <div class="form-group"><label>新密码</label><input type="password" id="set-new"></div>
    <div class="form-group"><label>确认新密码</label><input type="password" id="set-confirm"></div>
    <p style="font-size:12px;color:#666;">至少 8 位</p>
    <div id="settings-msg" class="error-message"></div>
    <button class="primary-btn" id="set-submit">保存</button>
  `;
  document.getElementById('modal').classList.add('show');
  document.getElementById('set-submit').onclick = async () => {
    const oldP = document.getElementById('set-old').value;
    const newP = document.getElementById('set-new').value;
    const conf = document.getElementById('set-confirm').value;
    const msgEl = document.getElementById('settings-msg');
    msgEl.textContent = '';
    if (newP.length < 8) { msgEl.textContent = '新密码至少 8 位'; return; }
    if (newP !== conf) { msgEl.textContent = '两次新密码不一致'; return; }
    const result = await authService.changePassword(oldP, newP);
    if (result.success) { msgEl.textContent = '修改成功'; msgEl.style.color = 'green'; }
    else msgEl.textContent = result.error || '修改失败';
  };
}

checkAndLoad();
