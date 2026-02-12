"use client";

import { useEffect, useState } from "react";
import { getAssets, uploadAsset, deleteAsset, getAssetContent } from "~/core/api/admin";
import { Loader2, FileBox, Trash2, Upload, File as FileIcon, Image as ImageIcon, Eye, X, Download } from "lucide-react";
import { createPortal } from "react-dom";
import { motion, AnimatePresence } from "framer-motion";
import { env } from "~/env";

export default function AssetsPage() {
  const [files, setFiles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [previewFile, setPreviewFile] = useState<any>(null);
  const [previewContent, setPreviewContent] = useState<any>(null);
  const [loadingContent, setLoadingContent] = useState(false);

  const fetchFiles = () => {
    getAssets()
      .then(setFiles)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchFiles(); }, []);

  useEffect(() => {
    if (previewFile && !isImage(previewFile.name)) {
      setLoadingContent(true);
      setPreviewContent(null);
      getAssetContent(previewFile.path)
        .then(setPreviewContent)
        .catch(console.error)
        .finally(() => setLoadingContent(false));
    } else {
      setPreviewContent(null);
    }
  }, [previewFile]);

  const handleDelete = async (path: string) => {
    if (!confirm(`确定删除 ${path}？`)) return;
    try { await deleteAsset(path); fetchFiles(); }
    catch (err: any) { alert(err.message); }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files?.length) return;
    setUploading(true);
    try { await uploadAsset(files[0]!); fetchFiles(); }
    catch (err: any) { alert(err.message); }
    finally { setUploading(false); e.target.value = ""; }
  };

  const formatSize = (bytes: number) => {
    if (bytes === 0) return "0 B";
    const k = 1024, sizes = ["B", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  const isImage = (name: string) => /\.(jpg|jpeg|png|gif|webp|svg|bmp|ico)$/i.test(name);
  const getAssetUrl = (path: string) => {
    const baseUrl = env.NEXT_PUBLIC_API_URL.replace(/\/api$/, "");
    const cleanPath = path.replace(/^(assets\/|\/assets\/)/, "");
    return `${baseUrl}/assets/${cleanPath}`;
  };

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">静态资源</h1>
          <p className="text-sm text-slate-500 mt-1">管理系统上传的图片和文件（仅显示最近一周，最多100个）</p>
        </div>
        <div className="relative">
          <input type="file" id="file-upload" className="hidden" onChange={handleUpload} disabled={uploading} />
          <label htmlFor="file-upload" className={`px-4 py-2 bg-slate-900 text-white rounded-lg text-sm font-medium hover:bg-slate-800 transition-colors flex items-center gap-2 cursor-pointer ${uploading ? 'opacity-50' : ''}`}>
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
            上传文件
          </label>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200">
              <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">文件</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">路径</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">大小</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">创建时间</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">操作</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {files.map((file) => (
              <tr key={file.path} className="hover:bg-slate-50 transition-colors group">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-lg bg-slate-100 flex items-center justify-center overflow-hidden cursor-pointer" onClick={() => setPreviewFile(file)}>
                      {isImage(file.name) ? (
                        <img src={getAssetUrl(file.path)} alt={file.name} className="h-full w-full object-cover" />
                      ) : (
                        <FileIcon className="h-5 w-5 text-slate-400" />
                      )}
                    </div>
                    <div>
                      <span className="text-sm font-medium text-slate-900 cursor-pointer hover:text-blue-600" onClick={() => setPreviewFile(file)}>{file.name}</span>
                      <p className="text-xs text-slate-400 uppercase">{file.name.split('.').pop()}</p>
                    </div>
                  </div>
                </td>
                <td className="px-4 py-3">
                  <code className="text-xs text-slate-500 bg-slate-100 px-2 py-1 rounded">{file.path}</code>
                </td>
                <td className="px-4 py-3 text-sm text-slate-500">{formatSize(file.size)}</td>
                <td className="px-4 py-3 text-sm text-slate-500">{file.created_at ? new Date(file.created_at * 1000).toLocaleString('zh-CN') : '-'}</td>
                <td className="px-4 py-3">
                  <div className="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button onClick={() => setPreviewFile(file)} className="p-1.5 hover:bg-slate-100 rounded" title="预览"><Eye className="h-4 w-4 text-slate-400" /></button>
                    <a href={getAssetUrl(file.path)} download className="p-1.5 hover:bg-slate-100 rounded" title="下载"><Download className="h-4 w-4 text-slate-400" /></a>
                    <button onClick={() => handleDelete(file.path)} className="p-1.5 hover:bg-red-50 rounded" title="删除"><Trash2 className="h-4 w-4 text-slate-400 hover:text-red-600" /></button>
                  </div>
                </td>
              </tr>
            ))}
            {files.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-12 text-center">
                  <FileBox className="h-12 w-12 text-slate-300 mx-auto mb-3" />
                  <p className="text-slate-500">暂无文件</p>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Preview Modal */}
      {typeof document !== 'undefined' && createPortal(
        <AnimatePresence>
          {previewFile && (
            <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="absolute inset-0 bg-black/60" onClick={() => setPreviewFile(null)} />
              <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.95 }} className="relative bg-white rounded-xl shadow-xl max-w-4xl max-h-[85vh] w-full overflow-hidden flex flex-col">
                <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between flex-shrink-0">
                  <div className="flex items-center gap-3">
                    {isImage(previewFile.name) ? <ImageIcon className="h-5 w-5 text-slate-400" /> : <FileIcon className="h-5 w-5 text-slate-400" />}
                    <div>
                      <h3 className="font-medium text-slate-900">{previewFile.name}</h3>
                      <p className="text-xs text-slate-500">{formatSize(previewFile.size)}</p>
                    </div>
                  </div>
                  <button onClick={() => setPreviewFile(null)} className="p-1 hover:bg-slate-100 rounded"><X className="h-5 w-5 text-slate-400" /></button>
                </div>
                <div className="flex-1 overflow-auto p-6 bg-slate-50 flex items-center justify-center">
                  {isImage(previewFile.name) ? (
                    <img src={getAssetUrl(previewFile.path)} alt={previewFile.name} className="max-w-full max-h-[60vh] object-contain rounded-lg shadow-lg" />
                  ) : loadingContent ? (
                    <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
                  ) : previewContent?.type === "table" ? (
                    <div className="w-full bg-white rounded-lg border border-slate-200 overflow-auto max-h-[60vh]">
                      <table className="w-full text-sm">
                        <thead className="bg-slate-50 sticky top-0">
                          <tr>{previewContent.content.columns.map((col: string) => <th key={col} className="px-3 py-2 text-left text-xs font-semibold text-slate-500 border-b">{col}</th>)}</tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {previewContent.content.data.map((row: any[], i: number) => (
                            <tr key={i} className="hover:bg-slate-50">{row.map((cell, j) => <td key={j} className="px-3 py-2 text-slate-600">{String(cell ?? '')}</td>)}</tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : previewContent?.type === "text" ? (
                    <div className="w-full bg-white rounded-lg border border-slate-200 p-4 overflow-auto max-h-[60vh] font-mono text-sm text-slate-700 whitespace-pre-wrap">{previewContent.content}</div>
                  ) : (
                    <div className="text-center py-8">
                      <FileIcon className="h-16 w-16 text-slate-300 mx-auto mb-4" />
                      <p className="text-slate-500 mb-4">无法预览此文件类型</p>
                      <a href={getAssetUrl(previewFile.path)} download className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 inline-flex items-center gap-2">
                        <Download className="h-4 w-4" /> 下载文件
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
