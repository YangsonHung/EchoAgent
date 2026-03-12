import { getAuthMock as mockFactory0 } from "./endpoints/auth/auth.msw.ts";
import { getConversationsMock as mockFactory1 } from "./endpoints/conversations/conversations.msw.ts";
import { getHealthMock as mockFactory2 } from "./endpoints/health/health.msw.ts";
import { getMetaMock as mockFactory3 } from "./endpoints/meta/meta.msw.ts";
import { getPlatformsMock as mockFactory4 } from "./endpoints/platforms/platforms.msw.ts";
import { getSettingsMock as mockFactory5 } from "./endpoints/settings/settings.msw.ts";
import { getStreamingMock as mockFactory6 } from "./endpoints/streaming/streaming.msw.ts";
import { getUsersMock as mockFactory7 } from "./endpoints/users/users.msw.ts";

export const handlers = [
  ...mockFactory0(),
  ...mockFactory1(),
  ...mockFactory2(),
  ...mockFactory3(),
  ...mockFactory4(),
  ...mockFactory5(),
  ...mockFactory6(),
  ...mockFactory7(),
];
