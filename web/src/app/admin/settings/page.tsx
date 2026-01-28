"use client";

import { useEffect, useState } from "react";
import { getSystemSettings, updateSystemSetting } from "~/core/api/admin";
import { Loader2, Settings, CheckCircle, AlertCircle, Eye } from "lucide-react";
import { env } from "~/env";
import { createPortal } from "react-dom";
import { motion, AnimatePresence } from "framer-motion";

export default function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{type: 'success' | 'error', text: string} | null>(null);

  // Workflow Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [timestamp, setTimestamp] = useState(Date.now());
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    fetchSettings();
  }, []);

  // Construct Image URL
  const imageUrl = `${env.NEXT_PUBLIC_API_URL}/image?t=${timestamp}`;

  const handleOpenGraph = () => {
      setTimestamp(Date.now());
      setIsModalOpen(true);
  };

  const fetchSettings = async () => {
    try {
      const data = await getSystemSettings();
      // Ensure registration_enabled is present, default "true" if missing
      if (!("registration_enabled" in data)) {
          data["registration_enabled"] = "true";
      }
      setSettings(data);
    } catch (err: any) {
      setMessage({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  };

  const handleToggle = async (key: string) => {
    const currentValue = settings[key] === "true";
    const newValue = (!currentValue).toString();
    
    // Optimistic update
    setSettings(prev => ({ ...prev, [key]: newValue }));
    
    setSaving(true);
    setMessage(null);
    try {
      await updateSystemSetting(key, newValue);
      setMessage({ type: 'success', text: "设置已更新" });
      
      // Clear message after 3 seconds
      setTimeout(() => setMessage(null), 3000);
    } catch (err: any) {
        // Revert
        setSettings(prev => ({ ...prev, [key]: currentValue.toString() }));
        setMessage({ type: 'error', text: err.message });
    } finally {
        setSaving(false);
    }
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>;

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">系统设置</h1>
        <p className="text-sm text-slate-500 flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded-full bg-indigo-500 animate-pulse"></span>
          配置系统的全局行为
        </p>
      </div>

      <div className="bg-white rounded-2xl shadow-lg border border-slate-100 overflow-hidden hover:shadow-xl transition-shadow">
         <div className="p-6 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-blue-50/30">
             <div className="flex items-center gap-2 text-slate-800 font-bold">
                 <div className="p-2 bg-white rounded-lg shadow-sm ring-1 ring-slate-100">
                   <Settings className="h-5 w-5 text-indigo-500" />
                 </div>
                 <span>全局配置</span>
             </div>
         </div>
         
         <div className="p-6 space-y-6">
             {/* Registration Toggle */}
             <div className="flex items-center justify-between">
                 <div>
                     <h3 className="text-sm font-bold text-slate-900">允许新用户注册</h3>
                     <p className="text-xs text-slate-500 mt-1">
                         关闭后，新用户将无法通过注册页面创建账号。现有用户不受影响。
                     </p>
                 </div>
                 
                 <button 
                    onClick={() => handleToggle("registration_enabled")}
                    disabled={saving}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 ${settings["registration_enabled"] === "true" ? 'bg-indigo-600' : 'bg-slate-200'}`}
                 >
                    <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${settings["registration_enabled"] === "true" ? 'translate-x-6' : 'translate-x-1'}`}
                    />
                 </button>
             </div>

             {/* Workflow Graph Button */}
             <div className="flex items-center justify-between pt-6 border-t border-slate-100">
                 <div>
                     <h3 className="text-sm font-bold text-slate-900">工作流全览图</h3>
                     <p className="text-xs text-slate-500 mt-1">
                         查看当前系统 LangGraph 工作流的可视化图表
                     </p>
                 </div>
                 
                 <button 
                    onClick={handleOpenGraph}
                    className="flex items-center gap-2 px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-sm font-medium transition-colors border border-slate-200 shadow-sm"
                 >
                    <Eye className="h-4 w-4" />
                    查看
                 </button>
             </div>
         </div>
         
         {message && (
             <div className={`p-4 ${message.type === 'success' ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'} flex items-center gap-2 text-sm transition-all`}>
                 {message.type === 'success' ? <CheckCircle className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
                 {message.text}
             </div>
         )}
      </div>

      {/* Workflow Modal Portal */}
      {mounted && createPortal(
          <AnimatePresence>
            {isModalOpen && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
                onClick={() => setIsModalOpen(false)}
              >
                <motion.div
                  initial={{ scale: 0.9, opacity: 0, y: 20 }}
                  animate={{ scale: 1, opacity: 1, y: 0 }}
                  exit={{ scale: 0.9, opacity: 0, y: 20 }}
                  transition={{ type: "spring", damping: 25, stiffness: 300 }}
                  className="relative max-h-[85vh] max-w-[90vw] overflow-hidden rounded-2xl bg-white shadow-2xl"
                  onClick={(e) => e.stopPropagation()}
                >
                  <img
                    src={imageUrl}
                    alt="Workflow Graph"
                    className="h-full w-full object-contain"
                  />
                  <button
                    className="absolute right-4 top-4 flex h-8 w-8 items-center justify-center rounded-full bg-black/10 text-gray-600 transition-colors hover:bg-black/20 hover:text-black backdrop-blur-md"
                    onClick={() => setIsModalOpen(false)}
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="20"
                      height="20"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <line x1="18" y1="6" x2="6" y2="18"></line>
                      <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                  </button>
                </motion.div>
              </motion.div>
            )}
          </AnimatePresence>,
          document.body
        )}
    </div>
  );
}