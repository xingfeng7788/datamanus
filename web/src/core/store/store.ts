import { create } from "zustand";

import { type ChatEvent, chatStream } from "../api";
import { chatStream as mockChatStream } from "../api/mock";
import {
  type WorkflowMessage,
  type Message,
  type TextMessage,
} from "../messaging";
import { clone } from "../utils";
import { WorkflowEngine } from "../workflow";

export const useStore = create<{
  messages: Message[];
  conversationId: number | undefined;
  responding: boolean;
  state: {
    messages: { role: string; content: string }[];
  };
}>(() => ({
  messages: [],
  conversationId: undefined,
  responding: false,
  state: {
    messages: [],
  },
}));

export function addMessage(message: Message) {
  useStore.setState((state) => ({ messages: [...state.messages, message] }));
  return message;
}

export function setMessages(messages: Message[]) {
  useStore.setState({ messages });
}

export function setConversationId(conversationId: number | undefined) {
  useStore.setState({ conversationId });
}

export function updateMessage(message: Partial<Message> & { id: string }) {
  useStore.setState((state) => {
    const index = state.messages.findIndex((m) => m.id === message.id);
    if (index === -1) {
      return state;
    }
    const newMessage = clone({
      ...state.messages[index],
      ...message,
    } as Message);
    return {
      messages: [
        ...state.messages.slice(0, index),
        newMessage,
        ...state.messages.slice(index + 1),
      ],
    };
  });
}

export async function sendMessage(
  message: Message,
  params: {
    deepThinkingMode: boolean;
    searchBeforePlanning: boolean;
  },
  files: File[] = [],
  options: { abortSignal?: AbortSignal } = {},
) {
  if (files && files.length > 0) {
    (message as any).files = files.map((f) => ({
      name: f.name,
      url: URL.createObjectURL(f),
      type: f.type.startsWith("image/") ? "image" : "file",
    }));
  }
  addMessage(message);
  let stream: AsyncIterable<ChatEvent>;
  if (window.location.search.includes("mock")) {
    stream = mockChatStream(message);
  } else {
    stream = await chatStream(
      message, 
      useStore.getState().state, 
      {
        ...params,
        conversationId: useStore.getState().conversationId,
      }, 
      files,
      options
    );
  }
  setResponding(true);

  let textMessage: TextMessage | null = null;
  let hasWorkflow = false;
  const simpleChatMessages: { role: string; content: string }[] = [];
  // Capture current history to append to later
  const currentHistory = useStore.getState().state.messages;
  
  // Throttle control
  let lastTextUpdate = 0;

  try {
    for await (const event of stream) {
      switch (event.type) {
        case "metadata":
          setConversationId(event.data.conversation_id);
          break;
        case "start_of_agent":
          textMessage = {
            id: event.data.agent_id,
            role: "assistant",
            type: "text",
            content: "",
          };
          addMessage(textMessage);
          lastTextUpdate = 0;
          break;
        case "message":
          if (textMessage) {
            textMessage.content += event.data.delta.content;
            const now = Date.now();
            if (now - lastTextUpdate > 50) {
              updateMessage({
                id: textMessage.id,
                content: textMessage.content,
              });
              lastTextUpdate = now;
            }
          }
          break;
        case "end_of_agent":
          if (textMessage) {
             // Ensure final state is updated
             updateMessage({
                id: textMessage.id,
                content: textMessage.content,
             });
             simpleChatMessages.push({ role: "assistant", content: textMessage.content });
          }
          textMessage = null;
          break;
        case "start_of_workflow":
          hasWorkflow = true;
          const workflowEngine = new WorkflowEngine();
          const workflow = workflowEngine.start(event);
          const workflowMessage: WorkflowMessage = {
            id: event.data.workflow_id,
            role: "assistant",
            type: "workflow",
            content: { workflow: workflow },
          };
          addMessage(workflowMessage);
          
          let lastWorkflowUpdate = 0;
          for await (const updatedWorkflow of workflowEngine.run(stream)) {
            const now = Date.now();
            if (now - lastWorkflowUpdate > 50) {
              updateMessage({
                id: workflowMessage.id,
                content: { workflow: updatedWorkflow },
              });
              lastWorkflowUpdate = now;
            }
          }
          // Ensure final state is updated
          updateMessage({
            id: workflowMessage.id,
            content: { workflow: workflowEngine.workflow },
          });
          
          _setState({
            messages: workflow.finalState?.messages ?? [],
          });
          break;
        default:
          break;
      }
    }
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") {
      return;
    }
    throw e;
  } finally {
    setResponding(false);
    
    // Update state for simple chat (non-workflow)
    if (!hasWorkflow && simpleChatMessages.length > 0) {
        const userContent = typeof message.content === 'string' ? message.content : JSON.stringify(message.content);
        _setState({
            messages: [
                ...currentHistory,
                { role: "user", content: userContent },
                ...simpleChatMessages
            ]
        });
    }
  }
  return message;
}

export function clearMessages() {
  useStore.setState({ 
    messages: [], 
    conversationId: undefined,
    state: { messages: [] }
  });
}

export function setResponding(responding: boolean) {
  useStore.setState({ responding });
}

export function _setState(state: {
  messages: { role: string; content: string }[];
}) {
  useStore.setState({ state });
}
