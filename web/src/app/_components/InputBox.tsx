import { ArrowUpOutlined, GlobalOutlined, PaperClipOutlined, CloseCircleFilled } from "@ant-design/icons";
import { motion, AnimatePresence } from "framer-motion";
import { type KeyboardEvent, useCallback, useEffect, useState, useRef } from "react";

import { Atom } from "~/core/icons";
import { cn } from "~/core/utils";

export function InputBox({
  className,
  size,
  responding,
  onSend,
  onCancel,
}: {
  className?: string;
  size?: "large" | "normal";
  responding?: boolean;
  onSend?: (
    message: string,
    options: { deepThinkingMode: boolean; searchBeforePlanning: boolean },
    files?: File[],
  ) => void;
  onCancel?: () => void;
}) {
  const [message, setMessage] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [deepThinkingMode, setDeepThinkMode] = useState(false);
  const [searchBeforePlanning, setSearchBeforePlanning] = useState(false);
  const [imeStatus, setImeStatus] = useState<"active" | "inactive">("inactive");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles((prev) => [...prev, ...Array.from(e.target.files!)]);
    }
  };

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const saveConfig = useCallback(() => {
    localStorage.setItem(
      "langmanus.config.inputbox",
      JSON.stringify({ deepThinkingMode, searchBeforePlanning }),
    );
  }, [deepThinkingMode, searchBeforePlanning]);

  useEffect(() => {
    const config = localStorage.getItem("langmanus.config.inputbox");
    if (config) {
      const { deepThinkingMode, searchBeforePlanning } = JSON.parse(config);
      setDeepThinkMode(deepThinkingMode);
      setSearchBeforePlanning(searchBeforePlanning);
    }
  }, []);

  useEffect(() => {
    saveConfig();
  }, [deepThinkingMode, searchBeforePlanning, saveConfig]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 300)}px`;
    }
  }, [message]);

  const handleSendMessage = useCallback(() => {
    if (responding) {
      onCancel?.();
    } else {
      if (message.trim() === "" && files.length === 0) {
        return;
      }
      if (onSend) {
        onSend(message, { deepThinkingMode, searchBeforePlanning }, files);
        setMessage("");
        setFiles([]);
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
        }
      }
    }
  }, [
    responding,
    onCancel,
    message,
    files,
    onSend,
    deepThinkingMode,
    searchBeforePlanning,
  ]);

  const handleKeyDown = useCallback(
    (event: KeyboardEvent<HTMLTextAreaElement>) => {
      if (responding) {
        return;
      }
      if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.metaKey &&
        !event.ctrlKey &&
        imeStatus === "inactive"
      ) {
        event.preventDefault();
        handleSendMessage();
      }
    },
    [responding, imeStatus, handleSendMessage],
  );

  return (
    <div className={cn(className, "flex flex-col relative group")}>
      {/* 装饰线条 - 左上角 */}
      <div className="absolute -top-1 -left-1 w-6 h-6 border-t-2 border-l-2 border-blue-400 rounded-tl-xl opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-all duration-300 z-10"></div>
      {/* 装饰线条 - 右上角 */}
      <div className="absolute -top-1 -right-1 w-6 h-6 border-t-2 border-r-2 border-blue-400 rounded-tr-xl opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-all duration-300 z-10"></div>
      {/* 装饰线条 - 左下角 */}
      <div className="absolute -bottom-1 -left-1 w-6 h-6 border-b-2 border-l-2 border-blue-400 rounded-bl-xl opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-all duration-300 z-10"></div>
      {/* 装饰线条 - 右下角 */}
      <div className="absolute -bottom-1 -right-1 w-6 h-6 border-b-2 border-r-2 border-blue-400 rounded-br-xl opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-all duration-300 z-10"></div>

      {/* 发光效果 */}
      <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-blue-400/0 via-blue-400/5 to-purple-400/0 opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-300 pointer-events-none"></div>

      <input
        type="file"
        multiple
        ref={fileInputRef}
        className="hidden"
        onChange={handleFileChange}
        onClick={(e) => ((e.target as HTMLInputElement).value = "")}
      />
      
      {/* File List */}
      <AnimatePresence>
        {files.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="flex flex-wrap gap-2 px-4 pt-3 overflow-hidden"
          >
            {files.map((file, index) => (
              <motion.div
                key={`${file.name}-${index}`}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.8 }}
                className="group relative flex items-center gap-2 rounded-lg bg-gray-100/80 px-3 py-1.5 text-sm text-gray-700 backdrop-blur-sm border border-gray-200"
              >
                <PaperClipOutlined className="text-gray-400" />
                <span className="max-w-[150px] truncate">{file.name}</span>
                <button
                  onClick={() => removeFile(index)}
                  className="ml-1 text-gray-400 opacity-0 group-hover:opacity-100 hover:text-red-500 transition-all"
                >
                  <CloseCircleFilled />
                </button>
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      <div className="w-full relative">
        <textarea
          ref={textareaRef}
          className={cn(
            "m-0 w-full resize-none border-none bg-transparent px-4 py-4 text-base text-gray-700 placeholder-gray-400 focus:ring-0 max-h-[300px]",
            size === "large" ? "min-h-[120px]" : "min-h-[60px]",
          )}
          placeholder="有什么我可以帮您的吗？"
          value={message}
          onCompositionStart={() => setImeStatus("active")}
          onCompositionEnd={() => setImeStatus("inactive")}
          onKeyDown={handleKeyDown}
          onChange={(event) => {
            setMessage(event.target.value);
          }}
          rows={1}
        />
      </div>
      
      <div className="flex items-center justify-between px-3 py-2">
        <div className="flex items-center gap-2">
           <motion.button
            type="button"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className="flex h-9 w-9 items-center justify-center rounded-full text-gray-500 hover:bg-gray-100 hover:text-gray-900 transition-colors"
            onClick={() => fileInputRef.current?.click()}
            title="上传文件"
          >
            <PaperClipOutlined className="text-lg" />
          </motion.button>
          
          <motion.button
            type="button"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className={cn(
              "flex h-8 items-center gap-1.5 rounded-full px-3.5 text-xs font-medium transition-all duration-300 border",
              deepThinkingMode
                ? "border-blue-300/50 bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 shadow-md shadow-blue-200/50"
                : "border-transparent bg-transparent text-gray-500 hover:bg-gradient-to-r hover:from-gray-50 hover:to-gray-100 hover:text-gray-700 hover:shadow-sm",
            )}
            onClick={() => {
              setDeepThinkMode(!deepThinkingMode);
            }}
          >
            <Atom className={cn("h-3.5 w-3.5", deepThinkingMode && "animate-pulse")} />
            <span>深度思考</span>
          </motion.button>

          <motion.button
            type="button"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className={cn(
              "flex h-8 items-center gap-1.5 rounded-full px-3.5 text-xs font-medium transition-all duration-300 border",
              searchBeforePlanning
                ? "border-emerald-300/50 bg-gradient-to-r from-emerald-50 to-emerald-100 text-emerald-700 shadow-md shadow-emerald-200/50"
                : "border-transparent bg-transparent text-gray-500 hover:bg-gradient-to-r hover:from-gray-50 hover:to-gray-100 hover:text-gray-700 hover:shadow-sm",
            )}
            onClick={() => {
              setSearchBeforePlanning(!searchBeforePlanning);
            }}
          >
            <GlobalOutlined className="text-xs" />
            <span>联网搜索</span>
          </motion.button>
        </div>
        
        <motion.button
          type="button"
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          className={cn(
            "flex h-10 w-10 items-center justify-center rounded-full transition-all duration-300 shadow-lg",
            responding
                ? "bg-gradient-to-br from-gray-100 to-gray-200 text-gray-600 hover:from-gray-200 hover:to-gray-300 shadow-gray-200/50"
                : (message.trim() || files.length > 0)
                    ? "bg-gradient-to-br from-blue-500 via-blue-600 to-blue-700 text-white shadow-blue-500/40 hover:shadow-blue-500/60 hover:from-blue-600 hover:via-blue-700 hover:to-blue-800"
                    : "bg-gradient-to-br from-gray-200 to-gray-300 text-gray-400 cursor-not-allowed shadow-gray-200/30"
          )}
          title={responding ? "停止生成" : "发送"}
          onClick={handleSendMessage}
          disabled={!responding && message.trim() === "" && files.length === 0}
        >
          {responding ? (
            <div className="h-2.5 w-2.5 rounded-sm bg-gray-600" />
          ) : (
            <ArrowUpOutlined className="text-lg font-bold" />
          )}
        </motion.button>
      </div>
    </div>
  );
}