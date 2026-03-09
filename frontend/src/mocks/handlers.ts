import { HttpResponse, delay, http, type RequestHandler } from 'msw';
import type {
  AgentProfileRead,
  ConversationDetail,
  ConversationRead,
  MessageRead,
  UserRead,
} from '@/lib/api/generated/models';

type MockUser = UserRead & {
  password: string;
};

const demoUserId = '5b4f7adb-b34f-41eb-a95d-ecf3f46eca02';
const initialConversationId = '4b436299-c183-42f3-bf99-8bf95e8f57d7';
const secondaryConversationId = '114e4ded-2782-4656-b67a-f9f37b0d7b18';

const users: MockUser[] = [
  {
    id: demoUserId,
    email: 'demo@echoagent.ai',
    password: 'EchoAgent8',
    full_name: 'EchoAgent Demo',
    is_active: true,
    is_superuser: false,
    is_verified: false,
  },
];

const tokens = new Map<string, string>();
const agentProfiles = new Map<string, AgentProfileRead>([
  [
    demoUserId,
    {
      id: '2b785a9c-c8ca-4d64-9158-6a980ef1193d',
      persona_prompt: '你是一名能快速识别用户意图并推进转化的顾问。',
      style_prompt: '用短句，先结论，再补下一步建议。',
      preset_name: '成交型',
      active_platform: 'wechat',
      auto_reply_enabled: true,
      default_model_key: 'reply-primary',
    },
  ],
]);

const conversationsByUser = new Map<string, ConversationRead[]>([
  [
    demoUserId,
    [
      {
        id: initialConversationId,
        title: '微信成交线索',
        platform: 'wechat',
        remote_conversation_id: 'wx-demo-001',
        last_message_at: minutesAgo(4),
        status: 'active',
        sync_mode: 'incremental',
      },
      {
        id: secondaryConversationId,
        title: '小红书售后咨询',
        platform: 'xiaohongshu',
        remote_conversation_id: 'xhs-demo-002',
        last_message_at: minutesAgo(35),
        status: 'active',
        sync_mode: 'full',
      },
    ],
  ],
]);

const messagesByConversation = new Map<string, MessageRead[]>([
  [
    initialConversationId,
    [
      createMessage({
        id: '8599b2f1-54be-4a42-aac9-a9af60388968',
        conversationId: initialConversationId,
        content: '你好，我想了解下现在还有没有体验装？',
        occurredAt: minutesAgo(18),
        role: 'user',
        senderType: 'platform_user',
        status: 'received',
      }),
      createMessage({
        id: '0399db3e-87b4-4b19-8040-c9ff6e4d9136',
        conversationId: initialConversationId,
        content: '有的，我先帮你确认库存和适合你的版本。',
        occurredAt: minutesAgo(16),
        role: 'assistant',
        senderType: 'agent',
        status: 'sent',
      }),
      createMessage({
        id: 'da0f7887-0538-49ec-b06b-f058f9bfb845',
        conversationId: initialConversationId,
        content: '可以，顺便告诉我发货要多久。',
        occurredAt: minutesAgo(4),
        role: 'user',
        senderType: 'platform_user',
        status: 'received',
      }),
    ],
  ],
  [
    secondaryConversationId,
    [
      createMessage({
        id: 'd25a22a8-f1b4-4fa3-bc9e-f4a65052066f',
        conversationId: secondaryConversationId,
        content: '收到货了，但我想换个颜色。',
        occurredAt: minutesAgo(40),
        role: 'user',
        senderType: 'platform_user',
        status: 'received',
      }),
      createMessage({
        id: 'a0ba01f8-6ad7-4c3c-a7e4-4260f3ea4ca4',
        conversationId: secondaryConversationId,
        content: '可以处理，麻烦把订单号和期望颜色发给我。',
        occurredAt: minutesAgo(35),
        role: 'assistant',
        senderType: 'human',
        status: 'sent',
      }),
    ],
  ],
]);

const streamedConversationIds = new Set<string>();

