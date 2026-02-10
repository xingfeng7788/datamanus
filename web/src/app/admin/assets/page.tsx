"use client";

import { useEffect, useState } from "react";
import { getAssets, uploadAsset, deleteAsset, getAssetContent } from "~/core/api/admin";
import { Loader2, FileBox, Trash2, Upload, File as FileIcon, Image as ImageIcon, HardDrive, Eye, X, Download } from "lucide-react";
import { createPortal } from "react-dom";
import { motion, AnimatePresence } from "framer-motion";
import { env } from "~/env";

export default function AssetsPage() {
  const [files, setFiles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [previewFile, setPreviewFile] = useState<any>(null);
  const [previewContent, setPreviewContent] = useState<any>(null);
  const [loadingContent, setLoadingContent] = useState(false);

  const fetchFiles = () => {
    getAssets()
      .then(setFiles)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchFiles();
  }, []);

  useEffect(() => {
    if (previewFile && !isImage(previewFile.name)) {
      setLoadingContent(true);
      setPreviewContent(null);
      getAssetContent(previewFile.path)
        .then(setPreviewContent)
        .catch((err) => console.error("Failed to fetch content:", err))
        .finally(() => setLoadingContent(false));
    } else {
      setPreviewContent(null);
    }
  }, [previewFile]);

  const handleDelete = async (path: string) => {
    if (!confirm(`确定要删除 ${path} 吗？`)) return;
    try {
      await deleteAsset(path);
      fetchFiles();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    
    setUploading(true);
    try {
      const file = files[0];
      if (file) {
        await uploadAsset(file);
        fetchFiles();
      }
    } catch (err: any) {
      alert(err.message);
    } finally {
      setUploading(false);
      // reset input
      e.target.value = "";
    }
  };

  const formatSize = (bytes: number) => {
    if (bytes === 0) return "0 B";
    const k = 1024;
    const sizes = ["B", "KB", "MB", "GB", "TB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  const isImage = (name: string) => /\.(jpg|jpeg|png|gif|webp|svg|bmp|ico)$/i.test(name);
  
  const getAssetUrl = (path: string) => {
      const baseUrl = env.NEXT_PUBLIC_API_URL.replace(/\/api$/, "");
      // Remove leading assets/ if it exists to avoid double prefix
      const cleanPath = path.replace(/^(assets\/|\/assets\/)/, "");
      return `${baseUrl}/assets/${cleanPath}`;
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-indigo-500/80" /></div>;

  return (
    <div className="space-y-8">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
           <h1 className="text-3xl font-bold text-slate-900 tracking-tight">静态资源</h1>
           <p className="text-sm text-slate-500 mt-1 flex items-center gap-2">
             <span className="inline-block w-2 h-2 rounded-full bg-purple-500 animate-pulse"></span>
             管理系统上传的图片和文件
           </p>
        </div>
        <div className="relative">
           <input
             type="file"
             id="file-upload"
             className="hidden"
             onChange={handleUpload}
             disabled={uploading}
           />
           <label
             htmlFor="file-upload"
             className={`group flex items-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-slate-900/20 hover:bg-slate-800 transition-all cursor-pointer active:scale-95 hover:shadow-xl ${uploading ? 'opacity-70 cursor-not-allowed' : ''}`}
           >
             {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4 transition-transform group-hover:-translate-y-0.5" />}
             上传文件
           </label>
        </div>
      </div>

      <div className="bg-white rounded-2xl shadow-xl shadow-slate-200/40 border border-slate-100 overflow-hidden backdrop-blur-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100">
            <thead>
              <tr className="bg-slate-50/80 text-left">
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">预览 / 文件名</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">存储路径</th>
                <th scope="col" className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">文件大小</th>
                <th scope="col" className="relative px-6 py-4 text-right text-xs font-bold text-slate-400 uppercase tracking-wider">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {files.map((file) => (
                <tr key={file.path} className="hover:bg-slate-50/80 transition-all duration-200 group">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center gap-4">
                      <div className="h-12 w-12 flex-shrink-0 rounded-xl bg-slate-100 flex items-center justify-center text-slate-400 border border-slate-200 overflow-hidden relative shadow-sm group-hover:scale-105 transition-transform cursor-pointer" onClick={() => setPreviewFile(file)}>
                         {isImage(file.name) ? (
                            <img src={getAssetUrl(file.path)} alt={file.name} className="h-full w-full object-cover" />
                         ) : (
                            <FileIcon className="h-6 w-6" />
                         )}
                         {/* Hover overlay icon */}
                         <div className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                             <Eye className="h-5 w-5 text-white drop-shadow-md" />
                         </div>
                      </div>
                      <div className="flex flex-col">
                        <span className="text-sm font-bold text-slate-900 group-hover:text-indigo-600 transition-colors cursor-pointer" onClick={() => setPreviewFile(file)}>{file.name}</span>
                        <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">{file.name.split('.').pop()} FILE</span>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                      <span className="inline-block px-2 py-1 bg-slate-100 rounded-md text-xs font-mono text-slate-600 border border-slate-200 select-all">
                        {file.path}
                      </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-500">
                    <div className="flex items-center gap-2">
                        <div className="w-8 h-1 bg-slate-100 rounded-full overflow-hidden">
                            <div className="h-full bg-slate-300" style={{ width: Math.min(100, (file.size / 1024 / 1024) * 10) + '%' }}></div>
                        </div>
                        <span className="font-mono text-xs">{formatSize(file.size)}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <div className="flex items-center justify-end gap-2 opacity-80 group-hover:opacity-100 transition-opacity">
                        <button 
                            onClick={() => setPreviewFile(file)}
                            className="text-slate-400 hover:text-indigo-600 transition-colors p-2 hover:bg-indigo-50 rounded-lg group/btn"
                            title="预览"
                        >
                            <Eye className="h-4 w-4 group-hover/btn:scale-110 transition-transform" />
                        </button>
                        <a 
                            href={getAssetUrl(file.path)} 
                            download 
                            className="text-slate-400 hover:text-blue-600 transition-colors p-2 hover:bg-blue-50 rounded-lg group/btn"
                            title="下载"
                        >
                            <Download className="h-4 w-4 group-hover/btn:scale-110 transition-transform" />
                        </a>
                        <button 
                            onClick={() => handleDelete(file.path)} 
                            className="text-slate-400 hover:text-red-600 transition-colors p-2 hover:bg-red-50 rounded-lg group/btn"
                            title="删除"
                        >
                            <Trash2 className="h-4 w-4 group-hover/btn:scale-110 transition-transform" />
                        </button>
                    </div>
                  </td>
                </tr>
              ))}
              {files.length === 0 && (
                  <tr>
                      <td colSpan={4} className="px-6 py-16 text-center">
                          <div className="flex flex-col items-center justify-center gap-4">
                              <div className="h-20 w-20 bg-slate-50 rounded-full flex items-center justify-center border-2 border-dashed border-slate-200">
                                  <FileBox className="h-8 w-8 text-slate-300" />
                              </div>
                              <div>
                                <p className="text-slate-900 font-medium">暂无文件</p>
                                <p className="text-slate-500 text-sm mt-1">点击右上角按钮上传您的第一个文件</p>
                              </div>
                          </div>
                      </td>
                  </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Preview Modal */}
      {typeof document !== 'undefined' && createPortal(
        <AnimatePresence>
            {previewFile && (
                <div className="fixed inset-0 z-[9999] flex items-center justify-center p-4">
                    <motion.div 
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="absolute inset-0 bg-slate-900/80 backdrop-blur-md"
                        onClick={() => setPreviewFile(null)}
                    />
                    <motion.div
                        initial={{ opacity: 0, scale: 0.9, y: 20 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.9, y: 20 }}
                        className="relative bg-white rounded-2xl shadow-2xl max-w-5xl max-h-[90vh] overflow-hidden flex flex-col w-full ring-1 ring-white/10"
                    >
                        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 bg-slate-50/80">
                            <div className="flex items-center gap-3">
                                <div className="p-2 bg-white rounded-lg border border-slate-100 shadow-sm">
                                    {isImage(previewFile.name) ? <ImageIcon className="h-5 w-5 text-indigo-500" /> : <FileIcon className="h-5 w-5 text-slate-500" />}
                                </div>
                                <div>
                                    <h3 className="font-bold text-slate-900 truncate max-w-md">{previewFile.name}</h3>
                                    <p className="text-xs text-slate-500 font-mono mt-0.5">{formatSize(previewFile.size)} • {previewFile.path}</p>
                                </div>
                            </div>
                            <button onClick={() => setPreviewFile(null)} className="p-2 rounded-full hover:bg-slate-200/50 text-slate-400 hover:text-slate-600 transition-colors">
                                <X className="h-5 w-5" />
                            </button>
                        </div>
                        
                        <div className="flex-1 overflow-auto bg-[url('https://grainy-gradients.vercel.app/noise.svg')] bg-slate-50 flex items-center justify-center p-8 min-h-[400px]">
                            {isImage(previewFile.name) ? (
                                <motion.img 
                                    initial={{ opacity: 0, scale: 0.95 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    src={getAssetUrl(previewFile.path)} 
                                    alt={previewFile.name} 
                                    className="max-w-full max-h-[calc(80vh-100px)] object-contain shadow-2xl rounded-lg ring-1 ring-black/5" 
                                />
                            ) : loadingContent ? (
                                <div className="flex flex-col items-center gap-4">
                                    <Loader2 className="h-8 w-8 animate-spin text-indigo-500" />
                                    <p className="text-sm text-slate-500 font-medium">加载预览内容...</p>
                                </div>
                            ) : previewContent && previewContent.type === "table" ? (
                                <div className="w-full h-full max-h-[calc(80vh-100px)] bg-white rounded-xl shadow-xl border border-slate-200 overflow-hidden flex flex-col">
                                    <div className="overflow-auto">
                                        <table className="min-w-full divide-y divide-slate-200">
                                            <thead className="bg-slate-50 sticky top-0">
                                                <tr>
                                                    {previewContent.content.columns.map((col: string) => (
                                                        <th key={col} className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider border-b border-slate-200">{col}</th>
                                                    ))}
                                                </tr>
                                            </thead>
                                            <tbody className="bg-white divide-y divide-slate-100">
                                                {previewContent.content.data.map((row: any[], i: number) => (
                                                    <tr key={i} className="hover:bg-slate-50 transition-colors">
                                                        {row.map((cell, j) => (
                                                            <td key={j} className="px-4 py-2.5 text-xs text-slate-600 border-r border-slate-50 last:border-r-0 whitespace-nowrap">{String(cell ?? '')}</td>
                                                        ))}
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    </div>
                                    <div className="p-3 bg-slate-50 border-t border-slate-200 text-[10px] text-slate-400 font-medium flex justify-between items-center">
                                        <span>显示前 100 行数据</span>
                                        <a href={getAssetUrl(previewFile.path)} download className="text-indigo-600 hover:text-indigo-700 font-bold flex items-center gap-1">
                                            <Download className="h-3 w-3" /> 下载完整文件
                                        </a>
                                    </div>
                                </div>
                            ) : previewContent && previewContent.type === "text" ? (
                                <div className="w-full h-full max-h-[calc(80vh-100px)] bg-white rounded-xl shadow-xl border border-slate-200 p-6 overflow-auto font-mono text-xs text-slate-700 whitespace-pre-wrap leading-relaxed">
                                    {previewContent.content}
                                </div>
                            ) : (
                                <div className="text-center py-12">
                                    <div className="h-32 w-32 bg-white rounded-3xl flex items-center justify-center text-slate-300 mx-auto mb-6 shadow-xl border border-slate-100">
                                        <FileIcon className="h-16 w-16" />
                                    </div>
                                    <h3 className="text-lg font-bold text-slate-900 mb-2">无法预览此文件</h3>
                                    <p className="text-slate-500 mb-8 max-w-sm mx-auto">此文件类型 ({previewFile.name.split('.').pop()}) 暂不支持在线预览，请下载后查看。</p>
                                    <a 
                                        href={getAssetUrl(previewFile.path)} 
                                        target="_blank" 
                                        rel="noreferrer"
                                        className="inline-flex items-center gap-2 px-6 py-3 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 transition-all font-bold shadow-lg shadow-indigo-500/20 hover:shadow-indigo-500/40 hover:-translate-y-0.5"
                                    >
                                        <Download className="h-4 w-4" />
                                        下载文件
                                    </a>
                                </div>
                            )}
                        </div>
                    </motion.div>
                </div>
            )}
        </AnimatePresence>,
        document.body
      )}
    </div>
  );
}
