"use client";

import { motion, AnimatePresence } from "framer-motion";
import { nanoid } from "nanoid";
import { useCallback, useRef, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { sendMessage, useStore } from "~/core/store";
import { cn } from "~/core/utils";
import { isTokenExpired } from "~/core/utils/auth";

import { AppHeader } from "./_components/AppHeader";
import { Background } from "./_components/Background";
import { InputBox } from "./_components/InputBox";
import { MessageHistoryView } from "./_components/MessageHistoryView";
import { Sidebar } from "./_components/Sidebar";
import { SkillCards } from "./_components/SkillCards";
import { QuickPrompts } from "./_components/QuickPrompts";

export default function HomePage() {
  const router = useRouter();
  const [isAuthChecking, setIsAuthChecking] = useState(true);
  const abortControllerRef = useRef<AbortController | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const mainRef = useRef<HTMLElement>(null);
  const [isInputHovered, setIsInputHovered] = useState(false);
  const [isInputFocused, setIsInputFocused] = useState(false);
  
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token || isTokenExpired(token)) {
      localStorage.removeItem("token");
      router.push("/login");
    } else {
      setIsAuthChecking(false);
    }
  }, [router]);

  const messages = useStore((state) => state.messages);
  const responding = useStore((state) => state.responding);
  const conversationId = useStore((state) => state.conversationId);

  // Initial scroll to bottom on load (for history)
  useEffect(() => {
    if (!responding && messages.length > 0) {
        if (mainRef.current) {
            mainRef.current.scrollTop = mainRef.current.scrollHeight;
        }
    }
  }, [conversationId]); // Trigger when conversation changes

  const handleSendMessage = useCallback(
    async (
      content: string,
      config: { deepThinkingMode: boolean; searchBeforePlanning: boolean },
      files?: File[],
    ) => {
      const abortController = new AbortController();
      abortControllerRef.current = abortController;
      
      await sendMessage(
        {
          id: nanoid(),
          role: "user",
          type: "text",
          content,
          created_at: new Date().toISOString(),
        },
        config,
        files,
        { abortSignal: abortController.signal },
      );
      abortControllerRef.current = null;
    },
    [],
  );

  const handleSkillClick = useCallback(
    (prompt: string) => {
      handleSendMessage(prompt, { deepThinkingMode: false, searchBeforePlanning: false });
    },
    [handleSendMessage],
  );

  if (isAuthChecking) {
    return null; 
  }

  const isHome = messages.length === 0;

  return (
    <div className="flex h-screen w-full overflow-hidden bg-gradient-to-br from-gray-50 via-blue-50/30 to-purple-50/20">
      <Sidebar className="hidden md:flex" />

      <div className="relative flex flex-1 flex-col h-full overflow-hidden">
        <Background />

        <header className="absolute left-0 right-0 top-0 z-50 flex h-16 w-full items-center px-4 bg-white/40 backdrop-blur-xl border-b border-white/20 shadow-sm">
          <AppHeader />
        </header>
        
        <main ref={mainRef} className="flex-1 overflow-y-auto pt-20 pb-40 px-4 scroll-smooth">
          <div className="flex flex-col items-center">
            {isHome ? (
              <div className="w-full flex flex-col items-center justify-center min-h-[calc(100vh-20rem)] py-8">
                {/* 欢迎标题 */}
                <motion.div
                  initial={{ opacity: 0, y: -30 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.8, ease: "easeOut" }}
                  className="mb-8 flex flex-col items-center"
                >
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ duration: 0.5, delay: 0.2, type: "spring", stiffness: 200 }}
                    className="mb-4 flex h-20 w-20 items-center justify-center rounded-3xl bg-gradient-to-br from-blue-500 via-purple-500 to-pink-500 shadow-2xl shadow-purple-500/30"
                  >
                    <span className="text-4xl">🤖</span>
                  </motion.div>
                  <h1 className="mb-3 bg-gradient-to-r from-blue-600 via-purple-600 to-pink-600 bg-clip-text text-center text-5xl font-bold tracking-tight text-transparent animate-gradient">
                    DataManus AI
                  </h1>
                  <p className="px-4 text-center text-lg text-gray-600 font-medium max-w-2xl">
                    基于前沿的大语言模型构建，帮您联网搜索、浏览信息并处理复杂的任务
                  </p>
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.5, duration: 0.8 }}
                    className="mt-4 flex gap-2"
                  >
                    <div className="flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1.5 text-xs text-blue-700 border border-blue-200">
                      <span className="h-1.5 w-1.5 rounded-full bg-blue-500 animate-pulse" />
                      智能对话
                    </div>
                    <div className="flex items-center gap-2 rounded-full bg-purple-50 px-3 py-1.5 text-xs text-purple-700 border border-purple-200">
                      <span className="h-1.5 w-1.5 rounded-full bg-purple-500 animate-pulse" />
                      数据分析
                    </div>
                    <div className="flex items-center gap-2 rounded-full bg-pink-50 px-3 py-1.5 text-xs text-pink-700 border border-pink-200">
                      <span className="h-1.5 w-1.5 rounded-full bg-pink-500 animate-pulse" />
                      多模态处理
                    </div>
                  </motion.div>
                </motion.div>

                {/* 技能卡片 */}
                {/*<SkillCards onSkillClick={handleSkillClick} />*/}
              </div>
            ) : (
              <>
                <MessageHistoryView
                  className="w-full max-w-page"
                  messages={messages}
                  loading={responding}
                />
                {/* Dummy element for auto-scrolling */}
                <div ref={messagesEndRef} className="h-4" />
              </>
            )}
          </div>
        </main>

        <motion.footer
          layout
          transition={{ type: "spring", damping: 20, stiffness: 100 }}
          className="absolute bottom-4 left-0 right-0 z-40 flex flex-col items-center pointer-events-none"
        >
           {/* Wrapper to re-enable pointer events for inputs */}
           <div className="pointer-events-auto flex flex-col items-center w-full">
            {/* 快速提示词 - 仅在首页显示 */}
            {isHome && (
              <QuickPrompts 
                onPromptClick={handleSkillClick} 
                className="mb-4"
              />
            )}

            <motion.div
                layout="position"
                onHoverStart={() => setIsInputHovered(true)}
                onHoverEnd={() => setIsInputHovered(false)}
                onFocus={() => setIsInputFocused(true)}
                onBlur={(e) => {
                  if (!e.currentTarget.contains(e.relatedTarget as Node)) {
                    setIsInputFocused(false);
                  }
                }}
                initial={false}
                animate={{ 
                  width: "100%" 
                }}
                transition={{
                  type: "spring",
                  stiffness: 400,
                  damping: 30
                }}
                style={{ 
                  maxWidth: 960,
                  transitionProperty: "background-color, border-color, color, fill, stroke, opacity, box-shadow, transform" 
                }}
                className={cn(
                    "overflow-hidden rounded-[28px] border-2 border-gray-200/50 bg-white/90 shadow-2xl backdrop-blur-2xl duration-300 hover:shadow-[0_20px_60px_-15px_rgba(59,130,246,0.3)] hover:border-blue-400/60 focus-within:shadow-[0_20px_60px_-15px_rgba(59,130,246,0.4)] focus-within:border-blue-500/70",
                )}
            >
                <InputBox
                size={isHome ? "normal" : "normal"}
                responding={responding}
                onSend={handleSendMessage}
                onCancel={() => {
                    abortControllerRef.current?.abort();
                    abortControllerRef.current = null;
                }}
                />
            </motion.div>
          </div>
          
          <div className="absolute bottom-[-32px] -z-10 h-8 w-full backdrop-blur-sm" />
        </motion.footer>
      </div>
    </div>
  );
}