export const handlers: RequestHandler[] = [
  http.post('*/api/v1/auth/register', async ({ request }) => {
    await delay(180);
    const payload = (await request.json()) as {
      email?: string;
      password?: string;
      full_name?: string | null;
    };

    if (!payload.email || !payload.password) {
      return HttpResponse.json(
        {
          detail: [{ loc: ['body', 'email'], msg: '邮箱和密码不能为空' }],
        },
        { status: 422 }
      );
    }

    if (users.some((item) => item.email === payload.email)) {
      return HttpResponse.json(
        { detail: 'REGISTER_USER_ALREADY_EXISTS' },
        { status: 400 }
      );
    }

    const nextUser: MockUser = {
      id: crypto.randomUUID(),
      email: payload.email,
      password: payload.password,
      full_name: payload.full_name ?? null,
      is_active: true,
      is_superuser: false,
      is_verified: false,
    };

    users.push(nextUser);
    agentProfiles.set(nextUser.id, createDefaultProfile());
    conversationsByUser.set(nextUser.id, []);

    return HttpResponse.json(stripPassword(nextUser), { status: 201 });
  }),

  http.post('*/api/v1/auth/jwt/login', async ({ request }) => {
    await delay(120);
    const form = await request.formData();
    const email = String(form.get('username') ?? '');
    const password = String(form.get('password') ?? '');
    const user = users.find((item) => item.email === email && item.password === password);

    if (!user) {
      return HttpResponse.json({ detail: 'LOGIN_BAD_CREDENTIALS' }, { status: 400 });
    }

    const token = `mock-token-${user.id}`;
    tokens.set(token, user.id);

    return HttpResponse.json({
      access_token: token,
      token_type: 'bearer',
    });
  }),

  http.post('*/api/v1/auth/jwt/logout', async ({ request }) => {
    const token = getBearerToken(request);
    if (token) {
      tokens.delete(token);
    }

    return new HttpResponse(null, { status: 200 });
  }),

  http.get('*/api/v1/users/me', async ({ request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    return HttpResponse.json(stripPassword(user));
  }),

  http.get('*/api/v1/settings/agent', async ({ request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    return HttpResponse.json(getProfileForUser(user.id));
  }),

  http.patch('*/api/v1/settings/agent', async ({ request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    const payload = (await request.json()) as AgentProfileRead;
    if (!payload.default_model_key) {
      return HttpResponse.json(
        { detail: { code: 'INVALID_MODEL_KEY', reason: '模型 key 不能为空。' } },
        { status: 422 }
      );
    }

    const nextProfile: AgentProfileRead = {
      id: getProfileForUser(user.id).id,
      persona_prompt: payload.persona_prompt ?? '',
      style_prompt: payload.style_prompt ?? '',
      preset_name: payload.preset_name ?? null,
      active_platform: payload.active_platform ?? 'wechat',
      auto_reply_enabled: payload.auto_reply_enabled ?? true,
      default_model_key: payload.default_model_key,
    };

    agentProfiles.set(user.id, nextProfile);
    return HttpResponse.json(nextProfile);
  }),

  http.get('*/api/v1/conversations', async ({ request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    const conversations = [...(conversationsByUser.get(user.id) ?? [])].sort((left, right) =>
      right.last_message_at.localeCompare(left.last_message_at)
    );

    return HttpResponse.json(conversations);
  }),

  http.get('*/api/v1/conversations/:conversationId', async ({ params, request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    const conversation = getConversationForUser(user.id, String(params.conversationId));
    if (!conversation) {
      return HttpResponse.json({ detail: 'Conversation not found' }, { status: 404 });
    }

    const payload: ConversationDetail = {
      conversation,
      messages: getMessages(conversation.id),
    };

    return HttpResponse.json(payload);
  }),

  http.get('*/api/v1/conversations/:conversationId/messages', async ({ params, request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    const conversation = getConversationForUser(user.id, String(params.conversationId));
    if (!conversation) {
      return HttpResponse.json({ detail: 'Conversation not found' }, { status: 404 });
    }

    return HttpResponse.json(getMessages(conversation.id));
  }),

  http.post('*/api/v1/conversations/:conversationId/messages', async ({ params, request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    const conversation = getConversationForUser(user.id, String(params.conversationId));
    if (!conversation) {
      return HttpResponse.json({ detail: 'Conversation not found' }, { status: 404 });
    }

    const profile = getProfileForUser(user.id);

    if (profile.auto_reply_enabled) {
      return HttpResponse.json(
        {
          detail: {
            code: 'AUTO_REPLY_ENABLED',
            reason: 'Disable automatic reply before sending a manual message.',
          },
        },
        { status: 409 }
      );
    }

    const payload = (await request.json()) as { content?: string };
    const content = payload.content?.trim();

    if (!content) {
      return HttpResponse.json(
        { detail: [{ loc: ['body', 'content'], msg: '内容不能为空' }] },
        { status: 422 }
      );
    }

    const message = createMessage({
      id: crypto.randomUUID(),
      conversationId: conversation.id,
      content,
      occurredAt: new Date().toISOString(),
      role: 'assistant',
      senderType: 'human',
      status: 'sent',
      remoteMessageId: `mock-remote-${crypto.randomUUID().slice(0, 8)}`,
    });

    messagesByConversation.set(conversation.id, [...getMessages(conversation.id), message]);
    touchConversation(user.id, conversation.id, message.occurred_at);

    return HttpResponse.json(message, { status: 201 });
  }),

  http.get('*/api/v1/conversations/:conversationId/events', async ({ params, request }) => {
    const user = requireUser(request);
    if (user instanceof HttpResponse) {
      return user;
    }

    const conversationId = String(params.conversationId);
    const conversation = getConversationForUser(user.id, conversationId);

    if (!conversation) {
      return HttpResponse.json({ detail: 'Conversation not found' }, { status: 404 });
    }

    return createStreamResponse({
      conversationId,
      request,
      userId: user.id,
    });
  }),
];

function stripPassword(user: MockUser): UserRead {
  return {
    id: user.id,
    email: user.email,
    full_name: user.full_name ?? null,
    is_active: user.is_active,
    is_superuser: user.is_superuser,
    is_verified: user.is_verified,
  };
}

function getProfileForUser(userId: string): AgentProfileRead {
  return agentProfiles.get(userId) ?? createDefaultProfile();
}

function requireUser(request: Request) {
  const token = getBearerToken(request);
  const userId = token ? tokens.get(token) : undefined;

  if (!userId) {
    return HttpResponse.json({ detail: 'Unauthorized' }, { status: 401 });
  }

  const user = users.find((item) => item.id === userId);
  if (!user) {
    return HttpResponse.json({ detail: 'Unauthorized' }, { status: 401 });
  }

  return user;
}

function getConversationForUser(userId: string, conversationId: string) {
  return (conversationsByUser.get(userId) ?? []).find((item) => item.id === conversationId) ?? null;
}

function getMessages(conversationId: string) {
  return [...(messagesByConversation.get(conversationId) ?? [])].sort((left, right) =>
    left.occurred_at.localeCompare(right.occurred_at)
  );
}

function touchConversation(userId: string, conversationId: string, timestamp: string) {
  const conversations = conversationsByUser.get(userId) ?? [];
  conversationsByUser.set(
    userId,
    conversations.map((item) =>
      item.id === conversationId
        ? {
            ...item,
            last_message_at: timestamp,
          }
        : item
    )
  );
}

function createDefaultProfile(): AgentProfileRead {
  return {
    id: crypto.randomUUID(),
    persona_prompt: '',
    style_prompt: '',
    preset_name: null,
    active_platform: 'wechat',
    auto_reply_enabled: true,
    default_model_key: 'reply-primary',
  };
}

function createMessage(input: {
  id: string;
  conversationId: string;
  content: string;
  occurredAt: string;
  role: MessageRead['role'];
  senderType: MessageRead['sender_type'];
  status: MessageRead['status'];
  remoteMessageId?: string;
}): MessageRead {
  return {
    id: input.id,
    conversation_id: input.conversationId,
    content: input.content,
    occurred_at: input.occurredAt,
    remote_message_id: input.remoteMessageId,
    role: input.role,
    sender_type: input.senderType,
    status: input.status,
  };
}

function getBearerToken(request: Request) {
  const authorization = request.headers.get('Authorization');
  if (!authorization?.startsWith('Bearer ')) {
    return null;
  }

  return authorization.slice('Bearer '.length);
}

function minutesAgo(minutes: number) {
  return new Date(Date.now() - minutes * 60_000).toISOString();
}

function createStreamResponse({
  conversationId,
  request,
  userId,
}: {
  conversationId: string;
  request: Request;
  userId: string;
}) {
  const profile = getProfileForUser(userId);
  const shouldStream = profile.auto_reply_enabled && !streamedConversationIds.has(conversationId);
  const encoder = new TextEncoder();

  return new HttpResponse(
    new ReadableStream({
      start(controller) {
        const timers: number[] = [];
        let accumulated = '';
        const replyJobId = crypto.randomUUID();

        const enqueueEvent = (payload: Record<string, string | null>) => {
          controller.enqueue(
            encoder.encode(`data: ${JSON.stringify({ conversation_id: conversationId, ...payload })}\n\n`)
          );
        };

        const cleanup = () => {
          timers.forEach((timer) => {
            globalThis.clearTimeout(timer);
          });
          try {
            controller.close();
          } catch {
            return;
          }
        };

        request.signal.addEventListener('abort', cleanup);

        if (!shouldStream) {
          controller.enqueue(encoder.encode(': idle\n\n'));
          return;
        }

        streamedConversationIds.add(conversationId);

        const chunks = ['这边还有体验装，', '今天下单会优先安排发出，', '通常 48 小时内完成揽收。'];

        timers.push(
          globalThis.setTimeout(() => {
            enqueueEvent({
              event: 'message_started',
              reply_job_id: replyJobId,
              content: null,
              error: null,
              status: 'streaming',
            });
          }, 180)
        );

        chunks.forEach((chunk, index) => {
          timers.push(
            globalThis.setTimeout(() => {
              accumulated += chunk;
              enqueueEvent({
                event: 'message_delta',
                reply_job_id: replyJobId,
                content: chunk,
                error: null,
                status: 'streaming',
              });
            }, 420 + index * 220)
          );
        });

        timers.push(
          globalThis.setTimeout(() => {
            const message = createMessage({
              id: crypto.randomUUID(),
              conversationId,
              content: accumulated,
              occurredAt: new Date().toISOString(),
              role: 'assistant',
              senderType: 'agent',
              status: 'sent',
              remoteMessageId: `mock-auto-${replyJobId.slice(0, 8)}`,
            });
            messagesByConversation.set(conversationId, [...getMessages(conversationId), message]);
            touchConversation(userId, conversationId, message.occurred_at);
            enqueueEvent({
              event: 'message_completed',
              reply_job_id: replyJobId,
              content: accumulated,
              error: null,
              status: 'sent',
            });
          }, 1220)
        );
      },
      cancel() {
        return undefined;
      },
    }),
    {
      status: 200,
      headers: {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache',
        Connection: 'keep-alive',
      },
    }
  );
}
