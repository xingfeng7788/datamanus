'use client'

import { useEffect, memo } from "react";
import { CHAT_MODE, APP_TYPE, IFER_TYPE } from "~/lib/protocol";
import { ChatRecord } from "./record";
import { ChatInput, ChatVadInput, ChatStreamInput } from "./input";
import { 
    useSentioChatModeStore, 
    useSentioThemeStore,
    useSentioAsrStore
} from "~/lib/store/sentio";

function FreedomChatBot() {
    const { chatMode } = useSentioChatModeStore();
    const { infer_type } = useSentioAsrStore();

    if (chatMode === CHAT_MODE.IMMSERSIVE) {
        return (
            <div className="flex flex-col h-[calc(100vh-64px)] w-full relative">
                <div className="flex-1 overflow-hidden flex flex-row justify-end">
                    <div className="w-full md:w-2/3 lg:w-2/5 flex flex-col">
                        <ChatRecord />
                    </div>
                </div>
                <div className="w-full flex justify-center py-3 md:py-4 px-4 z-0 bg-white/80 backdrop-blur-sm border-t border-gray-200/50">
                    <div className="w-full max-w-2xl flex justify-center">
                        {infer_type == IFER_TYPE.NORMAL ? <ChatVadInput/> : <ChatStreamInput />}
                    </div>
                </div>
            </div>
        )
    }

    return (
        <div className="flex flex-row h-[calc(100vh-64px)] w-full relative overflow-hidden">
            {/* Left side: Placeholder for Digital Human (Live2D occupies the absolute background) */}
            <div className="hidden lg:flex lg:w-3/5 h-full pointer-events-none items-center justify-center">
                {/* Space reserved for Digital Human on the left */}
            </div>

            {/* Right side: Chat interface */}
            <div className="w-full lg:w-2/5 h-full flex flex-col bg-white/80 backdrop-blur-xl border-l border-gray-200/50 shadow-xl z-0">
                <div className="flex-1 overflow-hidden flex flex-col">
                    <ChatRecord />
                </div>
                <div className="w-full flex justify-center py-3 px-4 bg-gradient-to-t from-gray-50/90 to-white/50 backdrop-blur-sm border-t border-gray-200/50">
                    <div className="w-full max-w-xl flex justify-center">
                        <ChatInput />
                    </div>
                </div>
            </div>
        </div>
    )
}

function ChatBot() {
    const { theme } = useSentioThemeStore();
    switch (theme) {
        case APP_TYPE.FREEDOM:
            return <FreedomChatBot />
        default:
            return <FreedomChatBot />
    }
}

export default memo(ChatBot);