import { Items } from "../items";
import { UserMinus, UserPlus } from "lucide-react";
import { useSentioChatModeStore, useChatRecordStore, useSentioAsrStore } from "~/lib/store/sentio";
import { CHAT_MODE } from "~/lib/protocol";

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
            className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/80 border border-gray-200 shadow-sm hover:bg-gray-50 transition-colors"
        >
            {chatMode === CHAT_MODE.IMMSERSIVE ? <UserMinus className="w-4 h-4"/> : <UserPlus className="w-4 h-4"/>}
            <span className="text-sm font-medium">
                {chatMode === CHAT_MODE.IMMSERSIVE ? "Exit Immersive" : "Immersive Mode"}
            </span>
        </button>
    )
}

export function Header() {
    return (
        <div className="flex w-full h-[64px] p-6 justify-between items-center z-10 relative">
            {/* Replaced LogoBar with simple text or nothing */}
            <div className="font-bold text-lg text-gray-800">Digital Human</div>
            <div className="flex flex-row gap-4 items-center">
                <ChatModeSwitch />
                <Items />
            </div>
        </div>
    )
}