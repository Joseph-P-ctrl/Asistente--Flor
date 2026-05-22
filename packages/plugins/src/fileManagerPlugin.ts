import type { AssistantPlugin } from "@flor/shared";

export const fileManagerPlugin: AssistantPlugin = {
  name: "file-manager",
  description: "Safe file manager plugin mock",
  async execute(input: Record<string, unknown>) {
    const folder = String(input.folder ?? "Projects");
    return {
      ok: true,
      message: `Mock action: would create or organize folder '${folder}'`
    };
  }
};
