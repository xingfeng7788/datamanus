"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { createPortal } from "react-dom";
import {
  Plus, Trash2, Edit, Check, X, RefreshCw, Play, Building2, Bot,
  ChevronDown, ChevronRight, Zap, CheckCircle2, Loader2,
  Server, Cpu, Eye, Image, Wand2, BarChart3, ArrowUpDown,
  Settings2, Globe, Key, AlertCircle, Video, Film, Clapperboard
} from "lucide-react";
import {
  getProviders, createProvider, updateProvider, deleteProvider,
  getModelConfigs, createModelConfig, updateModelConfig, deleteModelConfig,
  activateModelConfig, testModelConfig, getModelTypes, getProviderTypes,
  getActiveConfigs, clearModelCache,
  ModelProvider, ModelConfig, ModelTypeInfo, ProviderTypeInfo
} from "~/core/api/model-config";

const modelTypeStyles: Record<string, { icon: React.ReactNode; color: string; bg: string }> = {
  llm: { icon: <Bot className="w-5 h-5" />, color: "text-blue-600", bg: "bg-blue-500" },
  reasoning: { icon: <Cpu className="w-5 h-5" />, color: "text-purple-600", bg: "bg-purple-500" },
  vl: { icon: <Eye className="w-5 h-5" />, color: "text-emerald-600", bg: "bg-emerald-500" },
  image_gen: { icon: <Image className="w-5 h-5" />, color: "text-indigo-600", bg: "bg-indigo-500" },
  image_edit: { icon: <Wand2 className="w-5 h-5" />, color: "text-cyan-600", bg: "bg-cyan-500" },
  video_t2v: { icon: <Video className="w-5 h-5" />, color: "text-rose-600", bg: "bg-rose-500" },
  video_i2v: { icon: <Film className="w-5 h-5" />, color: "text-orange-600", bg: "bg-orange-500" },
  video_r2v: { icon: <Clapperboard className="w-5 h-5" />, color: "text-pink-600", bg: "bg-pink-500" },
  embedding: { icon: <BarChart3 className="w-5 h-5" />, color: "text-amber-600", bg: "bg-amber-500" },
  rerank: { icon: <ArrowUpDown className="w-5 h-5" />, color: "text-teal-600", bg: "bg-teal-500" },
};

