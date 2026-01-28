import { motion, AnimatePresence } from "framer-motion";
import { Check, Copy, ThumbsUp, X, FileText, Loader2, AlertCircle, FileCode, ArrowLeft, Download } from "lucide-react";
import { useState, useMemo } from "react";

import { likeMessage, getFileContent } from "~/core/api";
import { type Message } from "~/core/messaging";
import { cn, getFullAssetUrl } from "~/core/utils";

import { WorkflowProgressView } from "./WorkflowProgressView";
import { Markdown as CustomMarkdown } from "./Markdown";
import { Atom } from "~/core/icons";

export function MessageHistoryView({
  className,
  messages,
  loading,
}: {
  className?: string;
  messages: Message[];
  loading?: boolean;
}) {
  const [previewImage, setPreviewImage] = useState<string | null>(null);
  
  // File Preview State
  const [previewFile, setPreviewFile] = useState<{name: string, url: string} | null>(null);
  const [fileContent, setFileContent] = useState<{type: string, content: any} | null>(null);
  const [loadingContent, setLoadingContent] = useState(false);

  const handleFileClick = async (url: string, name: string) => {
    setPreviewFile({ name, url });
    setLoadingContent(true);
    setFileContent(null);
    try {
        const content = await getFileContent(url);
        setFileContent(content);
    } catch (e: any) {
        setFileContent({ type: "error", content: e.message || "Failed to load content" });
    } finally {
        setLoadingContent(false);
    }
  };

  return (
    <>
      <div className={cn(className, "flex flex-col gap-6 py-8")}>
        {messages.map((message, index) => {
          const userQuestion = messages
            .slice(0, index)
            .reverse()
            .find((m) => m.role === "user");

          // Determine if the message is part of a live generation.
          // A message is "live" if:
          // 1. We are currently loading (generating)
          // 2. It is the very last message in the list
          // 3. It is a workflow type (which updates continuously)
          const isLive = loading && index === messages.length - 1 && message.type === "workflow";

          return (
            <MessageView 
              key={message.id} 
              message={message} 
              userQuestion={userQuestion}
              onImageClick={setPreviewImage}
              onFileClick={handleFileClick}
              isLive={isLive}
            />
          );
        })}
        {loading && (
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex items-center gap-3 text-gray-400 text-sm ml-4"
            >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-white to-gray-50 shadow-lg border border-gray-100/50 backdrop-blur-sm">
                    <Atom className="h-5 w-5 animate-spin text-primary" />
                </div>
                <span className="font-medium bg-gradient-to-r from-gray-600 to-gray-400 bg-clip-text text-transparent">DataManus 正在思考...</span>
            </motion.div>
        )}
      </div>

      {/* Image Preview Modal */}
      <AnimatePresence>
        {previewImage && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[100] flex items-center justify-center bg-black/90 p-4 backdrop-blur-sm"
            onClick={() => setPreviewImage(null)}
          >
            <button
              className="absolute right-6 top-6 rounded-full bg-white/10 p-2 text-white hover:bg-white/20 transition-colors"
              onClick={() => setPreviewImage(null)}
            >
              <X className="h-6 w-6" />
            </button>
            <motion.img
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              src={previewImage}
              alt="Preview"
              className="max-h-[90vh] max-w-[90vw] rounded-lg object-contain shadow-2xl"
              onClick={(e) => e.stopPropagation()}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* File Preview Modal */}
      <AnimatePresence>
        {previewFile && (
            <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6">
                <motion.div 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    onClick={() => { setPreviewFile(null); setFileContent(null); }}
                    className="absolute inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
                />
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 20 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.9, y: 20 }}
                    className="relative w-full max-w-4xl bg-white rounded-2xl shadow-2xl overflow-hidden ring-1 ring-white/20 transition-all duration-300 flex flex-col max-h-[85vh]"
                    onClick={(e) => e.stopPropagation()}
                >
                    <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between bg-slate-50/50 flex-shrink-0">
                        <div className="flex items-center gap-3">
                            <div className="p-2 bg-emerald-50 rounded-lg text-emerald-600">
                                <FileText className="h-5 w-5" />
                            </div>
                            <div>
                                <h2 className="text-lg font-bold text-slate-900">
                                    {previewFile.name}
                                </h2>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                             <a 
                                href={previewFile.url}
                                download={previewFile.name}
                                className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 transition-colors shadow-sm"
                                target="_blank"
                                rel="noopener noreferrer"
                             >
                                <Download className="h-4 w-4" />
                                下载
                             </a>
                             <button onClick={() => { setPreviewFile(null); setFileContent(null); }} className="text-slate-400 hover:text-slate-600 p-2 rounded-full hover:bg-slate-100 transition-colors">
                                <X className="h-5 w-5" />
                             </button>
                        </div>
                    </div>
                    
                    <div className="flex-1 overflow-y-auto p-6 bg-slate-50/30">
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
                                                    {(fileContent.content.columns as string[]).map((col: string, i: number) => (
                                                        <th key={i} className="px-4 py-1.5 font-semibold text-slate-700 border-r border-slate-300 last:border-r-0 whitespace-nowrap bg-slate-100">
                                                            {col}
                                                        </th>
                                                    ))}
                                                </tr>
                                            </thead>
                                            <tbody className="bg-white divide-y divide-slate-200">
                                                {(fileContent.content.data as any[][]).map((row: any[], idx: number) => (
                                                    <tr key={idx} className="hover:bg-slate-50">
                                                        <td className="w-10 px-2 py-1.5 border-r border-slate-200 text-center font-mono text-slate-400 bg-slate-50/50 select-none border-b">
                                                            {idx + 1}
                                                        </td>
                                                        {row.map((cell: any, cellIdx: number) => (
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
                </motion.div>
            </div>
        )}
      </AnimatePresence>
    </>
  );
}

function MessageView({
  message, 
  userQuestion,
  onImageClick,
  onFileClick,
  isLive = false
}: {
  message: Message; 
  userQuestion?: Message;
  onImageClick?: (url: string) => void;
  onFileClick?: (url: string, name: string) => void;
  isLive?: boolean;
}) {
  const [copied, setCopied] = useState(false);
  const [liked, setLiked] = useState(false);

  const handleCopy = async () => {
    if (typeof message.content === "string") {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleLike = async () => {
    const getContentText = (msg: Message) => {
      if (msg.type === "text" && typeof msg.content === "string") {
        return msg.content;
      }
      if (msg.type === "workflow") {
        return JSON.stringify(msg.content);
      }
      return "";
    };

    const answerContent = getContentText(message);
    const questionContent = userQuestion ? getContentText(userQuestion) : "";

    if (!answerContent || !questionContent) {
      return;
    }

    if (!liked) {
      try {
        await likeMessage(message.id, questionContent, answerContent);
        setLiked(true);
      } catch (error) {
        console.error("Failed to like message:", error);
      }
    }
  };

  const { displayText, displayFiles } = useMemo(() => {
    let text = typeof message.content === 'string' ? message.content : JSON.stringify(message.content);
    const rawFiles: { url: string; name?: string; type?: string }[] = (message as any).files || [];
    
    let files = rawFiles.map(f => ({
        ...f,
        url: getFullAssetUrl(f.url),
        type: f.type || "image"
    }));

    if (typeof message.content === 'string' && message.content.trim().startsWith('[') && message.content.trim().endsWith(']')) {
        try {
            const parsed = JSON.parse(message.content);
            if (Array.isArray(parsed)) {
                const textParts = parsed.filter((i: any) => i.type === "text").map((i: any) => i.text);
                text = textParts.join("\n");
                
                const fileParts = parsed.filter((i: any) => i.type === "image_url" || i.type === "image" || i.type === "file");
                const historyFiles = fileParts.map((i: any) => {
                    let url = i.url || i.image_url;
                    if (typeof url !== 'string' && url?.url) url = url.url;
                    const fullUrl = getFullAssetUrl(url);

                    // Robust type detection:
                    // 1. Trust 'file' type if explicitly set
                    // 2. Check extension if type is 'image' (or ambiguous) to avoid broken images for CSV/Excel
                    let type = i.type === "file" ? "file" : "image";
                    const ext = fullUrl.split('.').pop()?.toLowerCase().split('?')[0]; // Handle query params if any
                    if (ext && ['csv', 'xlsx', 'xls', 'pdf', 'txt', 'md', 'json', 'zip'].includes(ext)) {
                        type = "file";
                    }

                    // Fallback name
                    let name = i.file_name;
                    if (!name && url) {
                         // Extract filename from URL
                         try {
                             name = url.split('/').pop()?.split('?')[0];
                         } catch (e) {}
                    }

                    return { 
                        url: fullUrl, 
                        type,
                        name
                    };
                });
                files = [...files, ...historyFiles];
            }
        } catch (e) {}
    }
    return { displayText: text, displayFiles: files };
  }, [message.content, (message as any).files]);

  if (message.type === "text" && message.content) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, ease: "easeOut" }}
        className={cn("flex w-full group", message.role === "user" ? "justify-end" : "justify-start")}
      >
        <div className={cn("flex max-w-[85%] flex-col gap-2", message.role === "user" ? "items-end" : "items-start")}>
          {displayFiles.length > 0 && (
             <div className="flex flex-wrap gap-2 mb-1">
                 {displayFiles.map((file, i) => (
                    file.type === "image" ? (
                         <motion.img
                            key={i}
                            initial={{ opacity: 0, scale: 0.9 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ duration: 0.3, delay: i * 0.05 }}
                            src={file.url}
                            alt="Uploaded"
                            className="max-h-[200px] max-w-[300px] cursor-zoom-in rounded-xl border border-gray-200/50 object-cover hover:shadow-lg hover:scale-[1.02] transition-all duration-300"
                            onClick={() => onImageClick?.(file.url)}
                         />
                    ) : (
                        <motion.div
                            key={i}
                            initial={{ opacity: 0, scale: 0.9 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ duration: 0.3, delay: i * 0.05 }}
                            onClick={() => onFileClick?.(file.url, file.name || "File")}
                            className="flex items-center gap-2 px-3 py-2 bg-gradient-to-br from-gray-50 to-gray-100 rounded-xl border border-gray-200/70 hover:from-gray-100 hover:to-gray-200 hover:shadow-md transition-all duration-300 cursor-pointer group/file"
                        >
                            <FileText className="w-5 h-5 text-gray-500 group-hover/file:text-primary transition-colors" />
                            <span className="text-sm text-gray-700 truncate max-w-[200px]">{file.name || "File"}</span>
                        </motion.div>
                    )
                 ))}
             </div>
          )}
        
          <div
            className={cn(
              "relative rounded-2xl px-5 py-3.5 text-base transition-all duration-300",
              message.role === "user"
                ? "bg-gradient-to-br from-blue-500 via-blue-600 to-blue-700 text-white rounded-br-sm shadow-lg shadow-blue-500/30 hover:shadow-xl hover:shadow-blue-500/40"
                : "bg-white/90 backdrop-blur-md text-gray-800 rounded-bl-sm border border-gray-200/50 shadow-lg hover:shadow-xl hover:border-gray-300/50",
            )}
          >
            <CustomMarkdown
              onImageClick={onImageClick}
              onFileClick={onFileClick}
              className={message.role === "user" ? "prose-invert" : ""}
              components={{
                a: ({ href, children }) => {
                    const isAsset = href?.includes("/assets/") || href?.startsWith("assets/");
                    if (isAsset && onFileClick && href) {
                        const fullUrl = getFullAssetUrl(href);
                        let name = "File";
                        if (typeof children === 'string') name = children;
                        else if (Array.isArray(children) && typeof children[0] === 'string') name = children[0];
                        else name = href.split('/').pop() || "File";
                        
                        return (
                            <span 
                                onClick={() => onFileClick(fullUrl, name)} 
                                className={cn(
                                    "cursor-pointer hover:underline",
                                    message.role === "user" ? "text-white decoration-white/30 hover:decoration-white" : "text-primary"
                                )}
                                title="Preview File"
                            >
                                {children}
                            </span>
                        );
                    }
                    return (
                      <a 
                        href={href} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className={message.role === "user" ? "text-white underline decoration-white/30 hover:decoration-white" : "text-primary hover:underline"}
                      >
                        {children}
                      </a>
                    );
                },
                code: ({ children }) => (
                    <code className={cn(
                        "rounded px-1 py-0.5 font-mono text-sm",
                        message.role === "user" ? "bg-white/20 text-white" : "bg-gray-100 text-pink-600"
                    )}>
                        {children}
                    </code>
                )
              }}
            >
              {displayText}
            </CustomMarkdown>
          </div>

          <div className={cn(
              "flex items-center gap-2 text-xs text-gray-400 opacity-0 transition-opacity group-hover:opacity-100 px-1",
              message.role === "user" ? "flex-row-reverse" : "flex-row"
          )}>
             {message.created_at && (
                <span className="select-none">{new Date(message.created_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
             )}
             
             <div className="flex gap-1">
                <button
                  onClick={handleCopy}
                  className="rounded p-1 hover:bg-gray-100 hover:text-gray-600 transition-colors"
                  title="复制"
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
                </button>
                {message.role === "assistant" && (
                  <button
                    onClick={handleLike}
                    className={cn(
                      "rounded p-1 hover:bg-gray-100 transition-colors",
                      liked ? "text-primary" : "hover:text-primary"
                    )}
                    title="点赞"
                    disabled={liked}
                  >
                    <ThumbsUp className={cn("h-3.5 w-3.5", liked && "fill-current")} />
                  </button>
                )}
             </div>
          </div>
        </div>
      </motion.div>
    );
  } else if (message.type === "workflow") {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.4 }}
        className="w-full mb-6"
      >
        <div className="relative w-full overflow-hidden">
          <WorkflowProgressView
            className="w-full max-w-full"
            workflow={message.content.workflow}
            onImageClick={onImageClick}
            onFileClick={onFileClick}
            isLive={isLive}
          />
          
          <div className="flex items-center gap-2 mt-2 px-1 justify-end">
             {message.created_at && (
                <span className="text-xs text-gray-400 select-none">
                    {new Date(message.created_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                </span>
             )}
             <button
                onClick={handleLike}
                className={cn(
                  "rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-primary transition-colors",
                  liked && "text-primary fill-current"
                )}
                title="点赞"
                disabled={liked}
              >
                <ThumbsUp className={cn("h-4 w-4", liked && "fill-current")} />
              </button>
          </div>
        </div>
      </motion.div>
    );
  }
  return null;
}