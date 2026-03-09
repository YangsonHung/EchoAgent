import { expect, test } from "@playwright/test";

test("登录后可修改设置并人工发送回复", async ({ page }) => {
  await page.goto("/login");

  await page.getByLabel("邮箱").fill("demo@echoagent.ai");
  await page.getByLabel("密码").fill("EchoAgent8");
  await page.getByRole("button", { name: "登录" }).click();

  await expect(page.getByRole("heading", { name: "微信成交线索" })).toBeVisible();

  await page.getByRole("link", { name: /Agent 设置/ }).click();
  await expect(page.getByRole("heading", { name: "配置你的默认回复策略" })).toBeVisible();

  await page.getByLabel("切换自动回复").click();
  await page.getByRole("button", { name: "保存设置" }).click();
  await expect(page.getByText("当前模式：人工回复")).toBeVisible();

  await page.getByRole("link", { name: /微信成交线索/ }).click();
  await expect(page.getByRole("heading", { name: "微信成交线索" })).toBeVisible();

  const composer = page.getByPlaceholder("输入要发送给对方的回复内容");
  await expect(composer).toBeEnabled();
  await composer.fill("可以，体验装这边我帮你锁一份。");
  await page.getByRole("button", { name: "发送回复" }).click();

  await expect(page.getByText("可以，体验装这边我帮你锁一份。")).toBeVisible();
});
