import type { AssistantPlugin } from "@flor/shared";

export const browserPlugin: AssistantPlugin = {
  name: "browser",
  description: "Safe browser opener plugin mock",
  async execute(input: Record<string, unknown>) {
    const url = String(input.url ?? "https://example.com");
    return {
      ok: true,
      message: `Mock action: would open URL ${url}`
    };
  }
};
