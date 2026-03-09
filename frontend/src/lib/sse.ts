import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useEffectEvent, useMemo, useRef, useState } from 'react';
import { buildApiUrl } from './api/config';
import { queryKeys } from './api/sdk';
import { getAccessToken } from './session';

export type StreamEvent = {
  event: 'message_started' | 'message_delta' | 'message_completed' | 'message_failed' | 'job_status';
  conversation_id: string;
  reply_job_id?: string | null;
  content?: string | null;
  status?: string | null;
  error?: string | null;
};

export type StreamDraft = {
  id: string;
  content: string;
  createdAt: number;
  error?: string | null;
  status: 'streaming' | 'completed' | 'failed';
};

export type StreamConnectionState = 'idle' | 'connecting' | 'connected' | 'reconnecting' | 'error';

type DraftRecord = Record<string, StreamDraft>;

export function useConversationStream(conversationId: string | undefined, enabled: boolean) {
  const queryClient = useQueryClient();
  const reconnectTimer = useRef<number | null>(null);
  const [connectionState, setConnectionState] = useState<StreamConnectionState>('idle');
  const [drafts, setDrafts] = useState<DraftRecord>({});
  const [lastError, setLastError] = useState<string | null>(null);

  const invalidateConversation = useEffectEvent(async () => {
    if (!conversationId) {
      return;
    }

    await Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.conversation(conversationId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.messages(conversationId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.conversations }),
    ]);
  });

  const handleEvent = useEffectEvent(async (event: StreamEvent) => {
    const draftId = event.reply_job_id ?? `${event.event}-${event.conversation_id}`;

    if (event.event === 'message_started') {
      setDrafts((current) => ({
        ...current,
        [draftId]: {
          id: draftId,
          content: '',
          createdAt: Date.now(),
          status: 'streaming',
        },
      }));
      return;
    }

    if (event.event === 'message_delta') {
      setDrafts((current) => {
        const existing = current[draftId];

        return {
          ...current,
          [draftId]: {
            id: draftId,
            createdAt: existing?.createdAt ?? Date.now(),
            content: `${existing?.content ?? ''}${event.content ?? ''}`,
            error: null,
            status: 'streaming',
          },
        };
      });
      return;
    }

    if (event.event === 'message_completed') {
      setDrafts((current) => ({
        ...current,
        [draftId]: {
          id: draftId,
          createdAt: current[draftId]?.createdAt ?? Date.now(),
          content: current[draftId]?.content ?? event.content ?? '',
          error: null,
          status: 'completed',
        },
      }));
      await invalidateConversation();
      window.setTimeout(() => {
        setDrafts((current) => {
          const next = { ...current };
          delete next[draftId];
          return next;
        });
      }, 1200);
      return;
    }

    if (event.event === 'message_failed') {
      setDrafts((current) => ({
        ...current,
        [draftId]: {
          id: draftId,
          createdAt: current[draftId]?.createdAt ?? Date.now(),
          content: current[draftId]?.content ?? '',
          error: event.error ?? '自动回复生成失败',
          status: 'failed',
        },
      }));
      setLastError(event.error ?? '自动回复生成失败');
      await invalidateConversation();
    }
  });

  useEffect(() => {
    if (!conversationId || !enabled) {
      setConnectionState('idle');
      setDrafts({});
      setLastError(null);
      return;
    }

    let disposed = false;
    let reconnectAttempt = 0;
    let controller: AbortController | null = null;

    const connect = async () => {
      if (disposed) {
        return;
      }

      controller = new AbortController();
      setConnectionState(reconnectAttempt === 0 ? 'connecting' : 'reconnecting');

      try {
        const token = getAccessToken();
        const response = await fetch(
          buildApiUrl(`/api/v1/conversations/${conversationId}/events`),
          {
            headers: {
              Accept: 'text/event-stream',
              ...(token ? { Authorization: `Bearer ${token}` } : {}),
            },
            signal: controller.signal,
          }
        );

        if (!response.ok || response.body === null) {
          throw new Error(`流式连接失败 (${response.status})`);
        }

        setConnectionState('connected');
        setLastError(null);
        reconnectAttempt = 0;

        await readEventStream(response.body, handleEvent);

        if (disposed) {
          return;
        }

        setConnectionState('reconnecting');
        await invalidateConversation();
        reconnectAttempt += 1;
        reconnectTimer.current = window.setTimeout(() => {
          void connect();
        }, getReconnectDelay(reconnectAttempt));
      } catch (error) {
        if (disposed || controller.signal.aborted) {
          return;
        }

        setLastError(error instanceof Error ? error.message : '流式连接中断');
        setConnectionState('error');
        await invalidateConversation();
        reconnectAttempt += 1;
        reconnectTimer.current = window.setTimeout(() => {
          void connect();
        }, getReconnectDelay(reconnectAttempt));
      }
    };

    void connect();

    return () => {
      disposed = true;

      if (controller) {
        controller.abort();
      }

      if (reconnectTimer.current !== null) {
        window.clearTimeout(reconnectTimer.current);
        reconnectTimer.current = null;
      }
    };
  }, [conversationId, enabled, handleEvent, invalidateConversation]);

  return {
    connectionState,
    drafts: useMemo(
      () => Object.values(drafts).sort((left, right) => left.createdAt - right.createdAt),
      [drafts]
    ),
    lastError,
  };
}

async function readEventStream(
  body: ReadableStream<Uint8Array>,
  onEvent: (event: StreamEvent) => void | Promise<void>
) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();

    if (done) {
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split('\n\n');
    buffer = frames.pop() ?? '';

    for (const frame of frames) {
      const payload = frame
        .split('\n')
        .filter((line) => line.startsWith('data:'))
        .map((line) => line.slice(5).trim())
        .join('');

      if (!payload) {
        continue;
      }

      await onEvent(JSON.parse(payload) as StreamEvent);
    }
  }
}

function getReconnectDelay(attempt: number) {
  return Math.min(4000, 500 * 2 ** attempt);
}
