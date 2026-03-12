import type {
  AgentProfileRead,
  AgentProfileUpdate,
  BearerResponse,
  ConversationDetail,
  ConversationRead,
  ManualMessageCreate,
  MessageRead,
  SimulateIncomingResponse,
  UserCreate,
  UserRead,
} from './generated/models';
import { authJwtLoginApiV1AuthJwtLoginPost, authJwtLogoutApiV1AuthJwtLogoutPost, registerRegisterApiV1AuthRegisterPost } from './generated/endpoints/auth/auth';
import {
  createManualMessageApiV1ConversationsConversationIdMessagesPost,
  getConversationApiV1ConversationsConversationIdGet,
  listConversationMessagesApiV1ConversationsConversationIdMessagesGet,
  listConversationsApiV1ConversationsGet,
} from './generated/endpoints/conversations/conversations';
import { simulateIncomingMessageApiV1PlatformsPlatformSimulateIncomingPost } from './generated/endpoints/platforms/platforms';
import {
  getAgentSettingsApiV1SettingsAgentGet,
  updateAgentSettingsApiV1SettingsAgentPatch,
} from './generated/endpoints/settings/settings';
import { readCurrentUserApiV1UsersMeGet } from './generated/endpoints/users/users';

export type AgentProfile = Required<
  Pick<
    AgentProfileRead,
    | 'active_platform'
    | 'auto_reply_enabled'
    | 'default_model_key'
    | 'persona_prompt'
    | 'style_prompt'
  >
> & {
  id: string | null;
  preset_name: string | null;
};

export type ReplyMode = 'automatic' | 'manual';

export const defaultAgentProfile: AgentProfile = {
  id: null,
  persona_prompt: '',
  style_prompt: '',
  preset_name: null,
  active_platform: 'wechat',
  auto_reply_enabled: true,
  default_model_key: 'reply-primary',
};

export const queryKeys = {
  currentUser: ['auth', 'current-user'] as const,
  agentSettings: ['settings', 'agent'] as const,
  conversations: ['conversations'] as const,
  conversation: (conversationId: string) => ['conversations', conversationId, 'detail'] as const,
  messages: (conversationId: string) => ['conversations', conversationId, 'messages'] as const,
};

export function normalizeAgentProfile(profile?: AgentProfileRead | null): AgentProfile {
  return {
    id: profile?.id ?? null,
    persona_prompt: profile?.persona_prompt ?? '',
    style_prompt: profile?.style_prompt ?? '',
    preset_name: profile?.preset_name ?? null,
    active_platform: profile?.active_platform ?? 'wechat',
    auto_reply_enabled: profile?.auto_reply_enabled ?? true,
    default_model_key: profile?.default_model_key ?? 'reply-primary',
  };
}

export function getReplyMode(profile: AgentProfileRead | AgentProfile) {
  return profile.auto_reply_enabled ? 'automatic' : 'manual';
}

export async function loginWithPassword(email: string, password: string) {
  const response = await authJwtLoginApiV1AuthJwtLoginPost({
    grant_type: 'password',
    username: email,
    password,
    scope: '',
  });

  return response.data satisfies BearerResponse;
}

export async function logoutCurrentUser() {
  await authJwtLogoutApiV1AuthJwtLogoutPost();
}

export async function registerUser(payload: UserCreate) {
  const response = await registerRegisterApiV1AuthRegisterPost(payload);
  return response.data satisfies UserRead;
}

export async function getCurrentUser() {
  const response = await readCurrentUserApiV1UsersMeGet();
  return response.data satisfies UserRead;
}

export async function getAgentSettings() {
  const response = await getAgentSettingsApiV1SettingsAgentGet();
  return normalizeAgentProfile(response.data);
}

export async function updateAgentSettings(payload: AgentProfileUpdate) {
  const response = await updateAgentSettingsApiV1SettingsAgentPatch(payload);
  return normalizeAgentProfile(response.data);
}

export async function listConversations() {
  const response = await listConversationsApiV1ConversationsGet();
  return response.data satisfies ConversationRead[];
}

export async function getConversation(conversationId: string) {
  const response = await getConversationApiV1ConversationsConversationIdGet(conversationId);
  return response.data satisfies ConversationDetail;
}

export async function listConversationMessages(conversationId: string) {
  const response = await listConversationMessagesApiV1ConversationsConversationIdMessagesGet(
    conversationId
  );
  return response.data satisfies MessageRead[];
}

export async function createManualMessage(conversationId: string, payload: ManualMessageCreate) {
  const response = await createManualMessageApiV1ConversationsConversationIdMessagesPost(
    conversationId,
    payload
  );
  return response.data satisfies MessageRead;
}

export async function simulateIncomingMessage(
  platform: string,
  conversationId?: string
) {
  const response = await simulateIncomingMessageApiV1PlatformsPlatformSimulateIncomingPost(
    platform,
    {
      conversation_id: conversationId ?? null,
    }
  );
  return response.data satisfies SimulateIncomingResponse;
}
