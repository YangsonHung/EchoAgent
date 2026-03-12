import type { ReactNode } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import type { StreamEvent } from '@/lib/sse';
import { useConversationStream } from '@/lib/sse';

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

function createStreamingResponse(events: StreamEvent[]) {
  const encoder = new TextEncoder();

  return new Response(
    new ReadableStream<Uint8Array>({
      start(controller) {
        events.forEach((event) => {
          queueMicrotask(() => {
            controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));
          });
        });
      },
      cancel() {
        return undefined;
      },
    }),
    {
      status: 200,
      headers: {
        'Content-Type': 'text/event-stream',
      },
    }
  );
}

describe('useConversationStream', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('keeps one active connection while incoming stream events update drafts', async () => {
    const fetchMock = vi.fn(async () =>
      createStreamingResponse([
        {
          event: 'message_started',
          conversation_id: 'conversation-1',
          reply_job_id: 'reply-job-1',
        },
        {
          event: 'message_delta',
          conversation_id: 'conversation-1',
          reply_job_id: 'reply-job-1',
          content: '你好，',
        },
        {
          event: 'message_delta',
          conversation_id: 'conversation-1',
          reply_job_id: 'reply-job-1',
          content: '这里是测试流。',
        },
      ])
    );
    vi.stubGlobal('fetch', fetchMock);

    const { result, unmount } = renderHook(
      () => useConversationStream('conversation-1', true),
      { wrapper: createWrapper() }
    );

    await waitFor(() => {
      expect(result.current.connectionState).toBe('connected');
    });

    await waitFor(() => {
      expect(result.current.drafts).toHaveLength(1);
      expect(result.current.drafts[0]?.content).toBe('你好，这里是测试流。');
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);

    unmount();
  });
});
