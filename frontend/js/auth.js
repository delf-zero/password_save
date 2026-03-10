const API_BASE = window.location.origin + '/api';

class AuthService {
  constructor() {
    this.isAuthenticated = false;
  }

  async checkSetup() {
    try {
      const r = await fetch(API_BASE + '/auth/check-setup', { credentials: 'include' });
      const d = await r.json();
      return d.is_first_setup === true;
    } catch (e) {
      return true;
    }
  }

  async login(password) {
    try {
      const r = await fetch(API_BASE + '/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password }),
        credentials: 'include',
      });
      const d = await r.json().catch(() => ({}));
      if (r.ok) {
        this.isAuthenticated = true;
        return { success: true };
      }
      if (r.status === 423) {
        return { success: false, error: '账户已锁定', locked_seconds_remaining: d.locked_seconds_remaining };
      }
      if (r.status === 400 && d.is_first_setup) {
        return { success: false, error: d.error || '请先完成首次设置', is_first_setup: true };
      }
      return {
        success: false,
        error: d.error || '密码错误',
        remaining_attempts: d.remaining_attempts,
        locked_seconds_remaining: d.locked_seconds_remaining || 0,
        is_locked: d.is_locked,
      };
    } catch (e) {
      return { success: false, error: '网络错误' };
    }
  }

  async setup(password, useMasterPassword = true) {
    try {
      const r = await fetch(API_BASE + '/auth/setup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password, use_master_password: useMasterPassword }),
        credentials: 'include',
      });
      const d = await r.json();
      if (r.ok) {
        this.isAuthenticated = true;
        return { success: true };
      }
      return { success: false, error: d.error || '设置失败' };
    } catch (e) {
      return { success: false, error: '网络错误' };
    }
  }

  async changePassword(oldPassword, newPassword) {
    try {
      const r = await fetch(API_BASE + '/auth/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ old_password: oldPassword, new_password: newPassword }),
        credentials: 'include',
      });
      const d = await r.json();
      return r.ok ? { success: true } : { success: false, error: d.error };
    } catch (e) {
      return { success: false, error: '网络错误' };
    }
  }

  checkAuthStatus() {
    return this.isAuthenticated;
  }

  clearAuth() {
    this.isAuthenticated = false;
    fetch(API_BASE + '/auth/logout', { method: 'POST', credentials: 'include' }).catch(() => {});
  }
}

const authService = new AuthService();
