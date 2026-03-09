## 1. 注册页密码可见性切换

- [x] 1.1 在 `frontend/src/routes/register.tsx` 中添加 `showPassword` 状态，导入 `Eye` 和 `EyeOff` 图标
- [x] 1.2 将密码 `input` 包裹在 `relative` 容器中，添加 `pr-14` 为切换按钮预留空间
- [x] 1.3 将密码输入框的 `type` 属性从固定 `"password"` 改为根据 `showPassword` 动态切换
- [x] 1.4 在输入框右侧添加绝对定位的切换按钮，样式与登录页一致，包含 `aria-label`

## 2. 验证

- [x] 2.1 手动验证：注册页密码默认隐藏，点击图标可切换显示/隐藏，切换不清空已输入内容
- [x] 2.2 对比验证：注册页与登录页的密码切换视觉和交互完全一致
