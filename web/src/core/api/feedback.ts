import { env } from "~/env";

export async function likeMessage(messageId: string, question: string, answer: string) {
  const response = await fetch(env.NEXT_PUBLIC_API_URL + "/feedback/like", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      message_id: messageId,
      question,
      answer,
    }),
  });

  if (!response.ok) {
    throw new Error("Failed to like message");
  }

  return response.json();
}
