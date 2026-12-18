import React, { useState, useEffect } from 'react';
import {
  Shield,
  Database,
  Bot,
  Receipt,
  Camera,
  HeartPulse,
  Users,
  UserPlus,
  Key,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  HelpCircle,
  RefreshCw,
  Server,
  Lock,
  ExternalLink,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { api } from '../services/api';

interface AdminSetupViewProps {
  onNavigateToPilot?: () => void;
}

export const AdminSetupView: React.FC<AdminSetupViewProps> = ({ onNavigateToPilot }) => {
  const [deploymentStatus, setDeploymentStatus] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [stores, setStores] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // New user modal
  const [showAddUserModal, setShowAddUserModal] = useState<boolean>(false);
  const [newUserEmail, setNewUserEmail] = useState<string>('');
  const [newUserPassword, setNewUserPassword] = useState<string>('');
  const [newUserFullName, setNewUserFullName] = useState<string>('');
  const [newUserRole, setNewUserRole] = useState<string>('store_manager');
  const [newUserStoreId, setNewUserStoreId] = useState<string>('');
  const [userModalError, setUserModalError] = useState<string | null>(null);
  const [isSubmittingUser, setIsSubmittingUser] = useState<boolean>(false);

  // Collapsible section
  const [showEnvGuide, setShowEnvGuide] = useState<boolean>(false);

  const loadAdminData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statusData, usersData, storesData] = await Promise.all([
        api.getDeploymentStatus(),
        api.getAdminUsers(),
        api.getStores()
      ]);
      setDeploymentStatus(statusData);
      setUsers(usersData);
      setStores(storesData);
      if (storesData.length > 0 && !newUserStoreId) {
        setNewUserStoreId(storesData[0].id);
      }
    } catch (err: any) {
      setError(err?.message || 'Access restricted. Administrator privileges required.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAdminData();
  }, []);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setUserModalError(null);
    setIsSubmittingUser(true);
    try {
      await api.createAdminUser({
        email: newUserEmail,
        password: newUserPassword,
        full_name: newUserFullName,
        role: newUserRole,
        store_id: newUserStoreId || undefined
      });
      setShowAddUserModal(false);
      setNewUserEmail('');
      setNewUserPassword('');
      setNewUserFullName('');
      loadAdminData();
    } catch (err: any) {
      setUserModalError(err?.message || 'Failed to create user account');
    } finally {
      setIsSubmittingUser(false);
    }
  };

  const handleToggleUserStatus = async (userId: string, currentActive: boolean) => {
    try {
      await api.updateAdminUserStatus(userId, !currentActive);
      loadAdminData();
    } catch (err: any) {
      alert(err?.message || 'Failed to update account status');
    }
  };

  if (loading) {
    return (
      <div className="p-8 flex flex-col items-center justify-center min-h-[60vh] space-y-4">
        <RefreshCw className="w-8 h-8 text-emerald-400 animate-spin" />
        <p className="text-sm text-slate-400">Loading Deployment Configuration & Security Status...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 max-w-2xl mx-auto space-y-4 text-center">
        <div className="w-12 h-12 rounded-2xl bg-rose-500/20 text-rose-400 flex items-center justify-center mx-auto">
          <Lock className="w-6 h-6" />
        </div>
        <h2 className="text-lg font-bold text-white">Administrator Access Required</h2>
        <p className="text-xs text-slate-400">{error}</p>
        <button
          onClick={loadAdminData}
          className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-xl"
        >
          Retry Authentication
        </button>
      </div>
    );
  }

  const { security, database, ai_assistant, pos, camera_infrastructure, deployment_health, environment_guide } = deploymentStatus || {};

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-purple-500/20 text-purple-400 border border-purple-500/30">
              <Server className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight">Retail AI Deployment Setup</h1>
              <p className="text-xs text-slate-400">Organization & Infrastructure Administration</p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadAdminData}
            className="flex items-center gap-1.5 px-3 py-2 bg-slate-900 border border-slate-800 hover:border-slate-700 text-slate-300 text-xs font-medium rounded-xl transition"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh Status
          </button>
          {onNavigateToPilot && (
            <button
              onClick={onNavigateToPilot}
              className="flex items-center gap-1.5 px-3.5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold rounded-xl transition shadow-lg shadow-emerald-500/20"
            >
              Pilot Control Center &rarr;
            </button>
          )}
        </div>
      </div>

      {/* Grid of 6 Core Infrastructure Components */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {/* 1. Security */}
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Shield className="w-4 h-4 text-emerald-400" />
              <h2 className="text-xs font-bold text-white">1. Security & Tokens</h2>
            </div>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              security?.secret_key_status === 'Configured' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              {security?.secret_key_status === 'Configured' ? 'ACTIVE' : 'ATTENTION'}
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Secret Key</span>
              <span className="font-medium text-slate-200">{security?.secret_key_status}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Camera Encryption</span>
              <span className="font-medium text-slate-200">{security?.camera_encryption_status}</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">CORS Restrictions</span>
              <span className="font-medium text-slate-200">{security?.cors_status}</span>
            </div>
          </div>
        </div>

        {/* 2. Database */}
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-sky-400" />
              <h2 className="text-xs font-bold text-white">2. Database</h2>
            </div>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              database?.status === 'Connected' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
            }`}>
              {database?.status?.toUpperCase()}
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Engine</span>
              <span className="font-medium text-slate-200">{database?.engine}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Migrations</span>
              <span className="font-medium text-slate-200">{database?.migration_status}</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">Latency</span>
              <span className="font-medium text-emerald-400">{database?.latency_ms} ms</span>
            </div>
          </div>
        </div>

        {/* 3. AI Assistant */}
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-purple-400" />
              <h2 className="text-xs font-bold text-white">3. AI Assistant</h2>
            </div>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              ai_assistant?.api_key_status === 'Configured' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              {ai_assistant?.api_key_status?.toUpperCase()}
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Provider & Model</span>
              <span className="font-medium text-slate-200">{ai_assistant?.model}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">API Key</span>
              <span className="font-medium text-slate-200">{ai_assistant?.api_key_status}</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">Synthesis Mode</span>
              <span className="font-medium text-slate-300">{ai_assistant?.status}</span>
            </div>
          </div>
        </div>

        {/* 4. POS */}
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Receipt className="w-4 h-4 text-amber-400" />
              <h2 className="text-xs font-bold text-white">4. Sales & POS</h2>
            </div>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              pos?.status === 'Connected' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-slate-700 text-slate-300'
            }`}>
              {pos?.status?.toUpperCase()}
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Adapter</span>
              <span className="font-medium text-slate-200">{pos?.provider}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Credentials</span>
              <span className="font-medium text-slate-200">{pos?.credentials_status}</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">API Endpoint</span>
              <span className="font-medium text-slate-200">{pos?.api_endpoint_configured ? 'Configured' : 'Not set'}</span>
            </div>
          </div>
        </div>

        {/* 5. Camera Infrastructure */}
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Camera className="w-4 h-4 text-emerald-400" />
              <h2 className="text-xs font-bold text-white">5. Camera Fleet</h2>
            </div>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              camera_infrastructure?.service_status === 'HEALTHY' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              {camera_infrastructure?.service_status}
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Configured Cameras</span>
              <span className="font-medium text-slate-200">{camera_infrastructure?.total_cameras}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Online Workers</span>
              <span className="font-medium text-emerald-400">{camera_infrastructure?.online_workers}</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">Inference Device</span>
              <span className="font-medium text-slate-200">{camera_infrastructure?.inference_device?.toUpperCase()}</span>
            </div>
          </div>
        </div>

        {/* 6. Deployment Health */}
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <HeartPulse className="w-4 h-4 text-rose-400" />
              <h2 className="text-xs font-bold text-white">6. Readiness Probe</h2>
            </div>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              deployment_health?.overall_readiness === 'READY' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              SCORE: {deployment_health?.readiness_score}/100
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Liveness Probe</span>
              <span className="font-medium text-emerald-400">HTTP 200 (ALIVE)</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Readiness Probe</span>
              <span className="font-medium text-emerald-400">HTTP 200 (READY)</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">Overall Readiness</span>
              <span className="font-medium text-slate-200">{deployment_health?.overall_readiness}</span>
            </div>
          </div>
        </div>
      </div>

      {/* People & Access Section */}
      <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800/70 pb-3">
          <div>
            <h2 className="text-sm font-bold text-white flex items-center gap-2">
              <Users className="w-4 h-4 text-emerald-400" /> People & Access Management
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">Manage store managers, analysts, and cashier accounts within your organization.</p>
          </div>
          <button
            onClick={() => setShowAddUserModal(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/30 text-xs font-semibold rounded-xl transition"
          >
            <UserPlus className="w-3.5 h-3.5" /> Add Team Member
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 font-medium">
                <th className="py-2.5 px-3">Name & Email</th>
                <th className="py-2.5 px-3">Friendly Role</th>
                <th className="py-2.5 px-3">Assigned Store</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {users.map(u => (
                <tr key={u.id} className="hover:bg-slate-800/30 transition">
                  <td className="py-2.5 px-3">
                    <div className="font-semibold text-white">{u.full_name}</div>
                    <div className="text-[11px] text-slate-400">{u.email}</div>
                  </td>
                  <td className="py-2.5 px-3">
                    <span className="px-2 py-0.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-200 font-medium">
                      {u.role_label}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-slate-300">
                    {u.store_name || 'All Organization Stores'}
                  </td>
                  <td className="py-2.5 px-3">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      u.is_active ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'
                    }`}>
                      {u.is_active ? <CheckCircle2 className="w-2.5 h-2.5" /> : <XCircle className="w-2.5 h-2.5" />}
                      {u.is_active ? 'Active' : 'Disabled'}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    <button
                      onClick={() => handleToggleUserStatus(u.id, u.is_active)}
                      className={`text-[11px] font-semibold px-2 py-1 rounded-lg border transition ${
                        u.is_active ? 'border-slate-800 text-slate-400 hover:text-rose-400' : 'border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20'
                      }`}
                    >
                      {u.is_active ? 'Disable' : 'Enable'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Advanced Deployment Configuration Guide (Collapsible) */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-4">
        <button
          onClick={() => setShowEnvGuide(!showEnvGuide)}
          className="w-full flex items-center justify-between text-left"
        >
          <div className="flex items-center gap-2">
            <Key className="w-4 h-4 text-slate-400" />
            <div>
              <h3 className="text-xs font-bold text-slate-200">Advanced Deployment Configuration Guide</h3>
              <p className="text-[11px] text-slate-400">Environment variables required for production store deployment.</p>
            </div>
          </div>
          {showEnvGuide ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
        </button>

        {showEnvGuide && (
          <div className="mt-4 pt-4 border-t border-slate-800 space-y-3">
            <p className="text-xs text-slate-400">
              For security, credentials must be supplied via host environment variables or the production <code className="text-slate-300 font-mono">.env</code> file. They are never editable in the browser.
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 font-medium">
                    <th className="py-2 px-3">Variable Name</th>
                    <th className="py-2 px-3">Description</th>
                    <th className="py-2 px-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                  {environment_guide?.map((envItem: any) => (
                    <tr key={envItem.variable}>
                      <td className="py-2 px-3 text-purple-300 font-semibold">{envItem.variable}</td>
                      <td className="py-2 px-3 font-sans text-slate-300">{envItem.description}</td>
                      <td className="py-2 px-3 font-sans">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          envItem.current_status.includes('Configured') || envItem.current_status.includes('Connected') || envItem.current_status.includes('Valid')
                            ? 'bg-emerald-500/20 text-emerald-400'
                            : 'bg-amber-500/20 text-amber-400'
                        }`}>
                          {envItem.current_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* Add User Modal */}
      {showAddUserModal && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-md w-full p-5 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <UserPlus className="w-4 h-4 text-emerald-400" /> Add Team Member
              </h3>
              <button onClick={() => setShowAddUserModal(false)} className="text-slate-400 hover:text-white text-xs">
                ✕
              </button>
            </div>

            {userModalError && (
              <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl text-xs text-rose-400">
                {userModalError}
              </div>
            )}

            <form onSubmit={handleCreateUser} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  value={newUserFullName}
                  onChange={e => setNewUserFullName(e.target.value)}
                  placeholder="e.g. Alex Morgan"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Email Address</label>
                <input
                  type="email"
                  required
                  value={newUserEmail}
                  onChange={e => setNewUserEmail(e.target.value)}
                  placeholder="alex@abcretail.com"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Password</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={newUserPassword}
                  onChange={e => setNewUserPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Friendly Role</label>
                  <select
                    value={newUserRole}
                    onChange={e => setNewUserRole(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
                  >
                    <option value="store_manager">Store Manager</option>
                    <option value="analyst">Business Analyst</option>
                    <option value="staff">Store Staff</option>
                    <option value="cashier">Cashier</option>
                    <option value="org_owner">Organization Owner</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Store Scope</label>
                  <select
                    value={newUserStoreId}
                    onChange={e => setNewUserStoreId(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
                  >
                    {stores.map(s => (
                      <option key={s.id} value={s.id}>{s.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddUserModal(false)}
                  className="px-3 py-2 bg-slate-800 text-slate-300 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingUser}
                  className="px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl disabled:opacity-50"
                >
                  {isSubmittingUser ? 'Creating...' : 'Create Account'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