export default function ModelsPage() {
  const [providers, setProviders] = useState<ModelProvider[]>([]);
  const [configs, setConfigs] = useState<ModelConfig[]>([]);
  const [modelTypes, setModelTypes] = useState<ModelTypeInfo[]>([]);
  const [providerTypes, setProviderTypes] = useState<ProviderTypeInfo[]>([]);
  const [activeConfigs, setActiveConfigs] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"configs" | "providers">("configs");
  const [expandedTypes, setExpandedTypes] = useState<string[]>([]);
  const [showProviderModal, setShowProviderModal] = useState(false);
  const [showConfigModal, setShowConfigModal] = useState(false);
  const [editingProvider, setEditingProvider] = useState<ModelProvider | null>(null);
  const [editingConfig, setEditingConfig] = useState<ModelConfig | null>(null);
  const [testingId, setTestingId] = useState<number | null>(null);
  const [testResult, setTestResult] = useState<{ id: number; status: string; message: string } | null>(null);

  useEffect(() => { loadData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [p, c, t, pt, a] = await Promise.all([
        getProviders(), getModelConfigs(), getModelTypes(), getProviderTypes(), getActiveConfigs(),
      ]);
      setProviders(p); setConfigs(c); setModelTypes(t); setProviderTypes(pt); setActiveConfigs(a);
      setExpandedTypes([...new Set(c.map(x => x.model_type))]);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const configsByType = configs.reduce<Record<string, ModelConfig[]>>((acc, c) => {
    if (!acc[c.model_type]) acc[c.model_type] = [];
    acc[c.model_type]!.push(c);
    return acc;
  }, {});

  const toggleType = (t: string) => setExpandedTypes(p => p.includes(t) ? p.filter(x => x !== t) : [...p, t]);
  const handleActivate = async (id: number) => { await activateModelConfig(id); await loadData(); };
  const handleTest = async (id: number) => {
    setTestingId(id); setTestResult(null);
    try { const r = await testModelConfig(id); setTestResult({ id, ...r }); setTimeout(() => setTestResult(null), 5000); }
    catch (e: any) { setTestResult({ id, status: "error", message: e.message }); }
    finally { setTestingId(null); }
  };
  const handleDeleteConfig = async (id: number) => { if (confirm("确定删除？")) { await deleteModelConfig(id); await loadData(); } };
  const handleDeleteProvider = async (id: number) => { if (confirm("确定删除？")) { try { await deleteProvider(id); await loadData(); } catch (e: any) { alert(e.message); } } };
  const handleClearCache = async () => { await clearModelCache(); alert("缓存已清除"); };

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">模型配置</h1>
          <p className="text-sm text-slate-500 mt-1">管理AI模型厂商和配置</p>
        </div>
        <button onClick={handleClearCache} className="px-4 py-2 text-sm text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-lg transition-colors flex items-center gap-2">
          <RefreshCw className="w-4 h-4" /> 清除缓存
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: "厂商", value: providers.length, icon: Building2, color: "bg-blue-500" },
          { label: "配置", value: configs.length, icon: Bot, color: "bg-purple-500" },
          { label: "已激活", value: Object.values(activeConfigs).filter(Boolean).length, icon: Zap, color: "bg-emerald-500" },
          { label: "类型", value: modelTypes.length, icon: Settings2, color: "bg-amber-500" },
        ].map((s, i) => (
          <div key={i} className="bg-white rounded-xl p-4 border border-slate-200">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 ${s.color} rounded-lg flex items-center justify-center text-white`}>
                <s.icon className="w-5 h-5" />
              </div>
              <div>
                <p className="text-2xl font-bold text-slate-900">{s.value}</p>
                <p className="text-xs text-slate-500">{s.label}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Main Card */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {/* Tabs */}
        <div className="flex items-center justify-between border-b border-slate-200 px-4">
          <div className="flex">
            {[
              { key: "configs", label: "模型配置", icon: Bot },
              { key: "providers", label: "厂商管理", icon: Building2 },
            ].map(tab => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key as any)}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 border-b-2 -mb-px transition-colors ${
                  activeTab === tab.key
                    ? "border-blue-500 text-blue-600"
                    : "border-transparent text-slate-500 hover:text-slate-700"
                }`}
              >
                <tab.icon className="w-4 h-4" /> {tab.label}
              </button>
            ))}
          </div>
          <button
            onClick={() => activeTab === "configs" ? (setEditingConfig(null), setShowConfigModal(true)) : (setEditingProvider(null), setShowProviderModal(true))}
            className="my-2 px-4 py-2 bg-slate-900 text-white rounded-lg text-sm font-medium hover:bg-slate-800 transition-colors flex items-center gap-2"
          >
            <Plus className="w-4 h-4" /> {activeTab === "configs" ? "添加配置" : "添加厂商"}
          </button>
        </div>

        {/* Configs Tab */}
        {activeTab === "configs" && (
          <div className="p-4 space-y-3">
            {modelTypes.map(type => {
              const items = configsByType[type.value] || [];
              const isOpen = expandedTypes.includes(type.value);
              const active = activeConfigs[type.value];
              const style = modelTypeStyles[type.value] || { icon: <Settings2 className="w-5 h-5" />, bg: "bg-slate-500" };

              return (
                <div key={type.value} className="border border-slate-200 rounded-lg overflow-hidden">
                  <button onClick={() => toggleType(type.value)} className="w-full px-4 py-3 flex items-center justify-between hover:bg-slate-50 transition-colors">
                    <div className="flex items-center gap-3">
                      <div className={`w-9 h-9 ${style.bg} rounded-lg flex items-center justify-center text-white`}>{style.icon}</div>
                      <div className="text-left">
                        <div className="font-medium text-slate-900">{type.label}</div>
                        <div className="text-xs text-slate-500">{type.description}</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      {active ? (
                        <span className="text-xs px-2 py-1 bg-emerald-100 text-emerald-700 rounded-full font-medium flex items-center gap-1">
                          <CheckCircle2 className="w-3 h-3" /> {active.config_name}
                        </span>
                      ) : (
                        <span className="text-xs px-2 py-1 bg-slate-100 text-slate-500 rounded-full">未配置</span>
                      )}
                      <span className="text-xs text-slate-400 w-12 text-right">{items.length} 个</span>
                      {isOpen ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}
                    </div>
                  </button>
                  <AnimatePresence>
                    {isOpen && (
                      <motion.div initial={{ height: 0 }} animate={{ height: "auto" }} exit={{ height: 0 }} className="overflow-hidden border-t border-slate-100">
                        <div className="p-3 bg-slate-50 space-y-2">
                          {items.length === 0 ? (
                            <div className="py-6 text-center text-slate-400 text-sm">暂无配置</div>
                          ) : items.map(c => (
                            <div key={c.id} className={`bg-white rounded-lg border ${c.is_active ? "border-emerald-300" : "border-slate-200"} p-3 flex items-center justify-between group`}>
                              <div className="flex items-center gap-3">
                                {c.is_active && <Zap className="w-4 h-4 text-emerald-500" />}
                                <div>
                                  <div className="font-medium text-slate-900 flex items-center gap-2">
                                    {c.name}
                                    {c.is_active && <span className="text-[10px] px-1.5 py-0.5 bg-emerald-500 text-white rounded font-bold">ACTIVE</span>}
                                  </div>
                                  <div className="text-xs text-slate-500 mt-0.5">
                                    {c.provider_name} · <code className="bg-slate-100 px-1 rounded">{c.model_name}</code>
                                  </div>
                                </div>
                              </div>
                              <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                {testResult?.id === c.id && (
                                  <span className={`text-xs px-2 py-1 rounded mr-2 ${testResult.status === "success" ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}`}>
                                    {testResult.status === "success" ? "✓ 成功" : testResult.message}
                                  </span>
                                )}
                                <button onClick={() => handleTest(c.id)} disabled={testingId === c.id} className="p-1.5 hover:bg-slate-100 rounded" title="测试">
                                  {testingId === c.id ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 text-slate-400" />}
                                </button>
                                {!c.is_active && <button onClick={() => handleActivate(c.id)} className="p-1.5 hover:bg-emerald-50 rounded" title="激活"><Check className="w-4 h-4 text-slate-400 hover:text-emerald-600" /></button>}
                                <button onClick={() => { setEditingConfig(c); setShowConfigModal(true); }} className="p-1.5 hover:bg-blue-50 rounded" title="编辑"><Edit className="w-4 h-4 text-slate-400 hover:text-blue-600" /></button>
                                <button onClick={() => handleDeleteConfig(c.id)} className="p-1.5 hover:bg-red-50 rounded" title="删除"><Trash2 className="w-4 h-4 text-slate-400 hover:text-red-600" /></button>
                              </div>
                            </div>
                          ))}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              );
            })}
          </div>
        )}

        {/* Providers Tab */}
        {activeTab === "providers" && (
          <div className="p-4">
            {providers.length === 0 ? (
              <div className="py-12 text-center">
                <Building2 className="w-12 h-12 text-slate-300 mx-auto mb-3" />
                <p className="text-slate-500">暂无厂商配置</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {providers.map(p => (
                  <div key={p.id} className="border border-slate-200 rounded-lg p-4 hover:border-slate-300 transition-colors group">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-slate-800 rounded-lg flex items-center justify-center text-white">
                          <Server className="w-5 h-5" />
                        </div>
                        <div>
                          <h3 className="font-medium text-slate-900">{p.name}</h3>
                          <p className="text-xs text-slate-500">{providerTypes.find(t => t.value === p.provider_type)?.label}</p>
                        </div>
                      </div>
                      <span className={`text-xs px-2 py-0.5 rounded-full ${p.is_active ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"}`}>
                        {p.is_active ? "启用" : "禁用"}
                      </span>
                    </div>
                    {p.base_url && (
                      <div className="flex items-center gap-2 text-xs text-slate-500 mb-2">
                        <Globe className="w-3.5 h-3.5" />
                        <code className="truncate flex-1">{p.base_url}</code>
                      </div>
                    )}
                    {p.api_key && (
                      <div className="flex items-center gap-2 text-xs text-slate-500 mb-3">
                        <Key className="w-3.5 h-3.5" />
                        <code>••••••{p.api_key.slice(-4)}</code>
                      </div>
                    )}
                    <div className="flex justify-end gap-1 pt-2 border-t border-slate-100 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button onClick={() => { setEditingProvider(p); setShowProviderModal(true); }} className="p-1.5 hover:bg-blue-50 rounded"><Edit className="w-4 h-4 text-slate-400 hover:text-blue-600" /></button>
                      <button onClick={() => handleDeleteProvider(p.id)} className="p-1.5 hover:bg-red-50 rounded"><Trash2 className="w-4 h-4 text-slate-400 hover:text-red-600" /></button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Modals */}
      {typeof document !== 'undefined' && createPortal(
        <>
          <ProviderModal show={showProviderModal} provider={editingProvider} providerTypes={providerTypes}
            onClose={() => setShowProviderModal(false)}
            onSave={async (d) => { editingProvider ? await updateProvider(editingProvider.id, d) : await createProvider(d); setShowProviderModal(false); await loadData(); }} />
          <ConfigModal show={showConfigModal} config={editingConfig} providers={providers} modelTypes={modelTypes}
            onClose={() => setShowConfigModal(false)}
            onSave={async (d) => { editingConfig ? await updateModelConfig(editingConfig.id, d) : await createModelConfig(d); setShowConfigModal(false); await loadData(); }} />
        </>,
        document.body
      )}
    </div>
  );
}

// Provider Modal
function ProviderModal({ show, provider, providerTypes, onClose, onSave }: {
  show: boolean; provider: ModelProvider | null; providerTypes: ProviderTypeInfo[];
  onClose: () => void; onSave: (d: Partial<ModelProvider>) => Promise<void>;
}) {
  const [form, setForm] = useState<Partial<ModelProvider>>({ name: "", provider_type: "openai", api_key: "", base_url: "", is_active: true });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setForm(provider || { name: "", provider_type: "openai", api_key: "", base_url: "", is_active: true });
  }, [provider, show]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving(true);
    try { await onSave(form); } catch (err: any) { alert(err.message); }
    finally { setSaving(false); }
  };

  if (!show) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50" onClick={onClose} />
      <div className="relative bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="font-semibold text-slate-900">{provider ? "编辑厂商" : "添加厂商"}</h3>
          <button onClick={onClose} className="p-1 hover:bg-slate-100 rounded"><X className="w-5 h-5 text-slate-400" /></button>
        </div>
        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">厂商名称 *</label>
            <input type="text" value={form.name || ""} onChange={e => setForm({ ...form, name: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">协议类型 *</label>
            <select value={form.provider_type || "openai"} onChange={e => setForm({ ...form, provider_type: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white">
              {providerTypes.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">API密钥</label>
            <input type="password" value={form.api_key || ""} onChange={e => setForm({ ...form, api_key: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 font-mono" placeholder="sk-..." />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">API基础URL</label>
            <input type="text" value={form.base_url || ""} onChange={e => setForm({ ...form, base_url: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 font-mono text-sm" placeholder="https://api.openai.com/v1" />
          </div>
          {form.provider_type === "azure" && (
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">API版本</label>
              <input type="text" value={form.api_version || ""} onChange={e => setForm({ ...form, api_version: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500" placeholder="2024-02-15-preview" />
            </div>
          )}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">描述</label>
            <textarea value={form.description || ""} onChange={e => setForm({ ...form, description: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none" rows={2} />
          </div>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={form.is_active ?? true} onChange={e => setForm({ ...form, is_active: e.target.checked })} className="rounded border-slate-300 text-blue-600" />
            <span className="text-sm text-slate-700">启用此厂商</span>
          </label>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg">取消</button>
            <button type="submit" disabled={saving} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2">
              {saving && <Loader2 className="w-4 h-4 animate-spin" />} 保存
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// Config Modal
function ConfigModal({ show, config, providers, modelTypes, onClose, onSave }: {
  show: boolean; config: ModelConfig | null; providers: ModelProvider[]; modelTypes: ModelTypeInfo[];
  onClose: () => void; onSave: (d: Partial<ModelConfig>) => Promise<void>;
}) {
  const [form, setForm] = useState<Partial<ModelConfig>>({ name: "", model_type: "llm", provider_id: 0, model_name: "", max_tokens: 4096, temperature: "0.7", is_active: false });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setForm(config || { name: "", model_type: "llm", provider_id: providers[0]?.id || 0, model_name: "", max_tokens: 4096, temperature: "0.7", is_active: false });
  }, [config, show, providers]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving(true);
    try { await onSave(form); } catch (err: any) { alert(err.message); }
    finally { setSaving(false); }
  };

  const isLLM = ["llm", "reasoning", "vl"].includes(form.model_type || "");

  if (!show) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50" onClick={onClose} />
      <div className="relative bg-white rounded-xl shadow-xl w-full max-w-md max-h-[90vh] overflow-hidden flex flex-col">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between flex-shrink-0">
          <h3 className="font-semibold text-slate-900">{config ? "编辑配置" : "添加配置"}</h3>
          <button onClick={onClose} className="p-1 hover:bg-slate-100 rounded"><X className="w-5 h-5 text-slate-400" /></button>
        </div>
        <form onSubmit={handleSubmit} className="p-5 space-y-4 overflow-y-auto flex-1">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">配置名称 *</label>
              <input type="text" value={form.name || ""} onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">模型类型 *</label>
              <select value={form.model_type || "llm"} onChange={e => setForm({ ...form, model_type: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white">
                {modelTypes.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">选择厂商 *</label>
            {providers.filter(p => p.is_active).length === 0 ? (
              <div className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-700 text-sm">
                <AlertCircle className="w-4 h-4" /> 请先添加厂商
              </div>
            ) : (
              <select value={form.provider_id || ""} onChange={e => setForm({ ...form, provider_id: Number(e.target.value) })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white" required>
                <option value="">请选择</option>
                {providers.filter(p => p.is_active).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">模型名称 *</label>
            <input type="text" value={form.model_name || ""} onChange={e => setForm({ ...form, model_name: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 font-mono text-sm" placeholder="qwen-max" required />
          </div>
          {isLLM && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">最大Token</label>
                <input type="number" value={form.max_tokens || 4096} onChange={e => setForm({ ...form, max_tokens: Number(e.target.value) })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">温度</label>
                <input type="text" value={form.temperature || "0.7"} onChange={e => setForm({ ...form, temperature: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500" />
              </div>
            </div>
          )}
          {form.model_type === "embedding" && (
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">嵌入维度</label>
              <input type="number" value={form.embedding_dims || ""} onChange={e => setForm({ ...form, embedding_dims: Number(e.target.value) || undefined })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500" placeholder="1536" />
            </div>
          )}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">描述</label>
            <textarea value={form.description || ""} onChange={e => setForm({ ...form, description: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none" rows={2} />
          </div>
          <label className="flex items-center gap-2 p-3 bg-emerald-50 rounded-lg">
            <input type="checkbox" checked={form.is_active ?? false} onChange={e => setForm({ ...form, is_active: e.target.checked })} className="rounded border-emerald-300 text-emerald-600" />
            <span className="text-sm text-emerald-700 font-medium">立即激活</span>
          </label>
        </form>
        <div className="px-5 py-4 border-t border-slate-200 flex justify-end gap-3 flex-shrink-0 bg-slate-50">
          <button type="button" onClick={onClose} className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg">取消</button>
          <button onClick={handleSubmit} disabled={saving} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2">
            {saving && <Loader2 className="w-4 h-4 animate-spin" />} 保存
          </button>
        </div>
      </div>
    </div>
  );
}
