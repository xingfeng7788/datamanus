"use client";

import { useEffect, useState } from "react";
import { MessageSquare, Plus, Trash2, Menu, X } from "lucide-react";
import { env } from "~/env";
import { clearMessages, setConversationId, setMessages, useStore, _setState } from "~/core/store";
import { cn } from "~/core/utils";
import { Message } from "~/core/messaging";
import { parseHistoryContent } from "~/core/utils/history";
import { motion, AnimatePresence } from "framer-motion";

interface Conversation {
  id: number;
  title: string | null;
  updated_at: string;
}

interface MessageResponse {
  id: number;
  role: string;
  content: string;
  report?: string | null;
  created_at: string;
}

export function Sidebar({ className }: { className?: string }) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(false);
  const conversationId = useStore((state) => state.conversationId);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  const fetchConversations = async () => {
    try {
      const token = localStorage.getItem("token");
      if (!token) return;

      const res = await fetch(`${env.NEXT_PUBLIC_API_URL}/history/conversations`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      if (res.ok) {
        const data = await res.json();
        setConversations(data);
      }
    } catch (error) {
      console.error("Failed to fetch conversations", error);
    }
  };

  useEffect(() => {
    fetchConversations();
  }, [conversationId]); 

  const loadConversation = async (id: number) => {
    if (conversationId === id) return;
    setLoading(true);
    setIsSidebarOpen(false); // Close sidebar on mobile on selection
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${env.NEXT_PUBLIC_API_URL}/history/conversations/${id}`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      
      if (res.ok) {
        const data: MessageResponse[] = await res.json();
        
        const nestedMessages = await Promise.all(
             data.map(msg => parseHistoryContent(msg.content, msg.id.toString(), msg.role, msg.report, msg.created_at))
        );
        
        const formattedMessages: Message[] = nestedMessages.flat();
        
        setMessages(formattedMessages);
        setConversationId(id);

        const lastWorkflowMessage = [...formattedMessages].reverse().find(
            m => m.type === "workflow" && (m.content as any).workflow?.finalState?.messages
        );

        if (lastWorkflowMessage) {
            _setState({
                messages: (lastWorkflowMessage.content as any).workflow.finalState.messages
            });
        } else {
            const stateMessages = formattedMessages.map(m => {
                let content = "";
                if (m.type === "text") {
                    content = m.content as string;
                } else if (m.type === "workflow") {
                    const workflow = (m.content as any).workflow;
                    const reporterStep = workflow.steps.find((s: any) => s.agentId === "reporter" || s.agentName === "reporter");
                    if (reporterStep) {
                        const thinkingTask = reporterStep.tasks.find((t: any) => t.type === "thinking");
                        content = thinkingTask?.payload?.text || "";
                    } else {
                        const lastStep = workflow.steps[workflow.steps.length - 1];
                        const lastTask = lastStep?.tasks.find((t: any) => t.type === "thinking");
                        content = lastTask?.payload?.text || "";
                    }
                }
                return {
                    role: m.role,
                    content: content
                };
            }).filter(m => m.content);
            
            _setState({ messages: stateMessages });
        }
      }
    } catch (error) {
      console.error("Failed to load conversation", error);
    } finally {
      setLoading(false);
    }
  };

  const handleNewChat = () => {
    clearMessages();
    setIsSidebarOpen(false);
  };

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    if (!confirm("确定要删除这个对话吗？")) return;

    try {
        const token = localStorage.getItem("token");
        const res = await fetch(`${env.NEXT_PUBLIC_API_URL}/history/conversations/${id}`, {
            method: "DELETE",
            headers: {
                Authorization: `Bearer ${token}`,
            },
        });
        if (res.ok) {
            setConversations(prev => prev.filter(c => c.id !== id));
            if (conversationId === id) {
                clearMessages();
            }
        }
    } catch (error) {
        console.error("Failed to delete conversation", error);
    }
  };

  return (
    <>
    {/* Mobile Toggle */}
    <button 
        className="fixed left-4 top-4 z-50 md:hidden rounded-lg bg-white p-2 shadow-sm border border-gray-200"
        onClick={() => setIsSidebarOpen(!isSidebarOpen)}
    >
        {isSidebarOpen ? <X className="h-5 w-5 text-gray-600" /> : <Menu className="h-5 w-5 text-gray-600" />}
    </button>

    {/* Backdrop for mobile */}
    <AnimatePresence>
        {isSidebarOpen && (
            <motion.div 
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 z-40 bg-black/20 backdrop-blur-sm md:hidden"
                onClick={() => setIsSidebarOpen(false)}
            />
        )}
    </AnimatePresence>

    <div className={cn(
        "fixed inset-y-0 left-0 z-50 flex w-[280px] flex-col border-r border-gray-200/60 bg-gray-50/80 backdrop-blur-xl transition-transform duration-300 ease-in-out md:translate-x-0 md:relative",
        isSidebarOpen ? "translate-x-0" : "-translate-x-full",
        className
    )}>
      <div className="p-4 pt-16 md:pt-4">
        <button
          onClick={handleNewChat}
          className="group flex w-full items-center gap-3 rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm font-medium text-gray-700 shadow-sm transition-all hover:bg-gray-50 hover:shadow hover:border-blue-200 hover:text-primary active:scale-[0.98]"
        >
          <div className="flex h-6 w-6 items-center justify-center rounded-full bg-gray-100 text-gray-500 group-hover:bg-blue-100 group-hover:text-primary transition-colors">
             <Plus className="h-4 w-4" />
          </div>
          <span>开启新对话</span>
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 pb-4">
        <div className="mb-2 px-2 text-xs font-semibold text-gray-400 uppercase tracking-wider">历史记录</div>
        <div className="space-y-1">
          {conversations.map((conv) => (
            <div
              key={conv.id}
              onClick={() => loadConversation(conv.id)}
              className={cn(
                "group relative flex cursor-pointer items-center gap-3 rounded-lg px-3 py-3 transition-all",
                conversationId === conv.id 
                    ? "bg-white text-gray-900 shadow-sm ring-1 ring-gray-200/50" 
                    : "text-gray-600 hover:bg-gray-100/50 hover:text-gray-900"
              )}
            >
              <MessageSquare className={cn(
                  "h-4 w-4 shrink-0 transition-colors", 
                  conversationId === conv.id ? "text-primary" : "text-gray-400 group-hover:text-gray-500"
              )} />
              <div className="flex-1 overflow-hidden">
                <p className="truncate text-sm font-medium">
                  {conv.title || "新的对话"}
                </p>
                <p className="truncate text-[10px] text-gray-400 mt-0.5">
                  {new Date(conv.updated_at).toLocaleDateString()} {new Date(conv.updated_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                </p>
              </div>
              <button
                onClick={(e) => handleDelete(e, conv.id)}
                className="opacity-0 transition-all hover:text-red-500 hover:bg-red-50 p-1.5 rounded-md group-hover:opacity-100"
                title="删除"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>
      
      {/* User profile section placeholder at bottom if needed */}
      {/* <div className="border-t border-gray-200 p-4">...</div> */}
    </div>
    </>
  );
}