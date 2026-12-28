import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, Lock, LogOut, Palette, User } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { useAuth } from '../hooks/useAuth';
import { ThemePreference, useTheme } from '../hooks/useTheme';
import { NotificationItem } from '../types';
import { AlertBanner, PageHeader } from '../components/ui';

export const ProfileSettingsPage: React.FC = () => {
  const { profile, refreshProfile, logout } = useAuth();
  const navigate = useNavigate();
  const { preference, setPreference } = useTheme();
  const [fullName, setFullName] = useState(profile?.full_name || '');
  const [language, setLanguage] = useState(profile?.preferred_language || 'English');
  const [dailyMins, setDailyMins] = useState(profile?.daily_study_minutes || 60);
  const [skillLevel, setSkillLevel] = useState(profile?.skill_level || 'Beginner');
  const [consent, setConsent] = useState(profile?.consent_ml_training || false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (profile) {
      setFullName(profile.full_name);
      setLanguage(profile.preferred_language);
      setDailyMins(profile.daily_study_minutes);
      setSkillLevel(profile.skill_level);
      setConsent(profile.consent_ml_training);
    }
    apiClient.get<NotificationItem[]>('/notifications').then((r) => setNotifications(r.data)).catch(() => {});
  }, [profile]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    try {
      await apiClient.put('/profile', {
        full_name: fullName,
        preferred_language: language,
        daily_study_minutes: Number(dailyMins),
        skill_level: skillLevel,
        consent_ml_training: consent,
      });
      await refreshProfile();
      setMsg('Profile preferences updated successfully.');
    } catch (error) {
      setErr(extractApiError(error, 'Failed to update profile.'));
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    try {
      await apiClient.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setMsg('Password updated successfully.');
    } catch (error) {
      setErr(extractApiError(error, 'Could not change password.'));
    }
  };

  return (
    <div>
      <PageHeader title="Profile & Settings" subtitle="Manage your learning preferences, password, privacy consent, and alerts." />
      {msg && <div className="mb-4"><AlertBanner type="success" message={msg} /></div>}
      {err && <div className="mb-4"><AlertBanner type="error" message={err} /></div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <form onSubmit={handleSaveProfile} className="card p-6 space-y-4">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <User className="h-4 w-4 text-brand-600" /> Personal Preferences
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Full Name</label>
                <input className="input-field" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Preferred Language</label>
                <select className="input-field" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  <option value="English">English</option>
                  <option value="Telugu">Telugu</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Skill Level</label>
                <select className="input-field" value={skillLevel} onChange={(e) => setSkillLevel(e.target.value as 'Beginner' | 'Intermediate' | 'Advanced')}>
                  <option value="Beginner">Beginner</option>
                  <option value="Intermediate">Intermediate</option>
                  <option value="Advanced">Advanced</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Daily Study Minutes</label>
                <input type="number" min={15} max={720} className="input-field" value={dailyMins} onChange={(e) => setDailyMins(Number(e.target.value))} />
              </div>
            </div>
            <label className="flex items-start gap-2.5 text-sm text-slate-700 pt-2">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1 rounded" />
              <span>Allow anonymized quiz and interaction logs to be used to improve adaptive ML models (optional).</span>
            </label>
            <button type="submit" className="btn-primary">Save Preferences</button>
          </form>

          <div className="card p-6 space-y-3">
            <h2 className="font-semibold flex items-center gap-2">
              <Palette className="h-4 w-4 text-[#6554D9] dark:text-[#A78BFA]" /> Appearance (Bento Theme)
            </h2>
            <p className="text-xs text-[#626575] dark:text-[#A8B4CA]">
              Choose Soft Colorful Bento (Light), Midnight Glass Bento (Dark), or follow your system preference.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              {(
                [
                  { value: 'system', label: 'System' },
                  { value: 'light', label: 'Light Bento' },
                  { value: 'dark', label: 'Midnight Glass' },
                ] as { value: ThemePreference; label: string }[]
              ).map((opt) => (
                <button
                  type="button"
                  key={opt.value}
                  onClick={() => setPreference(opt.value)}
                  className={`px-3 py-2.5 rounded-xl border text-xs font-semibold transition ${
                    preference === opt.value
                      ? 'border-[#6554D9] bg-[#EAE4FF] text-[#4C3BBF] dark:border-[#A78BFA] dark:bg-violet-500/20 dark:text-[#FAFAFA]'
                      : 'border-slate-200 hover:bg-slate-50 dark:border-white/10 dark:hover:bg-[#18181D]'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={handleChangePassword} className="card p-6 space-y-4">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <Lock className="h-4 w-4 text-brand-600" /> Change Password
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <input type="password" className="input-field" placeholder="Current password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required />
              <input type="password" className="input-field" placeholder="New password (min 8 chars)" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required minLength={8} />
            </div>
            <button type="submit" className="btn-secondary">Update Password</button>
          </form>

          <div className="card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <LogOut className="h-4 w-4 text-rose-500" /> Session
              </h2>
              <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1">
                Sign out of your account on this device.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                logout();
                navigate('/login');
              }}
              className="btn-danger"
            >
              <LogOut className="h-4 w-4" /> Sign Out
            </button>
          </div>
        </div>

        <div className="card p-5 h-fit">
          <h2 className="font-semibold text-sm text-slate-900 flex items-center gap-2 mb-3">
            <Bell className="h-4 w-4 text-brand-600" /> Recent Alerts ({notifications.length})
          </h2>
          {notifications.length === 0 ? (
            <p className="text-xs text-slate-500">No alerts right now.</p>
          ) : (
            <div className="space-y-3">
              {notifications.map((n) => (
                <div key={n.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                  <p className="font-semibold text-slate-800">{n.title}</p>
                  <p className="text-slate-600 mt-1">{n.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
