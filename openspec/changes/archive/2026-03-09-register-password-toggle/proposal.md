## Why

注册页面的密码输入框缺少密码可见性切换功能（眼睛图标），而登录页面已经实现了该功能。两个页面的密码输入体验不一致，影响用户体验和产品一致性。

## What Changes

- 在注册页面的密码输入框添加眼睛图标，支持显示/隐藏密码切换
- 交互方式与登录页面保持完全一致：点击眼睛图标切换 `type` 属性，使用 `Eye`/`EyeOff` 图标

## Capabilities

### New Capabilities

_无新增能力_

### Modified Capabilities

- `email-authentication`: 注册表单的密码输入增加可见性切换，与登录表单保持一致

## Impact

- **前端代码**: `frontend/src/routes/register.tsx` — 密码输入框需要包裹在 relative 容器中，添加 `showPassword` 状态和切换按钮
- **依赖**: 复用已有的 `lucide-react` 图标（`Eye`、`EyeOff`），无新增依赖
