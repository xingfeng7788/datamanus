import { env } from "~/env";

import { type Message } from "../messaging";
import { fetchStream } from "../sse";

import { type ChatEvent } from "./types";

const fileToBase64 = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = () => resolve(reader.result as string);
    reader.onerror = (error) => reject(error);
  });
};

export async function chatStream(
  userMessage: Message,
  state: { messages: { role: string; content: string }[] },
  params: { 
    deepThinkingMode: boolean; 
    searchBeforePlanning: boolean;
    conversationId?: number;
  },
  files: File[] = [],
  options: { abortSignal?: AbortSignal } = {},
) {
  const token = localStorage.getItem("token");
  
  let messagePayload: any = userMessage;
  
  if (files && files.length > 0) {
    const contentItems: any[] = [
        { type: "text", text: typeof userMessage.content === 'string' ? userMessage.content : JSON.stringify(userMessage.content) }
    ];
    
    for (const file of files) {
        try {
            const base64 = await fileToBase64(file);
            const isImage = file.type.startsWith("image/");
            contentItems.push({ 
                type: isImage ? "image" : "file", 
                url: base64, // Backend accepts 'url' for both now
                image_url: isImage ? base64 : undefined, // Keep image_url for images just in case
                file_name: file.name
            });
        } catch (e) {
            console.error("Failed to convert file to base64", e);
        }
    }
    
    messagePayload = { ...userMessage, content: contentItems };
  }

  return fetchStream<ChatEvent>(env.NEXT_PUBLIC_API_URL + "/chat/stream", {
    headers: {
      "Authorization": `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      messages: [...state.messages, messagePayload],
      conversation_id: params.conversationId,
      deep_thinking_mode: params.deepThinkingMode,
      search_before_planning: params.searchBeforePlanning,
      debug:
        location.search.includes("debug") &&
        !location.search.includes("debug=false"),
    }),
    signal: options.abortSignal,
  });
}
