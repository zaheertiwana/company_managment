import { serverApiFetch } from "@/lib/server-api";
import type { Conversation, CurrentUser } from "@/types";

import { MessagesClient } from "./messages-client";

export default async function MessagesPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const conversations = await serverApiFetch<Conversation[]>("/api/messages/conversations").catch(
    () => [] as Conversation[]
  );

  return <MessagesClient currentUserId={currentUser.id} initialConversations={conversations} />;
}
