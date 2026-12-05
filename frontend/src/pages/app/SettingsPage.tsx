import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { api } from '@/services/api';
import { extractApiError } from '@/lib/format';
import { Alert, Badge, Button, Card, PageHeader } from '@/components/ui/Components';

export const SettingsPage: React.FC = () => {
  const { user, refreshUser, logout } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [company, setCompany] = useState(user?.company || '');
  const [profileMsg, setProfileMsg] = useState<string | null>(null);
  const [profileErr, setProfileErr] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [pwMsg, setPwMsg] = useState<string | null>(null);
  const [pwErr, setPwErr] = useState<string | null>(null);

  const [confirmDelete, setConfirmDelete] = useState(false);

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileMsg(null);
    setProfileErr(null);
    try {
      await api.patch('/auth/me', { full_name: fullName, phone, company });
      await refreshUser();
      setProfileMsg('Profile updated.');
    } catch (err) {
      setProfileErr(extractApiError(err));
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(null);
    setPwErr(null);
    try {
      await api.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setPwMsg('Password updated.');
    } catch (err) {
      setPwErr(extractApiError(err));
    }
  };

  const handleDeleteAccount = async () => {
    await api.delete('/auth/me');
    await logout();
    navigate('/');
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Account Settings" subtitle="Manage your profile, security credentials, and account status." />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold">Profile Details</h2>
            <Badge tone={user?.is_verified ? 'green' : 'amber'}>
              {user?.is_verified ? 'Email Verified' : 'Unverified'}
            </Badge>
          </div>
          {profileMsg && <Alert tone="success" className="mb-3">{profileMsg}</Alert>}
          {profileErr && <Alert tone="error" className="mb-3">{profileErr}</Alert>}
          <form onSubmit={handleProfileSave} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium">Email</label>
              <input disabled value={user?.email || ''} className="w-full rounded-lg border border-[#E2E8F0] bg-slate-50 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Full Name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} required className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Company</label>
              <input value={company} onChange={(e) => setCompany(e.target.value)} className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Phone</label>
              <input value={phone} onChange={(e) => setPhone(e.target.value)} className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm" />
            </div>
            <Button type="submit">Save Profile</Button>
          </form>
        </Card>

        <Card className="p-6">
          <h2 className="mb-4 text-base font-bold">Change Password</h2>
          {pwMsg && <Alert tone="success" className="mb-3">{pwMsg}</Alert>}
          {pwErr && <Alert tone="error" className="mb-3">{pwErr}</Alert>}
          <form onSubmit={handlePasswordChange} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium">Current Password</label>
              <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">New Password</label>
              <input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm" />
            </div>
            <Button type="submit">Update Password</Button>
          </form>
        </Card>
      </div>

      <Card className="border-red-200 p-6">
        <h2 className="text-base font-bold text-red-700">Danger Zone</h2>
        <p className="mt-1 text-sm text-[#64748B]">
          Permanently delete your account, saved properties, and estimation history.
        </p>
        {!confirmDelete ? (
          <Button variant="danger" size="sm" className="mt-4" onClick={() => setConfirmDelete(true)}>
            Delete My Account
          </Button>
        ) : (
          <div className="mt-4 flex items-center gap-3">
            <Button variant="danger" size="sm" onClick={handleDeleteAccount}>
              Confirm Permanent Deletion
            </Button>
            <Button variant="outline" size="sm" onClick={() => setConfirmDelete(false)}>
              Cancel
            </Button>
          </div>
        )}
      </Card>
    </div>
  );
};
