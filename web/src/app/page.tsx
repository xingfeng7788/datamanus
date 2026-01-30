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
        
        <main ref={mainRef} className="flex-1 overflow-y-auto pt-20 pb-48 px-4 scroll-smooth">
          <div className="flex flex-col items-center">
            <MessageHistoryView
              className="w-full max-w-page"
              messages={messages}
              loading={responding}
            />
            {/* Dummy element for auto-scrolling */}
            <div ref={messagesEndRef} className="h-4" />
          </div>
        </main>

        <motion.footer
          layout
          transition={{ type: "spring", damping: 20, stiffness: 100 }}
          className={cn(
            "absolute bottom-4 left-0 right-0 z-40 flex flex-col items-center pointer-events-none",
            isHome ? "translate-y-[-30vh]" : "translate-y-0"
          )}
        >
           {/* Wrapper to re-enable pointer events for inputs */}
           <div className="pointer-events-auto flex flex-col items-center w-full">
            <AnimatePresence>
                {isHome && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -20 }}
                    transition={{ duration: 0.5 }}
                    className="mb-8 flex w-full flex-col items-center"
                >
                    <h3 className="mb-4 bg-gradient-to-r from-blue-600 via-purple-600 to-pink-600 bg-clip-text text-center text-5xl font-bold tracking-tight text-transparent animate-gradient">
                    👋 你好！
                    </h3>
                    <p className="px-4 text-center text-lg text-gray-600 font-medium">
                    基于前沿的大语言模型构建，帮您联网搜索、浏览信息并处理复杂的任务。
                    </p>
                </motion.div>
                )}
            </AnimatePresence>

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
                  width: isHome && !isInputHovered && !isInputFocused ? "640px" : "100%" 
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
                    "overflow-hidden rounded-[28px] border-2 border-gray-200/50 bg-white/80 shadow-2xl backdrop-blur-2xl duration-300 hover:shadow-[0_20px_60px_-15px_rgba(59,130,246,0.3)] hover:border-blue-400/60 focus-within:shadow-[0_20px_60px_-15px_rgba(59,130,246,0.4)] focus-within:border-blue-500/70",
                )}
            >
                <InputBox
                size={isHome ? "large" : "normal"}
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