"use client";

import { useEffect, useState } from "react";
import { getDatabaseConfigs, createDatabaseConfig, updateDatabaseConfig, deleteDatabaseConfig, testDatabaseConfig } from "~/core/api/admin";
import { Loader2, Database, Trash2, Plus, CheckCircle, XCircle, Play, Server, Lock, User, Globe, Eye, EyeOff, X, Pencil, AlignLeft } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function DatabasePage() {
  const [configs, setConfigs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  
  // Form State
  const [showForm, setShowForm] = useState(false);
  const [formMode, setFormMode] = useState<"create" | "edit">("create");
  const [currentConfigId, setCurrentConfigId] = useState<number | null>(null);
  
  const [testResult, setTestResult] = useState<{status: string, message: string} | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [testingConnection, setTestingConnection] = useState(false);
  
  // Card Test State
  const [testingId, setTestingId] = useState<number | null>(null);
  const [cardFeedback, setCardFeedback] = useState<Record<number, {status: string, message: string}>>({});

  const [formData, setFormData] = useState({
    name: "",
    db_type: "mysql",
    host: "localhost",
    port: 3306,
    username: "",
    password: "",
    database: "",
    schema: "",
    comment: ""
  });

  const fetchConfigs = () => {
    getDatabaseConfigs()
      .then(setConfigs)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchConfigs();
  }, []);

  const handleDelete = async (id: number) => {
    if (!confirm("确定要删除这个配置吗？")) return;
    try {
      await deleteDatabaseConfig(id);
      fetchConfigs();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleTest = async (configData: any = formData) => {
    setTestResult(null);
    setTestingConnection(true);
    const payload = {
      name: configData.name,
      db_type: configData.db_type,
      host: configData.host,
      port: configData.port,
      username: configData.username,
      password: configData.password,
      database: configData.database,
      schema: configData.schema
    };
    try {
      const res = await testDatabaseConfig(payload);
      setTestResult(res);
    } catch (err: any) {
      setTestResult({ status: "error", message: err.message });
    } finally {
      setTestingConnection(false);
    }
  };

  const handleCardTest = async (config: any) => {
    setTestingId(config.id);
    setCardFeedback(prev => {
        const next = { ...prev };
        delete next[config.id];
        return next;
    });

    const payload = {
      name: config.name,
      db_type: config.db_type,
      host: config.host,
      port: config.port,
      username: config.username,
      password: config.password,
      database: config.database,
      schema: config.schema
    };

    try {
      const res = await testDatabaseConfig(payload);
      setCardFeedback(prev => ({ ...prev, [config.id]: res }));
    } catch (err: any) {
      setCardFeedback(prev => ({ ...prev, [config.id]: { status: "error", message: err.message } }));
    } finally {
      setTestingId(null);
      // Clear feedback after 5 seconds
      setTimeout(() => {
         setCardFeedback(prev => {
             const next = { ...prev };
             delete next[config.id];
             return next;
         });
      }, 5000);
    }
  };

  const openCreateForm = () => {
    setFormMode("create");
    setFormData({
        name: "",
        db_type: "mysql",
        host: "localhost",
        port: 3306,
        username: "",
        password: "",
        database: "",
        schema: "",
        comment: ""
    });
    setTestResult(null);
    setShowForm(true);
  };

  const openEditForm = (config: any) => {
    setFormMode("edit");
    setCurrentConfigId(config.id);
    setFormData({
        name: config.name,
        db_type: config.db_type,
        host: config.host,
        port: config.port,
        username: config.username,
        password: config.password,
        database: config.database,
        schema: config.schema || "",
        comment: config.comment || ""
    });
    setTestResult(null);
    setShowForm(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (formMode === "create") {
          await createDatabaseConfig(formData);
      } else {
          await updateDatabaseConfig(currentConfigId!, formData);
      }
      alert("操作成功");
      setShowForm(false);
      fetchConfigs();
      setTestResult(null);
    } catch (err: any) {
      alert(err.message);
    }
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-indigo-500/80" /></div>;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
           <h1 className="text-3xl font-bold text-slate-900 tracking-tight">数据库配置</h1>
           <p className="text-sm text-slate-500 mt-1 flex items-center gap-2">
             <span className="inline-block w-2 h-2 rounded-full bg-blue-500 animate-pulse"></span>
             管理数据分析Agent连接的数据库
           </p>
        </div>
        <button
          onClick={() => showForm ? setShowForm(false) : openCreateForm()}
          className={`group flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold shadow-lg transition-all active:scale-95 hover:shadow-xl ${showForm ? 'bg-slate-100 text-slate-600 hover:bg-slate-200' : 'bg-slate-900 text-white hover:bg-slate-800 shadow-slate-900/20'}`}
        >
          {showForm ? (
            <>取消</>
          ) : (
            <>
              <Plus className="h-4 w-4 transition-transform group-hover:rotate-90" /> 
              新建连接
            </>
          )}
        </button>
      </div>

      <AnimatePresence>
        {showForm && (
          <>
            {/* Backdrop */}
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40"
                onClick={() => setShowForm(false)}
            />

            {/* Modal */}
            <motion.div
                initial={{ opacity: 0, scale: 0.95, y: 20 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95, y: 20 }}
                className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 pointer-events-none"
            >
                <div className="bg-white rounded-2xl shadow-2xl w-full max-w-3xl max-h-[90vh] flex flex-col pointer-events-auto overflow-hidden">
                    {/* Header */}
                    <div className="px-8 py-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50 flex-shrink-0">
                        <div className="flex items-center gap-3">
                            <div className="p-2 bg-blue-50 rounded-lg text-blue-600">
                                {formMode === 'create' ? <Plus className="h-5 w-5" /> : <Pencil className="h-5 w-5" />}
                            </div>
                            <h2 className="text-xl font-bold text-slate-900">
                                {formMode === 'create' ? '新建数据库连接' : '编辑数据库连接'}
                            </h2>
                        </div>
                        <button onClick={() => setShowForm(false)} className="text-slate-400 hover:text-slate-600 p-2 rounded-full hover:bg-slate-100 transition-colors">
                            <X className="h-5 w-5" />
                        </button>
                    </div>

                    {/* Scrollable Content */}
                    <div className="flex-1 overflow-y-auto p-8">
                        <form id="db-form" onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div className="md:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div className="group">
                                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">配置名称 (ID)</label>
                                <div className="relative">
                                    <input required type="text" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} placeholder="例如: production-db" />
                                    <Database className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                </div>
                            </div>
                            <div className="group">
                                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">数据库类型</label>
                                <div className="relative">
                                    <select className="w-full appearance-none rounded-xl border border-slate-200 pl-4 pr-10 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 cursor-pointer hover:bg-white text-slate-700 font-medium" value={formData.db_type} onChange={e => setFormData({...formData, db_type: e.target.value})}>
                                    <option value="mysql">MySQL</option>
                                    <option value="postgresql">PostgreSQL</option>
                                    </select>
                                    <div className="absolute right-4 top-3.5 pointer-events-none text-slate-400">
                                    <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m6 9 6 6 6-6"/></svg>
                                    </div>
                                </div>
                            </div>
                            </div>

                            <div className="group">
                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">主机地址</label>
                            <div className="relative">
                                <input required type="text" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.host} onChange={e => setFormData({...formData, host: e.target.value})} placeholder="localhost" />
                                <Globe className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                            </div>
                            </div>
                            <div className="group">
                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">端口</label>
                            <div className="relative">
                                <input required type="number" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.port} onChange={e => setFormData({...formData, port: parseInt(e.target.value)})} placeholder="3306" />
                                <Server className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                            </div>
                            </div>
                            <div className="group">
                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">数据库名</label>
                            <div className="relative">
                                <input required type="text" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.database} onChange={e => setFormData({...formData, database: e.target.value})} placeholder="my_database" />
                                <Database className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                            </div>
                            </div>

                            <div className="group">
                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">Schema (PostgreSQL)</label>
                            <div className="relative">
                                <input type="text" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.schema} onChange={e => setFormData({...formData, schema: e.target.value})} placeholder="public" />
                                <AlignLeft className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                            </div>
                            </div>
                            <div className="group">
                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">用户名</label>
                            <div className="relative">
                                <input required type="text" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.username} onChange={e => setFormData({...formData, username: e.target.value})} placeholder="root" />
                                <User className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                            </div>
                            </div>
                            <div className="group">
                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">密码</label>
                            <div className="relative">
                                <input 
                                    required 
                                    type={showPassword ? "text" : "password"} 
                                    className="w-full rounded-xl border border-slate-200 pl-11 pr-12 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" 
                                    value={formData.password} 
                                    onChange={e => setFormData({...formData, password: e.target.value})} 
                                    placeholder="••••••••" 
                                />
                                <Lock className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(!showPassword)}
                                    className="absolute right-4 top-3.5 text-slate-400 hover:text-indigo-600 transition-colors"
                                >
                                    {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                                </button>
                            </div>
                            </div>
                            
                            <div className="md:col-span-2 group">
                                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">备注 / 描述</label>
                                <div className="relative">
                                    <textarea 
                                        className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white resize-none h-24" 
                                        value={formData.comment} 
                                        onChange={e => setFormData({...formData, comment: e.target.value})} 
                                        placeholder="Database description..." 
                                    />
                                    <AlignLeft className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                </div>
                            </div>
                        </form>
                    </div>

                    {/* Footer */}
                    <div className="p-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-between flex-shrink-0">
                         {/* Test Connection Button */}
                        <div className="flex items-center gap-4">
                            <button type="button" onClick={() => handleTest()} disabled={testingConnection} className="group flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-100 border border-slate-200 text-slate-600 font-semibold hover:bg-white hover:border-blue-300 hover:text-blue-600 transition-all active:scale-[0.98] disabled:opacity-70 disabled:cursor-not-allowed">
                                {testingConnection ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4 group-hover:fill-current transition-colors" />}
                                测试连接
                            </button>
                            <AnimatePresence mode="wait">
                                {testResult && (
                                    <motion.span 
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    exit={{ opacity: 0, x: 10 }}
                                    className={`flex items-center gap-2 text-sm font-bold px-4 py-2 rounded-xl border ${testResult.status === 'success' ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-red-50 text-red-700 border-red-200'}`}
                                    >
                                    {testResult.status === 'success' ? <CheckCircle className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                                    {testResult.status === 'success' ? '连接成功' : testResult.message}
                                    </motion.span>
                                )}
                            </AnimatePresence>
                        </div>

                        {/* Action Buttons */}
                        <div className="flex items-center gap-3">
                            <button type="button" onClick={() => setShowForm(false)} className="px-5 py-2.5 rounded-xl text-slate-600 font-medium hover:bg-white hover:shadow-sm hover:border-slate-200 border border-transparent transition-all">取消</button>
                            <button type="submit" form="db-form" className="bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-6 py-2.5 rounded-xl font-bold shadow-lg shadow-blue-500/30 hover:shadow-blue-500/40 hover:-translate-y-0.5 transition-all active:translate-y-0 active:scale-[0.98]">
                                {formMode === 'create' ? '保存配置' : '更新配置'}
                            </button>
                        </div>
                    </div>
                </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {configs.map((config) => (
          <div key={config.id} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm hover:shadow-xl hover:shadow-blue-500/5 hover:border-blue-100 transition-all duration-300 group relative overflow-hidden">
            {/* Top accent gradient */}
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-500 to-indigo-500 opacity-0 group-hover:opacity-100 transition-opacity" />
            
            <div className="flex items-start justify-between mb-5 relative z-10">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 bg-slate-50 rounded-xl flex items-center justify-center text-blue-600 border border-slate-200 group-hover:bg-blue-50 group-hover:scale-105 transition-all duration-300 shadow-inner">
                  <Database className="h-6 w-6" />
                </div>
                <div>
                  <h3 className="font-bold text-slate-900 group-hover:text-blue-700 transition-colors">{config.name}</h3>
                  <div className="flex items-center gap-2 mt-1">
                     <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 bg-slate-100 px-2 py-0.5 rounded-md border border-slate-200 group-hover:border-blue-100 transition-colors">{config.db_type}</span>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="space-y-3 text-sm text-slate-600 bg-slate-50/50 p-4 rounded-xl border border-slate-100 group-hover:bg-white group-hover:border-blue-100 transition-colors">
              <div className="flex justify-between items-center group/item">
                <span className="text-slate-400 text-xs uppercase font-bold tracking-wider">主机地址</span>
                <span className="font-mono text-slate-700 bg-white px-2 py-0.5 rounded border border-slate-200 shadow-sm group-hover/item:border-blue-100 transition-colors">{config.host}:{config.port}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400 text-xs uppercase font-bold tracking-wider">数据库名</span>
                <span className="font-medium text-slate-900">{config.database}</span>
              </div>
              {config.schema && (
              <div className="flex justify-between items-center">
                <span className="text-slate-400 text-xs uppercase font-bold tracking-wider">Schema</span>
                <span className="font-medium text-slate-900">{config.schema}</span>
              </div>
              )}
              <div className="flex justify-between items-center">
                <span className="text-slate-400 text-xs uppercase font-bold tracking-wider">用户名</span>
                <span className="font-medium text-slate-900">{config.username}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400 text-xs uppercase font-bold tracking-wider">密码</span>
                <span className="font-mono text-slate-400 tracking-widest">••••••••</span>
              </div>
              {config.comment && (
                  <div className="pt-2 mt-2 border-t border-slate-200">
                      <p className="text-xs text-slate-500 line-clamp-2 italic">{config.comment}</p>
                  </div>
              )}
            </div>

            <div className="mt-5 pt-4 border-t border-slate-100 flex justify-between items-center h-10">
               <div className="flex items-center gap-2">
                   <button 
                     onClick={() => handleCardTest(config)} 
                     disabled={testingId === config.id}
                     className="text-xs font-bold text-blue-600 hover:text-white bg-blue-50 hover:bg-blue-600 flex items-center gap-2 px-4 py-2 rounded-lg transition-all active:scale-95 shadow-sm hover:shadow-blue-500/30 disabled:opacity-70 disabled:cursor-not-allowed"
                   >
                     {testingId === config.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5 fill-current" />}
                     测试连接
                   </button>
                   
                   <AnimatePresence>
                     {cardFeedback[config.id] && (
                       <motion.div
                         initial={{ opacity: 0, x: -10 }}
                         animate={{ opacity: 1, x: 0 }}
                         exit={{ opacity: 0, x: -10 }}
                         className={`text-xs font-semibold px-2 py-1.5 rounded-lg flex items-center gap-1.5 ${cardFeedback[config.id]?.status === 'success' ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'}`}
                       >
                         {cardFeedback[config.id]?.status === 'success' ? (
                           <CheckCircle className="h-3.5 w-3.5" />
                         ) : (
                           <XCircle className="h-3.5 w-3.5" />
                         )}
                         {cardFeedback[config.id]?.status === 'success' ? '成功' : '失败'}
                       </motion.div>
                     )}
                   </AnimatePresence>
               </div>
               
               <div className="flex items-center gap-1">
                   <button onClick={() => openEditForm(config)} className="text-slate-400 hover:text-indigo-600 transition-colors p-2 hover:bg-indigo-50 rounded-lg group/edit" title="编辑">
                    <Pencil className="h-4 w-4" />
                   </button>
                   <button onClick={() => handleDelete(config.id)} className="text-slate-400 hover:text-red-600 transition-colors p-2 hover:bg-red-50 rounded-lg group/trash" title="删除">
                    <Trash2 className="h-4 w-4 group-hover/trash:animate-bounce" />
                   </button>
               </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}