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
    return (
        <div className="flex flex-col h-[calc(100vh-64px)] w-full relative">
            <div className="flex-1 overflow-hidden flex flex-col items-center">
                <ChatRecord />
            </div>
            <div className="w-full flex justify-center py-4 md:py-6 px-4 z-20">
                <div className="w-full max-w-4xl flex justify-center">
                    {chatMode == CHAT_MODE.IMMSERSIVE ? (infer_type == IFER_TYPE.NORMAL ? <ChatVadInput/> : <ChatStreamInput />) : <ChatInput />}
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