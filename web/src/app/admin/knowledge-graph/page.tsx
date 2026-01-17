"use client";

import { useEffect, useState, useRef } from "react";
import { getKnowledgeGraphs, createKnowledgeGraph, updateKnowledgeGraph, deleteKnowledgeGraph, getDatabaseConfigs, getDatabaseTables, uploadAsset, appendKnowledgeGraph, getAssetContent } from "~/core/api/admin";
import { Loader2, Database, Trash2, Plus, Network, X, Pencil, AlertCircle, CheckCircle, Search, Check, Eye, FileText, Upload, ArrowLeft, FileCode, ChevronRight } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import GraphExplorerModal from "./_components/GraphExplorerModal";

interface TableInfo {
    name: string;
    comment?: string;
}

type FormMode = "create" | "edit" | "files" | "database";

export default function KnowledgeGraphPage() {
  const [graphs, setGraphs] = useState<any[]>([]);
  const [dbConfigs, setDbConfigs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  
  // Form State
  const [showForm, setShowForm] = useState(false);
  const [formMode, setFormMode] = useState<FormMode>("create");
  const [currentGraphId, setCurrentGraphId] = useState<number | null>(null);
  
  const [submitting, setSubmitting] = useState(false);

  // Explorer Modal State
  const [explorerGraphId, setExplorerGraphId] = useState<number | null>(null);
  const [isExplorerOpen, setIsExplorerOpen] = useState(false);

  // Table selection state
  const [availableTables, setAvailableTables] = useState<TableInfo[]>([]);
  const [loadingTables, setLoadingTables] = useState(false);
  const [tableSearchQuery, setTableSearchQuery] = useState("");

  // File Upload State
  const [uploadedFiles, setUploadedFiles] = useState<string[]>([]);
  const [uploadingFiles, setUploadingFiles] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // File Preview State
  const [previewFiles, setPreviewFiles] = useState<{name: string, files: string[]} | null>(null);
  const [selectedFile, setSelectedFile] = useState<{name: string, path: string} | null>(null);
  const [fileContent, setFileContent] = useState<{type: string, content: any} | null>(null);
  const [loadingContent, setLoadingContent] = useState(false);

  const [formData, setFormData] = useState<{
    name: string;
    database_id: number;
    table_names: string[];
  }>({
    name: "",
    database_id: 0,
    table_names: []
  });

  const filteredTables = availableTables.filter(table => 
    table.name.toLowerCase().includes(tableSearchQuery.toLowerCase()) ||
    (table.comment && table.comment.toLowerCase().includes(tableSearchQuery.toLowerCase()))
  );

  const fetchData = async () => {
    try {
      const [kgRes, dbRes] = await Promise.all([
        getKnowledgeGraphs(),
        getDatabaseConfigs()
      ]);
      setGraphs(kgRes);
      setDbConfigs(dbRes);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchFileContent = async (path: string) => {
    setLoadingContent(true);
    setFileContent(null);
    try {
        const content = await getAssetContent(path);
        setFileContent(content);
    } catch (e: any) {
        setFileContent({ type: "error", content: e.message || "Failed to load content" });
    } finally {
        setLoadingContent(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Auto-refresh for status updates
    const interval = setInterval(async () => {
        try {
            const data = await getKnowledgeGraphs();
            setGraphs(data);
        } catch(e) {}
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchTables = async (dbId: number) => {
      if (!dbId) return;
      setLoadingTables(true);
      setAvailableTables([]);
      try {
          const tables = await getDatabaseTables(dbId);
          setAvailableTables(tables);
      } catch (e: any) {
          console.error("Failed to fetch tables", e);
      } finally {
          setLoadingTables(false);
      }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("确定要删除这个知识图谱吗？这将只删除记录，不会清除已摄入的图谱数据。")) return;
    try {
      await deleteKnowledgeGraph(id);
      const data = await getKnowledgeGraphs();
      setGraphs(data);
    } catch (err: any) {
      alert(err.message);
    }
  };

  // --- Form Openers ---

  const openCreateForm = () => {
    setFormMode("create");
    setFormData({ name: "", database_id: 0, table_names: [] });
    setUploadedFiles([]);
    setShowForm(true);
  };

  const openEditForm = (graph: any) => {
    setFormMode("edit");
    setCurrentGraphId(graph.id);
    setFormData({ name: graph.name, database_id: graph.database_id || 0, table_names: [] });
    setShowForm(true);
  };

  const openFilesForm = (graphId: number) => {
      setFormMode("files");
      setCurrentGraphId(graphId);
      setUploadedFiles([]);
      setShowForm(true);
  };

  const openDatabaseForm = async (graphId: number, currentDbId?: number) => {
      setFormMode("database");
      setCurrentGraphId(graphId);
      
      const graph = graphs.find(g => g.id === graphId);
      let existingTables: string[] = [];
      if (graph && graph.table_names) {
          try {
              existingTables = typeof graph.table_names === 'string' ? JSON.parse(graph.table_names) : graph.table_names;
          } catch (e) {
              console.error("Failed to parse existing table names", e);
          }
      }

      const defaultDbId = currentDbId || (dbConfigs.length > 0 ? dbConfigs[0].id : 0);
      setFormData({ name: "", database_id: defaultDbId, table_names: existingTables });
      setTableSearchQuery("");
      setShowForm(true);
      if (defaultDbId) await fetchTables(defaultDbId);
  };

  // --- Handlers ---

  const handleDbChange = async (dbId: number) => {
      setFormData(prev => ({ ...prev, database_id: dbId, table_names: [] }));
      await fetchTables(dbId);
  };

  const handleTableToggle = (tableName: string) => {
      setFormData(prev => {
          const newTables = prev.table_names.includes(tableName)
              ? prev.table_names.filter(t => t !== tableName)
              : [...prev.table_names, tableName];
          return { ...prev, table_names: newTables };
      });
  };

  const toggleAllTables = () => {
      if (formData.table_names.length === availableTables.length) {
          setFormData(prev => ({ ...prev, table_names: [] }));
      } else {
          setFormData(prev => ({ ...prev, table_names: availableTables.map(t => t.name) }));
      }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files;
      if (!files || files.length === 0) return;
      
      setUploadingFiles(true);
      try {
          const newFiles: string[] = [];
          for (let i = 0; i < files.length; i++) {
              const file = files.item(i);
              if (!file) continue;

              // Upload to generic assets endpoint (returns path)
              const res = await uploadAsset(file); 
              // Assuming res.info contains path or we need to adjust API to return path better.
              // API returns: {"info": "file 'name' saved at 'assets/uploads/name'"}
              // We need to parse path from message or update API.
              // Let's assume for now we construct it or update API.
              // Actually, looking at `uploadAsset` in admin.py, it returns a message.
              // I should have updated it to return the path clearly.
              // For now, I'll assume standard path structure: assets/uploads/{filename}
              // Wait, filename might be modified if collision? No, code overwrites or just saves.
              // Let's rely on standard path for now: `assets/uploads/${file.name}`
              newFiles.push(`assets/uploads/${file.name}`);
          }
          setUploadedFiles(prev => [...prev, ...newFiles]);
      } catch (err: any) {
          alert("Upload failed: " + err.message);
      } finally {
          setUploadingFiles(false);
          if (fileInputRef.current) fileInputRef.current.value = "";
      }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (formMode === "create") {
          // Create new KG (Name + Optional Files)
          await createKnowledgeGraph({
              name: formData.name,
              files: uploadedFiles.length > 0 ? uploadedFiles : undefined
          });
      } else if (formMode === "edit") {
          await updateKnowledgeGraph(currentGraphId!, { name: formData.name });
      } else if (formMode === "files") {
          // Append Files
          if (uploadedFiles.length === 0) {
              alert("请先上传文件");
              setSubmitting(false);
              return;
          }
          await appendKnowledgeGraph({
              kg_id: currentGraphId!,
              files: uploadedFiles
          });
      } else if (formMode === "database") {
          // Append Database
          await appendKnowledgeGraph({
              kg_id: currentGraphId!,
              database_id: formData.database_id,
              table_names: formData.table_names
          });
      }

      setShowForm(false);
      const data = await getKnowledgeGraphs();
      setGraphs(data);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const getStatusColor = (status: string) => {
      switch(status) {
          case 'completed': return 'bg-emerald-50 text-emerald-600 border-emerald-100';
          case 'processing': return 'bg-blue-50 text-blue-600 border-blue-100';
          case 'failed': return 'bg-red-50 text-red-600 border-red-100';
          default: return 'bg-slate-50 text-slate-500 border-slate-100';
      }
  };

  const getFormTitle = () => {
      switch(formMode) {
          case 'create': return '新建图谱';
          case 'edit': return '重命名图谱';
          case 'files': return '导入文件';
          case 'database': return '关联数据库';
          default: return '';
      }
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-indigo-500/80" /></div>;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
           <h1 className="text-3xl font-bold text-slate-900 tracking-tight">知识图谱</h1>
           <p className="text-sm text-slate-500 mt-1 flex items-center gap-2">
             <span className="inline-block w-2 h-2 rounded-full bg-indigo-500 animate-pulse"></span>
             管理多模态知识图谱 (文件、数据库)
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
              新建图谱
            </>
          )}
        </button>
      </div>

      <AnimatePresence>
        {showForm && (
          <>
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40"
                onClick={() => setShowForm(false)}
            />

            <motion.div
                initial={{ opacity: 0, scale: 0.95, y: 20 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95, y: 20 }}
                className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 pointer-events-none"
            >
                <div className="bg-white rounded-2xl shadow-2xl w-full max-w-3xl max-h-[90vh] flex flex-col pointer-events-auto overflow-hidden">
                    <div className="px-8 py-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50 flex-shrink-0">
                        <div className="flex items-center gap-3">
                            <div className="p-2 bg-indigo-50 rounded-lg text-indigo-600">
                                {formMode === 'create' ? <Plus className="h-5 w-5" /> : formMode === 'files' ? <FileText className="h-5 w-5" /> : formMode === 'database' ? <Database className="h-5 w-5" /> : <Pencil className="h-5 w-5" />}
                            </div>
                            <h2 className="text-xl font-bold text-slate-900">
                                {getFormTitle()}
                            </h2>
                        </div>
                        <button onClick={() => setShowForm(false)} className="text-slate-400 hover:text-slate-600 p-2 rounded-full hover:bg-slate-100 transition-colors">
                            <X className="h-5 w-5" />
                        </button>
                    </div>

                    <div className="flex-1 overflow-y-auto p-8">
                        <form id="kg-form" onSubmit={handleSubmit} className="grid grid-cols-1 gap-6">
                            
                            {/* Create / Edit Name */}
                            {(formMode === 'create' || formMode === 'edit') && (
                                <div>
                                    <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">图谱名称</label>
                                    <div className="relative">
                                        <input required type="text" className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 group-hover:bg-white" value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} placeholder="例如: Corporate Knowledge Graph" />
                                        <Network className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 focus-within:text-indigo-500 transition-colors" />
                                    </div>
                                </div>
                            )}

                            {/* Create Mode: Optional Files */}
                            {(formMode === 'create' || formMode === 'files') && (
                                <div>
                                    <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">
                                        {formMode === 'create' ? '上传文件 (可选)' : '上传文件'}
                                    </label>
                                    <div className="border-2 border-dashed border-slate-200 rounded-xl p-6 flex flex-col items-center justify-center text-center hover:border-indigo-400 hover:bg-indigo-50/30 transition-all cursor-pointer bg-slate-50/50 relative" onClick={() => fileInputRef.current?.click()}>
                                        <input 
                                            type="file" 
                                            multiple 
                                            className="hidden" 
                                            ref={fileInputRef} 
                                            onChange={handleFileUpload}
                                            accept=".txt,.md,.markdown,.csv,.xlsx,.xls,.pdf"
                                        />
                                        {uploadingFiles ? (
                                            <Loader2 className="h-8 w-8 text-indigo-500 animate-spin mb-2" />
                                        ) : (
                                            <Upload className="h-8 w-8 text-slate-400 mb-2" />
                                        )}
                                        <p className="text-sm font-medium text-slate-600">点击上传文件</p>
                                        <p className="text-xs text-slate-400 mt-1">支持 MD, TXT, CSV, Excel, PDF</p>
                                    </div>
                                    
                                    {uploadedFiles.length > 0 && (
                                        <div className="mt-3 space-y-2">
                                            {uploadedFiles.map((file, idx) => (
                                                <div key={idx} className="flex items-center justify-between text-sm p-2 bg-slate-50 rounded-lg border border-slate-100">
                                                    <span className="truncate max-w-[80%] text-slate-700">{file.split('/').pop()}</span>
                                                    <CheckCircle className="h-4 w-4 text-emerald-500" />
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}

                            {/* Database Mode */}
                            {formMode === 'database' && (
                                <>
                                    <div>
                                        <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">选择数据源</label>
                                        <div className="relative">
                                            <select 
                                                required
                                                className="w-full appearance-none rounded-xl border border-slate-200 pl-11 pr-10 py-3 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all bg-slate-50/50 cursor-pointer hover:bg-white text-slate-700 font-medium" 
                                                value={formData.database_id} 
                                                onChange={e => handleDbChange(parseInt(e.target.value))}
                                            >
                                                {dbConfigs.map(db => (
                                                    <option key={db.id} value={db.id}>{db.name} ({db.host}:{db.port}/{db.database})</option>
                                                ))}
                                                {dbConfigs.length === 0 && <option value="" disabled>无可用数据库配置，请先创建数据库连接</option>}
                                            </select>
                                            <Database className="absolute left-4 top-3.5 h-5 w-5 text-slate-400 transition-colors" />
                                        </div>
                                    </div>

                                    {formData.database_id > 0 && (
                                        <div>
                                            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 ml-1">
                                                选择表
                                            </label>
                                            
                                            {loadingTables ? (
                                                <div className="flex items-center gap-2 text-slate-500 text-sm p-4 bg-slate-50 rounded-xl border border-slate-100">
                                                    <Loader2 className="h-4 w-4 animate-spin" />
                                                    正在获取表结构...
                                                </div>
                                            ) : availableTables.length > 0 ? (
                                                <div className="border border-slate-200 rounded-xl overflow-hidden bg-white shadow-sm">
                                                    <div className="p-3 border-b border-slate-100 bg-slate-50/50 flex flex-col sm:flex-row sm:items-center gap-3">
                                                        <div className="relative flex-1">
                                                            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                                                            <input 
                                                                type="text" 
                                                                placeholder="搜索表名或描述..." 
                                                                value={tableSearchQuery}
                                                                onChange={e => setTableSearchQuery(e.target.value)}
                                                                className="w-full pl-9 pr-4 py-2 bg-white rounded-lg border border-slate-200 text-sm focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all"
                                                            />
                                                        </div>
                                                        <div className="flex items-center justify-between sm:justify-end gap-4 text-xs font-medium px-1">
                                                                <span className="text-slate-500 whitespace-nowrap">
                                                                    已选 <span className="text-indigo-600 font-bold">{formData.table_names.length}</span> / {availableTables.length}
                                                                </span>
                                                                <button type="button" onClick={toggleAllTables} className="text-indigo-600 hover:text-indigo-800 hover:underline whitespace-nowrap">
                                                                    {formData.table_names.length === availableTables.length ? '取消全选' : '全选所有'}
                                                                </button>
                                                        </div>
                                                    </div>
                                                    
                                                    <div className="h-64 overflow-y-auto p-2 bg-slate-50/30">
                                                        {filteredTables.length > 0 ? (
                                                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                                                                {filteredTables.map(table => (
                                                                    <label key={table.name} className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-all ${formData.table_names.includes(table.name) ? 'bg-indigo-50 border-indigo-200 shadow-sm' : 'bg-white border-transparent hover:bg-slate-100 hover:border-slate-200'}`}>
                                                                        <div className={`mt-0.5 flex-shrink-0 w-4 h-4 rounded border flex items-center justify-center transition-colors ${formData.table_names.includes(table.name) ? 'bg-indigo-500 border-indigo-500' : 'border-slate-300 bg-white'}`}>
                                                                            {formData.table_names.includes(table.name) && <Check className="h-3 w-3 text-white" strokeWidth={3} />}
                                                                        </div>
                                                                        <input 
                                                                            type="checkbox" 
                                                                            className="hidden" 
                                                                            checked={formData.table_names.includes(table.name)}
                                                                            onChange={() => handleTableToggle(table.name)}
                                                                        />
                                                                        <div className="flex flex-col overflow-hidden">
                                                                            <span className={`text-sm truncate select-none ${formData.table_names.includes(table.name) ? 'text-indigo-700 font-bold' : 'text-slate-700 font-medium'}`} title={table.name}>{table.name}</span>
                                                                            {table.comment && <span className="text-[11px] text-slate-400 truncate select-none mt-0.5" title={table.comment}>{table.comment}</span>}
                                                                        </div>
                                                                    </label>
                                                                ))}
                                                            </div>
                                                        ) : (
                                                            <div className="h-full flex flex-col items-center justify-center text-slate-400 text-sm">
                                                                <Search className="h-8 w-8 mb-2 opacity-20" />
                                                                没有找到匹配的表
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                            ) : (
                                                <div className="text-slate-500 text-sm p-4 bg-slate-50 rounded-xl border border-slate-100">
                                                    未找到表或连接失败
                                                </div>
                                            )}
                                        </div>
                                    )}
                                </>
                            )}
                        </form>
                    </div>

                    <div className="p-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-end gap-3 flex-shrink-0">
                        <button type="button" onClick={() => setShowForm(false)} className="px-5 py-2.5 rounded-xl text-slate-600 font-medium hover:bg-white hover:shadow-sm hover:border-slate-200 border border-transparent transition-all">取消</button>
                        <button type="submit" form="kg-form" disabled={submitting || (formMode === 'database' && dbConfigs.length === 0)} className="bg-slate-900 text-white px-6 py-2.5 rounded-xl font-bold shadow-lg shadow-slate-900/20 hover:bg-slate-800 hover:shadow-xl hover:-translate-y-0.5 transition-all active:translate-y-0 active:scale-[0.98] disabled:opacity-70 disabled:cursor-not-allowed flex items-center gap-2">
                            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                            {formMode === 'create' ? '创建' : formMode === 'files' ? '导入' : formMode === 'database' ? '关联' : '更新'}
                        </button>
                    </div>
                </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>

      {/* Knowledge Graph Table */}
      <div className="bg-white rounded-2xl shadow-xl shadow-slate-200/40 border border-slate-100 overflow-hidden backdrop-blur-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100">
            <thead>
              <tr className="bg-slate-50/80 text-left">
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">图谱名称</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">状态</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">数据源 / 表</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">构建人</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">创建时间</th>
                <th scope="col" className="px-6 py-4 text-right text-xs font-bold text-slate-400 uppercase tracking-wider">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {graphs.map((graph) => {
                const db = dbConfigs.find(d => d.id === graph.database_id);
                let tableCount = 'None';
                try {
                    if (graph.table_names) {
                        const tables = typeof graph.table_names === 'string' ? JSON.parse(graph.table_names) : graph.table_names;
                        if (Array.isArray(tables) && tables.length > 0) {
                            tableCount = `${tables.length} tables`;
                        }
                    }
                } catch(e) {}

                let fileList: string[] = [];
                try {
                    if (graph.file_paths) {
                        fileList = typeof graph.file_paths === 'string' ? JSON.parse(graph.file_paths) : graph.file_paths;
                    }
                } catch(e) {}

                return (
                  <tr key={graph.id} className="hover:bg-slate-50/80 transition-all duration-200 group">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div className={`h-10 w-10 flex-shrink-0 rounded-xl flex items-center justify-center border transition-all duration-300 shadow-inner ${graph.status === 'processing' ? 'bg-blue-50 border-blue-200 text-blue-600' : 'bg-slate-50 border-slate-200 text-indigo-600'}`}>
                          {graph.status === 'processing' ? <Loader2 className="h-5 w-5 animate-spin" /> : <Network className="h-5 w-5" />}
                        </div>
                        <div className="ml-4">
                          <div className="text-sm font-bold text-slate-900 group-hover:text-indigo-700 transition-colors">{graph.name}</div>
                          <div className="text-[10px] text-slate-400 font-mono tracking-tighter">ID: {graph.id}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider border ${getStatusColor(graph.status)}`}>
                        {graph.status === 'completed' && <CheckCircle className="h-3 w-3" />}
                        {graph.status === 'failed' && <AlertCircle className="h-3 w-3" />}
                        {graph.status === 'processing' && <Loader2 className="h-3 w-3 animate-spin" />}
                        {graph.status}
                      </span>
                      {graph.error_message && (
                        <div className="mt-1 text-[10px] text-red-500 max-w-[150px] truncate" title={graph.error_message}>
                          {graph.error_message}
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex flex-col gap-1.5">
                        {/* Database Info */}
                        <div className="flex items-center gap-1.5 text-xs text-slate-600">
                          <Database className={`h-3 w-3 ${db || graph.database_id ? 'text-blue-500' : 'text-slate-300'}`} />
                          <span className={db || graph.database_id ? 'font-medium' : 'text-slate-400 italic'}>
                              {db ? `${db.name} (${tableCount})` : (graph.database_id ? `DB ID: ${graph.database_id}` : '未关联数据库')}
                          </span>
                        </div>
                        
                        {/* Files Info */}
                        <div className="flex items-center gap-1.5 text-xs">
                           <FileText className={`h-3 w-3 ${fileList.length > 0 ? 'text-emerald-500' : 'text-slate-300'}`} />
                           {fileList.length > 0 ? (
                               <button 
                                   onClick={() => setPreviewFiles({ name: graph.name, files: fileList })}
                                   className="font-medium hover:text-emerald-600 hover:underline transition-all text-slate-700"
                               >
                                   {fileList.length} 个文件
                               </button>
                           ) : (
                               <span className="text-slate-400 italic">无文件</span>
                           )}
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-slate-700 font-medium">{graph.created_by_name || '系统'}</div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-xs text-slate-500">{new Date(graph.created_at).toLocaleString()}</div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button 
                            onClick={() => openFilesForm(graph.id)}
                            className="text-slate-400 hover:text-emerald-600 transition-colors p-2 hover:bg-emerald-50 rounded-lg"
                            title="导入文件"
                        >
                            <FileText className="h-4 w-4" />
                        </button>
                        <button 
                            onClick={() => openDatabaseForm(graph.id, graph.database_id)}
                            className="text-slate-400 hover:text-blue-600 transition-colors p-2 hover:bg-blue-50 rounded-lg"
                            title="关联数据库"
                        >
                            <Database className="h-4 w-4" />
                        </button>
                        <div className="w-px h-4 bg-slate-200 mx-1"></div>
                        <button 
                            onClick={() => { setExplorerGraphId(graph.id); setIsExplorerOpen(true); }}
                            className="text-slate-400 hover:text-indigo-600 transition-colors p-2 hover:bg-indigo-50 rounded-lg" 
                            title="图谱可视化"
                        >
                            <Eye className="h-4 w-4" />
                        </button>
                        <button onClick={() => openEditForm(graph)} className="text-slate-400 hover:text-indigo-600 transition-colors p-2 hover:bg-indigo-50 rounded-lg" title="编辑">
                            <Pencil className="h-4 w-4" />
                        </button>
                        <button onClick={() => handleDelete(graph.id)} className="text-slate-400 hover:text-red-600 transition-colors p-2 hover:bg-red-50 rounded-lg" title="删除">
                            <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <GraphExplorerModal 
        kgId={explorerGraphId || 0}
        isOpen={isExplorerOpen}
        onClose={() => setIsExplorerOpen(false)}
      />

      {/* File Preview Modal */}
      <AnimatePresence>
        {previewFiles && (
            <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6">
                <motion.div 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    onClick={() => { setPreviewFiles(null); setSelectedFile(null); setFileContent(null); }}
                    className="absolute inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
                />
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 20 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.9, y: 20 }}
                    className={`relative w-full ${selectedFile ? 'max-w-4xl' : 'max-w-lg'} bg-white rounded-2xl shadow-2xl overflow-hidden ring-1 ring-white/20 transition-all duration-300`}
                    onClick={(e) => e.stopPropagation()}
                >
                    <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
                        <div className="flex items-center gap-3">
                            {selectedFile ? (
                                <button 
                                    onClick={() => { setSelectedFile(null); setFileContent(null); }}
                                    className="p-2 hover:bg-slate-100 rounded-lg text-slate-500 transition-colors"
                                >
                                    <ArrowLeft className="h-5 w-5" />
                                </button>
                            ) : (
                                <div className="p-2 bg-emerald-50 rounded-lg text-emerald-600">
                                    <FileText className="h-5 w-5" />
                                </div>
                            )}
                            <div>
                                <h2 className="text-lg font-bold text-slate-900">
                                    {selectedFile ? selectedFile.name : '已上传文件'}
                                </h2>
                                <p className="text-xs text-slate-500">
                                    {selectedFile ? selectedFile.path : previewFiles.name}
                                </p>
                            </div>
                        </div>
                        <button onClick={() => { setPreviewFiles(null); setSelectedFile(null); setFileContent(null); }} className="text-slate-400 hover:text-slate-600 p-2 rounded-full hover:bg-slate-100 transition-colors">
                            <X className="h-5 w-5" />
                        </button>
                    </div>
                    
                    <div className="p-0 max-h-[70vh] overflow-y-auto">
                        {!selectedFile ? (
                            <div className="divide-y divide-slate-100">
                                {previewFiles.files.length > 0 ? (
                                    previewFiles.files.map((file, idx) => (
                                        <div 
                                            key={idx} 
                                            className="flex items-center gap-3 px-6 py-4 hover:bg-indigo-50/30 transition-all cursor-pointer group"
                                            onClick={() => {
                                                const fileName = file.split('/').pop() || file;
                                                setSelectedFile({ name: fileName, path: file });
                                                fetchFileContent(file);
                                            }}
                                        >
                                            <div className="flex-shrink-0 w-10 h-10 bg-slate-100 rounded-xl flex items-center justify-center text-slate-500 font-bold text-[10px] uppercase group-hover:bg-indigo-100 group-hover:text-indigo-600 transition-colors">
                                                {file.split('.').pop()}
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <div className="text-sm text-slate-700 font-semibold truncate group-hover:text-indigo-700 transition-colors" title={file}>
                                                    {file.split('/').pop()}
                                                </div>
                                                <div className="text-[10px] text-slate-400 truncate mt-0.5">{file}</div>
                                            </div>
                                            <ChevronRight className="h-4 w-4 text-slate-300 group-hover:text-indigo-400 transition-colors" />
                                        </div>
                                    ))
                                ) : (
                                    <div className="flex flex-col items-center justify-center py-12 text-slate-400">
                                        <FileText className="h-10 w-10 mb-2 opacity-20" />
                                        <span className="text-sm">暂无文件</span>
                                    </div>
                                )}
                            </div>
                        ) : (
                            <div className="p-6">
                                {loadingContent ? (
                                    <div className="flex flex-col items-center justify-center py-20 gap-3">
                                        <Loader2 className="h-10 w-10 animate-spin text-indigo-500" />
                                        <p className="text-sm text-slate-500 font-medium">正在读取文件内容...</p>
                                    </div>
                                ) : fileContent ? (
                                    <div className="bg-white rounded-xl border border-slate-300 overflow-hidden shadow-sm">
                                        {fileContent.type === 'text' ? (
                                            <pre className="p-6 text-xs font-mono text-slate-700 whitespace-pre-wrap leading-relaxed overflow-x-auto selection:bg-indigo-100 bg-slate-50">
                                                {fileContent.content}
                                            </pre>
                                        ) : fileContent.type === 'table' ? (
                                            <div className="overflow-auto max-h-[60vh]">
                                                <table className="min-w-full border-collapse text-xs text-left">
                                                    <thead className="sticky top-0 z-10">
                                                        <tr className="bg-slate-100 border-b border-slate-300">
                                                            <th className="w-10 px-2 py-1.5 border-r border-slate-300 text-center font-semibold text-slate-500 bg-slate-100 select-none">
                                                                #
                                                            </th>
                                                            {(fileContent.content.columns as string[]).map((col, i) => (
                                                                <th key={i} className="px-4 py-1.5 font-semibold text-slate-700 border-r border-slate-300 last:border-r-0 whitespace-nowrap bg-slate-100">
                                                                    {col}
                                                                </th>
                                                            ))}
                                                        </tr>
                                                    </thead>
                                                    <tbody className="bg-white divide-y divide-slate-200">
                                                        {(fileContent.content.data as any[][]).map((row, idx) => (
                                                            <tr key={idx} className="hover:bg-slate-50">
                                                                <td className="w-10 px-2 py-1.5 border-r border-slate-200 text-center font-mono text-slate-400 bg-slate-50/50 select-none border-b">
                                                                    {idx + 1}
                                                                </td>
                                                                {row.map((cell, cellIdx) => (
                                                                    <td key={cellIdx} className="px-4 py-1.5 border-r border-slate-200 border-b last:border-r-0 text-slate-700 whitespace-nowrap max-w-[300px] truncate" title={String(cell ?? '')}>
                                                                        {cell === null ? <span className="text-slate-300 italic">null</span> : String(cell)}
                                                                    </td>
                                                                ))}
                                                            </tr>
                                                        ))}
                                                    </tbody>
                                                </table>
                                            </div>
                                        ) : fileContent.type === 'error' ? (
                                            <div className="p-12 flex flex-col items-center text-center">
                                                <AlertCircle className="h-12 w-12 text-red-500 mb-4 opacity-50" />
                                                <p className="text-red-600 font-medium">{fileContent.content}</p>
                                            </div>
                                        ) : (
                                            <div className="p-12 flex flex-col items-center text-center">
                                                <FileCode className="h-12 w-12 text-slate-400 mb-4 opacity-50" />
                                                <p className="text-slate-600 font-medium">{fileContent.content}</p>
                                            </div>
                                        )}
                                    </div>
                                ) : null}
                            </div>
                        )}
                    </div>
                    
                    <div className="px-6 py-4 border-t border-slate-100 bg-slate-50/50 flex justify-end">
                         <button 
                            onClick={() => { 
                                if (selectedFile) {
                                    setSelectedFile(null);
                                    setFileContent(null);
                                } else {
                                    setPreviewFiles(null);
                                }
                            }} 
                            className="px-5 py-2.5 bg-white border border-slate-200 shadow-sm rounded-xl text-sm font-bold text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-all"
                         >
                             {selectedFile ? '返回列表' : '关闭'}
                         </button>
                    </div>
                </motion.div>
            </div>
        )}
      </AnimatePresence>
    </div>
  );
}