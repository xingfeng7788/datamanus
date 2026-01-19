import { Items } from "../items";
import { UserMinus, UserPlus } from "lucide-react";
import { useSentioChatModeStore, useChatRecordStore, useSentioAsrStore } from "~/lib/store/sentio";
import { CHAT_MODE } from "~/lib/protocol";
import Link from "next/link";

function ChatModeSwitch() {
    const { chatMode, setChatMode } = useSentioChatModeStore();
    const { enable } = useSentioAsrStore();
    const { clearChatRecord } = useChatRecordStore();
    
    const toggleMode = () => {
        if (enable) {
            const newMode = chatMode === CHAT_MODE.IMMSERSIVE ? CHAT_MODE.DIALOGUE : CHAT_MODE.IMMSERSIVE;
            setChatMode(newMode);
            clearChatRecord();   
        } else {
            alert("ASR not enabled");
        }
    }

    return (
        <button
            onClick={toggleMode}
            className="flex items-center gap-2 px-4 py-2 rounded-full bg-white/60 backdrop-blur-md border border-white/40 shadow-sm hover:bg-white/80 hover:shadow-md transition-all active:scale-95 text-gray-700 hover:text-blue-600 group"
        >
            {chatMode === CHAT_MODE.IMMSERSIVE ? <UserMinus className="w-4 h-4 group-hover:stroke-blue-600 transition-colors"/> : <UserPlus className="w-4 h-4 group-hover:stroke-blue-600 transition-colors"/>}
            <span className="text-sm font-medium">
                {chatMode === CHAT_MODE.IMMSERSIVE ? "退出沉浸式" : "沉浸式模式"}
            </span>
        </button>
    )
}

export function Header() {
    return (
        <div className="flex w-full h-[64px] px-6 py-4 justify-between items-center z-50 relative pointer-events-none">
            {/* Replaced LogoBar with simple text or nothing */}
            <Link href="/" className="pointer-events-auto hover:opacity-80 transition-opacity">
                <div className="font-bold text-xl bg-gradient-to-r from-gray-800 to-gray-600 bg-clip-text text-transparent drop-shadow-sm">Digital Human</div>
            </Link>
            <div className="flex flex-row gap-3 items-center pointer-events-auto">
                <ChatModeSwitch />
                <Items />
            </div>
        </div>
    )
}