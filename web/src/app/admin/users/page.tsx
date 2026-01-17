"use client";

import { useEffect, useState } from "react";
import { getUsers, createUser, updateUser, deleteUser } from "~/core/api/admin";
import { Loader2, User, Search, ShieldCheck, Plus, Pencil, Trash2, X, Lock, Mail, CheckCircle, AlertCircle, Shield, ScanFace, Tag, FileText } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function UsersPage() {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  
  // User Form Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalMode, setModalMode] = useState<"create" | "edit">("create");
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [formLoading, setFormLoading] = useState(false);
  const [formError, setFormError] = useState("");

  // Persona Modal State
  const [isPersonaModalOpen, setIsPersonaModalOpen] = useState(false);
  const [personaModalUser, setPersonaModalUser] = useState<any>(null);

  const [formData, setFormData] = useState({
    username: "",
    email: "",
    password: "",
    is_active: true,
    is_admin: false
  });

  const fetchUsers = () => {
    getUsers()
      .then(setUsers)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleDelete = async (user: any) => {
    if (!confirm(`确定要删除用户 "${user.username}" 吗？此操作无法撤销。`)) return;
    try {
      await deleteUser(user.id);
      fetchUsers();
    } catch (err: any) {
      alert(err.message || "Delete failed");
    }
  };

  const openCreateModal = () => {
    setModalMode("create");
    setFormData({
        username: "",
        email: "",
        password: "",
        is_active: true,
        is_admin: false
    });
    setFormError("");
    setIsModalOpen(true);
  };

  const openEditModal = (user: any) => {
    setModalMode("edit");
    setCurrentUser(user);
    setFormData({
        username: user.username,
        email: user.email,
        password: "", 
        is_active: user.is_active,
        is_admin: user.is_admin
    });
    setFormError("");
    setIsModalOpen(true);
  };

  const openPersonaModal = (user: any) => {
      setPersonaModalUser(user);
      setIsPersonaModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormLoading(true);
    setFormError("");

    try {
        if (modalMode === "create") {
            await createUser(formData);
        } else {
            const updateData: any = { ...formData };
            if (!updateData.password) delete updateData.password;
            await updateUser(currentUser.id, updateData);
        }
        setIsModalOpen(false);
        fetchUsers();
    } catch (err: any) {
        setFormError(err.message || "Operation failed");
    } finally {
        setFormLoading(false);
    }
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-indigo-500/80" /></div>;
  if (error) return <div className="p-4 text-red-500 bg-red-50 rounded-xl border border-red-100 flex items-center gap-2"><div className="w-2 h-2 rounded-full bg-red-500" />Error: {error}</div>;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 tracking-tight">用户管理</h1>
          <p className="text-sm text-slate-500 mt-1 flex items-center gap-2">
            <span className="inline-block w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
            查看和管理系统注册用户
          </p>
        </div>
        <div className="flex items-center gap-3">
            <div className="bg-white px-5 py-2.5 rounded-xl border border-slate-200 shadow-sm text-sm font-medium text-slate-600 flex items-center gap-2.5">
                <div className="p-1.5 bg-slate-100 rounded-lg">
                    <User className="h-4 w-4 text-slate-500" />
                </div>
                <span>总用户数:</span>
                <span className="text-slate-900 font-bold text-lg">{users.length}</span>
            </div>
            <button
                onClick={openCreateModal}
                className="group flex items-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-slate-900/20 hover:bg-slate-800 transition-all active:scale-95 hover:shadow-xl"
            >
                <Plus className="h-4 w-4 transition-transform group-hover:rotate-90" />
                新建用户
            </button>
        </div>
      </div>

      {/* Table Card */}
      <div className="bg-white rounded-2xl shadow-xl shadow-slate-200/40 border border-slate-100 overflow-hidden backdrop-blur-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100">
            <thead>
              <tr className="bg-slate-50/80 text-left">
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">ID</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">用户信息</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">联系邮箱</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">用户画像</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">状态</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">权限角色</th>
                <th scope="col" className="px-6 py-4 text-right text-xs font-bold text-slate-400 uppercase tracking-wider">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {users.map((user) => (
                <tr key={user.id} className="hover:bg-slate-50/80 transition-all duration-200 group">
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-400 font-mono">#{user.id}</td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <div className="h-10 w-10 flex-shrink-0 rounded-xl bg-gradient-to-br from-indigo-50 to-blue-50 flex items-center justify-center text-indigo-500 border border-indigo-100/50 shadow-sm group-hover:scale-105 transition-transform">
                        <User className="h-5 w-5" />
                      </div>
                      <div className="ml-4">
                        <div className="text-sm font-bold text-slate-900">{user.username}</div>
                        <div className="text-xs text-slate-400">Created recently</div>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600 font-medium">{user.email}</td>
                  <td className="px-6 py-4">
                    <button 
                        onClick={() => openPersonaModal(user)}
                        className="flex items-center gap-2 px-3 py-1.5 bg-slate-50 hover:bg-indigo-50 text-slate-600 hover:text-indigo-600 rounded-lg transition-all border border-slate-200 hover:border-indigo-200 active:scale-95 group/btn"
                    >
                        <ScanFace className="h-4 w-4 text-slate-400 group-hover/btn:text-indigo-500 transition-colors" />
                        <span className="text-xs font-bold">查看画像</span>
                    </button>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ring-1 ring-inset ${user.is_active ? 'bg-emerald-50 text-emerald-700 ring-emerald-600/20' : 'bg-red-50 text-red-700 ring-red-600/20'}`}>
                      <span className={`w-1.5 h-1.5 rounded-full ${user.is_active ? 'bg-emerald-500' : 'bg-red-500'}`} />
                      {user.is_active ? '正常' : '禁用'}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {user.is_admin ? (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-bold ring-1 ring-inset ring-indigo-600/20">
                        <Shield className="h-3 w-3 fill-current" />
                        管理员
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-slate-100 text-slate-600 text-xs font-medium">
                        普通用户
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <div className="flex items-center justify-end gap-2 opacity-80 group-hover:opacity-100 transition-opacity">
                        <button onClick={() => openEditModal(user)} className="text-indigo-600 hover:text-indigo-900 bg-indigo-50 hover:bg-indigo-100 p-2 rounded-lg transition-all shadow-sm">
                            <Pencil className="h-4 w-4" />
                        </button>
                        <button onClick={() => handleDelete(user)} className="text-red-600 hover:text-red-900 bg-red-50 hover:bg-red-100 p-2 rounded-lg transition-all shadow-sm">
                            <Trash2 className="h-4 w-4" />
                        </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* User Form Modal */}
      <AnimatePresence>
        {isModalOpen && (
            <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6">
                <motion.div 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    onClick={() => setIsModalOpen(false)}
                    className="absolute inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
                />
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 20 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.9, y: 20 }}
                    className="relative w-full max-w-lg bg-white rounded-2xl shadow-2xl overflow-hidden ring-1 ring-white/20"
                    onClick={(e) => e.stopPropagation()}
                >
                    <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-500" />
                    
                    <div className="px-8 py-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
                        <div>
                            <h2 className="text-xl font-bold text-slate-900">
                                {modalMode === 'create' ? '新建用户' : '编辑用户'}
                            </h2>
                            <p className="text-sm text-slate-500 mt-0.5">请填写以下信息以{modalMode === 'create' ? '创建新账户' : '更新账户资料'}</p>
                        </div>
                        <button onClick={() => setIsModalOpen(false)} className="text-slate-400 hover:text-slate-600 p-2 rounded-full hover:bg-slate-100 transition-colors">
                            <X className="h-5 w-5" />
                        </button>
                    </div>
                    
                    <form onSubmit={handleSubmit} className="p-8 space-y-6">
                        {formError && (
                            <div className="p-4 rounded-xl bg-red-50 border border-red-100 text-red-600 text-sm flex items-center gap-3">
                                <div className="p-1 bg-red-100 rounded-full"><AlertCircle className="h-4 w-4" /></div>
                                {formError}
                            </div>
                        )}

                        <div className="space-y-5">
                            <div className="grid grid-cols-1 gap-5">
                                <div className="group">
                                    <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">用户名</label>
                                    <div className="relative">
                                        <input 
                                            type="text" 
                                            required 
                                            className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white"
                                            value={formData.username}
                                            onChange={e => setFormData({...formData, username: e.target.value})}
                                            placeholder="Enter username"
                                        />
                                        <User className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                    </div>
                                </div>
                                
                                <div className="group">
                                    <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">邮箱地址</label>
                                    <div className="relative">
                                        <input 
                                            type="email" 
                                            required 
                                            className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white"
                                            value={formData.email}
                                            onChange={e => setFormData({...formData, email: e.target.value})}
                                            placeholder="name@company.com"
                                        />
                                        <Mail className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                    </div>
                                </div>

                                <div className="group">
                                    <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">
                                        {modalMode === 'edit' ? '密码 (留空则不修改)' : '密码'}
                                    </label>
                                    <div className="relative">
                                        <input 
                                            type="password" 
                                            required={modalMode === 'create'}
                                            className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white"
                                            value={formData.password}
                                            onChange={e => setFormData({...formData, password: e.target.value})}
                                            placeholder={modalMode === 'edit' ? '••••••••' : 'Enter secure password'}
                                        />
                                        <Lock className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                    </div>
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-4 pt-2">
                                <label className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 cursor-pointer hover:bg-slate-50 hover:border-slate-300 transition-all group">
                                    <div className={`w-5 h-5 rounded border flex items-center justify-center transition-colors ${formData.is_active ? 'bg-indigo-600 border-indigo-600' : 'bg-white border-slate-300'}`}>
                                        {formData.is_active && <CheckCircle className="h-3.5 w-3.5 text-white" />}
                                    </div>
                                    <input 
                                        type="checkbox" 
                                        className="hidden"
                                        checked={formData.is_active}
                                        onChange={e => setFormData({...formData, is_active: e.target.checked})}
                                    />
                                    <span className="text-sm font-semibold text-slate-700 group-hover:text-slate-900">启用账户</span>
                                </label>

                                <label className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 cursor-pointer hover:bg-slate-50 hover:border-slate-300 transition-all group">
                                    <div className={`w-5 h-5 rounded border flex items-center justify-center transition-colors ${formData.is_admin ? 'bg-indigo-600 border-indigo-600' : 'bg-white border-slate-300'}`}>
                                        {formData.is_admin && <CheckCircle className="h-3.5 w-3.5 text-white" />}
                                    </div>
                                    <input 
                                        type="checkbox" 
                                        className="hidden"
                                        checked={formData.is_admin}
                                        onChange={e => setFormData({...formData, is_admin: e.target.checked})}
                                    />
                                    <span className="text-sm font-semibold text-slate-700 group-hover:text-slate-900">管理员权限</span>
                                </label>
                            </div>
                        </div>

                        <div className="flex items-center justify-end gap-3 pt-6 border-t border-slate-100">
                            <button 
                                type="button"
                                onClick={() => setIsModalOpen(false)}
                                className="px-5 py-2.5 rounded-xl text-slate-600 font-semibold hover:bg-slate-100 transition-colors"
                            >
                                取消
                            </button>
                            <button 
                                type="submit"
                                disabled={formLoading}
                                className="bg-gradient-to-r from-indigo-600 to-blue-600 text-white px-8 py-2.5 rounded-xl font-bold shadow-lg shadow-indigo-500/30 hover:shadow-indigo-500/50 hover:-translate-y-0.5 transition-all flex items-center gap-2 disabled:opacity-70 active:scale-[0.98]"
                            >
                                {formLoading && <Loader2 className="h-4 w-4 animate-spin" />}
                                {modalMode === 'create' ? '立即创建' : '保存修改'}
                            </button>
                        </div>
                    </form>
                </motion.div>
            </div>
        )}
      </AnimatePresence>

      {/* Persona Modal */}
      <AnimatePresence>
        {isPersonaModalOpen && personaModalUser && (
            <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6">
                <motion.div 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    onClick={() => setIsPersonaModalOpen(false)}
                    className="absolute inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
                />
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 20 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.9, y: 20 }}
                    className="relative w-full max-w-lg bg-white rounded-2xl shadow-2xl overflow-hidden ring-1 ring-white/20 flex flex-col max-h-[85vh]"
                    onClick={(e) => e.stopPropagation()}
                >
                    {/* Header with background pattern */}
                    <div className="relative bg-slate-900 px-8 py-8 text-white overflow-hidden shrink-0">
                        <div className="absolute top-0 right-0 p-8 opacity-10">
                            <ScanFace className="h-32 w-32 rotate-12" />
                        </div>
                        <div className="absolute top-0 left-0 w-full h-full bg-gradient-to-br from-indigo-600/50 to-blue-600/50" />
                        
                        <div className="relative z-10">
                            <div className="flex justify-between items-start">
                                <div>
                                    <div className="flex items-center gap-2 mb-2 opacity-80">
                                        <User className="h-4 w-4" />
                                        <span className="text-xs font-bold uppercase tracking-widest">用户画像</span>
                                    </div>
                                    <h2 className="text-3xl font-bold">{personaModalUser.username}</h2>
                                    <p className="text-blue-200 text-sm mt-1">{personaModalUser.email}</p>
                                </div>
                                <button 
                                    onClick={() => setIsPersonaModalOpen(false)}
                                    className="p-2 bg-white/10 hover:bg-white/20 rounded-full transition-colors text-white/80 hover:text-white"
                                >
                                    <X className="h-5 w-5" />
                                </button>
                            </div>
                        </div>
                    </div>

                    <div className="p-8 space-y-8 overflow-y-auto">
                        {/* Tags Section */}
                        <div>
                            <div className="flex items-center gap-2 mb-4 text-slate-900 font-bold text-sm uppercase tracking-wide">
                                <Tag className="h-4 w-4 text-indigo-500" />
                                用户标签 (Tags)
                            </div>
                            <div className="flex flex-wrap gap-2">
                                {personaModalUser.tags && Array.isArray(personaModalUser.tags) && personaModalUser.tags.length > 0 ? (
                                    personaModalUser.tags.map((tag: string, i: number) => (
                                        <span key={i} className="px-3 py-1.5 bg-slate-100 text-slate-700 text-sm font-medium rounded-lg border border-slate-200">
                                            {tag}
                                        </span>
                                    ))
                                ) : (
                                    <span className="text-slate-400 italic text-sm">暂无标签数据</span>
                                )}
                            </div>
                        </div>

                        {/* Summary Section */}
                        <div>
                            <div className="flex items-center gap-2 mb-4 text-slate-900 font-bold text-sm uppercase tracking-wide">
                                <FileText className="h-4 w-4 text-blue-500" />
                                智能画像摘要 (Summary)
                            </div>
                            <div className="bg-slate-50 rounded-xl p-5 border border-slate-100 text-slate-600 text-sm leading-relaxed whitespace-pre-wrap">
                                {personaModalUser.summary ? (
                                    personaModalUser.summary
                                ) : (
                                    <span className="text-slate-400 italic">暂无画像摘要，请先与 AI 进行对话以生成画像。</span>
                                )}
                            </div>
                        </div>
                    </div>

                    <div className="px-8 py-4 bg-slate-50/50 border-t border-slate-100 text-right">
                        <button 
                            onClick={() => setIsPersonaModalOpen(false)}
                            className="text-sm font-bold text-slate-500 hover:text-slate-800 transition-colors"
                        >
                            关闭
                        </button>
                    </div>
                </motion.div>
            </div>
        )}
      </AnimatePresence>
    </div>
  );
}