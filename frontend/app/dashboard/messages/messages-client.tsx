"use client";

import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast-provider";
import type { Conversation, DirectoryEntry, Message } from "@/types";

interface Contact {
  user_id: string;
  full_name: string;
  designation: string | null;
  email: string;
}

function initials(name: string): string {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? "")).toUpperCase();
}

function timeAgo(iso: string): string {
  const minutes = Math.floor((Date.now() - new Date(iso).getTime()) / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return new Date(iso).toLocaleDateString();
}

function Bubble({ name }: { name: string }) {
  return (
    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
      {initials(name)}
    </div>
  );
}

export function MessagesClient({
  currentUserId,
  initialConversations,
}: {
  currentUserId: string;
  initialConversations: Conversation[];
}) {
  const { toast } = useToast();
  const storageKey = `messages:activeContact:${currentUserId}`;
  const [conversations, setConversations] = useState<Conversation[]>(initialConversations);
  // Starts empty — whatever the user last had open (or closed) is restored from
  // sessionStorage below, so navigating away and back respects an explicit close.
  const [activeContact, setActiveContact] = useState<Contact | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<DirectoryEntry[]>([]);
  const [searching, setSearching] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const refreshConversations = () => {
    fetch("/api/messages/conversations")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => data && setConversations(data))
      .catch(() => {});
  };

  const loadThread = (userId: string) => {
    fetch(`/api/messages/with/${userId}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setMessages(data);
      })
      .catch(() => {});
  };

  useEffect(() => {
    try {
      const saved = sessionStorage.getItem(storageKey);
      if (saved) setActiveContact(JSON.parse(saved));
    } catch {
      // ignore — worst case the thread just starts closed
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    try {
      if (activeContact) sessionStorage.setItem(storageKey, JSON.stringify(activeContact));
      else sessionStorage.removeItem(storageKey);
    } catch {
      // ignore
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeContact]);

  useEffect(() => {
    const interval = setInterval(refreshConversations, 10000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!activeContact) return;
    loadThread(activeContact.user_id);
    const interval = setInterval(() => loadThread(activeContact.user_id), 4000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeContact?.user_id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (query.trim().length === 0) {
      setResults([]);
      return;
    }
    setSearching(true);
    const handle = setTimeout(() => {
      fetch(`/api/messages/directory?q=${encodeURIComponent(query.trim())}`)
        .then((res) => (res.ok ? res.json() : []))
        .then((data) => setResults(data ?? []))
        .catch(() => setResults([]))
        .finally(() => setSearching(false));
    }, 300);
    return () => clearTimeout(handle);
  }, [query]);

  const openConversation = (contact: Contact) => {
    setActiveContact(contact);
    setMessages([]);
    setQuery("");
    setResults([]);
    // Mark it read locally right away; the server marks it read on thread fetch.
    setConversations((prev) =>
      prev.map((c) => (c.user_id === contact.user_id ? { ...c, unread_count: 0 } : c))
    );
  };

  const closeConversation = () => {
    setActiveContact(null);
    setMessages([]);
  };

  const handleSend = async () => {
    const body = draft.trim();
    if (!body || !activeContact) return;
    setSending(true);
    try {
      const res = await fetch("/api/messages", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ recipient_id: activeContact.user_id, body }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to send message";
        toast({ variant: "destructive", title: "Send failed", description: message });
        return;
      }
      setDraft("");
      setMessages((prev) => [...prev, data]);
      refreshConversations();
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-10rem)] gap-4 overflow-hidden rounded-lg border border-border">
      <div className="flex w-72 shrink-0 flex-col border-r border-border bg-card">
        <div className="border-b border-border p-3">
          <Input
            placeholder="Search by name or email..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>

        <div className="flex-1 overflow-y-auto">
          {query.trim().length > 0 ? (
            <div className="flex flex-col">
              {searching && <p className="px-3 py-4 text-sm text-muted-foreground">Searching...</p>}
              {!searching && results.length === 0 && (
                <p className="px-3 py-4 text-sm text-muted-foreground">No one found.</p>
              )}
              {results.map((r) => (
                <button
                  key={r.user_id}
                  onClick={() =>
                    openConversation({
                      user_id: r.user_id,
                      full_name: r.full_name,
                      designation: r.designation,
                      email: r.email,
                    })
                  }
                  className="flex items-center gap-3 px-3 py-2.5 text-left hover:bg-accent"
                >
                  <Bubble name={r.full_name} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{r.full_name}</p>
                    <p className="truncate text-xs text-muted-foreground">{r.email}</p>
                  </div>
                </button>
              ))}
            </div>
          ) : conversations.length === 0 ? (
            <p className="px-3 py-6 text-center text-sm text-muted-foreground">
              No conversations yet. Search above to message a colleague.
            </p>
          ) : (
            conversations.map((c) => (
              <button
                key={c.user_id}
                onClick={() =>
                  openConversation({
                    user_id: c.user_id,
                    full_name: c.full_name,
                    designation: c.designation,
                    email: c.email,
                  })
                }
                className={`flex w-full items-center gap-3 px-3 py-2.5 text-left hover:bg-accent ${
                  activeContact?.user_id === c.user_id ? "bg-accent" : ""
                }`}
              >
                <Bubble name={c.full_name} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate text-sm font-medium">{c.full_name}</p>
                    <span className="shrink-0 text-[11px] text-muted-foreground">
                      {timeAgo(c.last_message_at)}
                    </span>
                  </div>
                  <p className="truncate text-xs text-muted-foreground">
                    {c.last_message_from_me ? "You: " : ""}
                    {c.last_message}
                  </p>
                </div>
                {c.unread_count > 0 && (
                  <span className="flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full bg-primary px-1.5 text-[11px] font-semibold text-primary-foreground">
                    {c.unread_count}
                  </span>
                )}
              </button>
            ))
          )}
        </div>
      </div>

      <div className="flex flex-1 flex-col bg-background">
        {!activeContact ? (
          <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
            Search for a colleague to start a conversation.
          </div>
        ) : (
          <>
            <div className="flex items-center gap-3 border-b border-border p-3">
              <Bubble name={activeContact.full_name} />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{activeContact.full_name}</p>
                <p className="truncate text-xs text-muted-foreground">
                  {activeContact.designation ?? activeContact.email}
                </p>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={closeConversation}
                title="Close chat"
                aria-label="Close chat"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>

            <div className="flex-1 overflow-y-auto p-4">
              {messages.length === 0 ? (
                <p className="text-center text-sm text-muted-foreground">
                  No messages yet. Say hello!
                </p>
              ) : (
                <div className="flex flex-col gap-2">
                  {messages.map((m) => {
                    const fromMe = m.sender_id === currentUserId;
                    return (
                      <div key={m.id} className={`flex ${fromMe ? "justify-end" : "justify-start"}`}>
                        <div
                          className={`max-w-[70%] rounded-lg px-3 py-2 text-sm ${
                            fromMe
                              ? "bg-primary text-primary-foreground"
                              : "bg-secondary text-secondary-foreground"
                          }`}
                        >
                          <p className="whitespace-pre-wrap break-words">{m.body}</p>
                          <p
                            className={`mt-1 text-[10px] ${
                              fromMe ? "text-primary-foreground/70" : "text-muted-foreground"
                            }`}
                          >
                            {new Date(m.created_at).toLocaleTimeString(undefined, {
                              hour: "2-digit",
                              minute: "2-digit",
                            })}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                  <div ref={bottomRef} />
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="flex gap-2 border-t border-border p-3"
            >
              <Input
                placeholder="Type a message..."
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                disabled={sending}
              />
              <Button type="submit" disabled={sending || !draft.trim()}>
                Send
              </Button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
