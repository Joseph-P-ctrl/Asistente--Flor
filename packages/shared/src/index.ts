export type PluginContext = {
  user: string;
  offline: boolean;
};

export type PluginResult = {
  ok: boolean;
  message: string;
};

export interface AssistantPlugin {
  name: string;
  description: string;
  execute(input: Record<string, unknown>, context: PluginContext): Promise<PluginResult>;
}
