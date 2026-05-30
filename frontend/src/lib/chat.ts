export type ChatMessage = {
  id: string;
  role: "user" | "agent";
  content: string;
  displayContent?: string;
};

export function createMessage(
  role: ChatMessage["role"],
  content: string,
  displayContent?: string,
): ChatMessage {
  return {
    id: crypto.randomUUID(),
    role,
    content,
    ...(displayContent !== undefined ? { displayContent } : {}),
  };
}
