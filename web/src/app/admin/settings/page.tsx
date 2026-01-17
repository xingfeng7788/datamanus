"use client";

import { useEffect, useState } from "react";
import { getSystemSettings, updateSystemSetting } from "~/core/api/admin";
import { Loader2, Settings, CheckCircle, AlertCircle } from "lucide-react";

export default function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{type: 'success' | 'error', text: string} | null>(null);

  useEffect(() => {
    fetchSettings();
  }, []);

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
        <h1 className="text-2xl font-bold text-slate-900">系统设置</h1>
        <p className="text-sm text-slate-500">配置系统的全局行为</p>
      </div>

      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
         <div className="p-6 border-b border-slate-100 bg-slate-50/50">
             <div className="flex items-center gap-2 text-slate-800 font-bold">
                 <Settings className="h-5 w-5 text-indigo-500" />
                 全局配置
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
         </div>
         
         {message && (
             <div className={`p-4 ${message.type === 'success' ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'} flex items-center gap-2 text-sm transition-all`}>
                 {message.type === 'success' ? <CheckCircle className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
                 {message.text}
             </div>
         )}
      </div>
    </div>
  );
}
