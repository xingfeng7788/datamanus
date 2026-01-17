import { type Workflow } from "../workflow";

export type MessageRole = "user" | "assistant";

interface GenericMessage<
  T extends string,
  C extends Record<string, unknown> | string,
> {
  id: string;
  role: MessageRole;
  type: T;
  content: C;
  created_at?: string;
}

export interface TextMessage extends GenericMessage<"text", string> {
  files?: { name: string; url: string; type: "image" | "file" }[];
}

export interface WorkflowMessage
  extends GenericMessage<"workflow", { workflow: Workflow }> {}

export type Message = TextMessage | WorkflowMessage;
