import axios from 'axios';

const errorCodeMessages: Record<string, string> = {
  LOGIN_BAD_CREDENTIALS: '邮箱或密码错误。',
  LOGIN_USER_NOT_VERIFIED: '当前账号尚未完成验证。',
  REGISTER_USER_ALREADY_EXISTS: '该邮箱已被注册。',
  AUTO_REPLY_ENABLED: '请先关闭自动回复，再发送人工消息。',
  INVALID_MODEL_KEY: '模型标识无效，请输入已配置的模型 key。',
  PLATFORM_CONNECTION_REQUIRED: '当前平台尚未配置可用连接。',
  SIMULATE_PERSONA_REQUIRED: '请先在 Agent 设置中填写人设，再使用模拟发送。',
  SIMULATION_AUTO_REPLY_REQUIRED: '请先切换到自动回复模式，再使用模拟发送。',
  SIMULATE_LIMIT_REACHED: '模拟消息已达到上限（10 条）。',
};

type ErrorDetail =
  | string
  | {
      code?: string;
      reason?: string;
    }
  | Array<{
      loc?: Array<string | number>;
      msg?: string;
    }>;

export function getApiErrorMessage(error: unknown) {
  if (!axios.isAxiosError(error)) {
    return '请求失败，请稍后重试。';
  }

  const detail = error.response?.data?.detail as ErrorDetail | undefined;

  if (typeof detail === 'string') {
    return errorCodeMessages[detail] ?? detail;
  }

  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        const field = item.loc?.slice(1).join('.');
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .filter(Boolean)
      .join('；');
  }

  if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
    if (detail.code && errorCodeMessages[detail.code]) {
      return errorCodeMessages[detail.code];
    }

    if (detail.reason) {
      return detail.reason;
    }
  }

  return error.message || '请求失败，请稍后重试。';
}
