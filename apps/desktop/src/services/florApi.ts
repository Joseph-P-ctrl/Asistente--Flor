type CommandResult = {
  accepted: boolean;
  detail: string;
};

type TokenResponse = {
  access_token: string;
  token_type: string;
};

const API_BASE = "http://127.0.0.1:8000/api/v1";

export class FlorApi {
  private token: string | null = null;

  async login(): Promise<void> {
    const response = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: "flor", password: "flor123" })
    });

    if (!response.ok) {
      throw new Error("No se pudo autenticar el asistente");
    }

    const data = (await response.json()) as TokenResponse;
    this.token = data.access_token;
  }

  async execute(command: string): Promise<CommandResult> {
    if (!this.token) {
      await this.login();
    }

    const response = await fetch(`${API_BASE}/command/execute`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.token}`
      },
      body: JSON.stringify({ command })
    });

    if (response.status === 401) {
      this.token = null;
      await this.login();
      return this.execute(command);
    }

    if (!response.ok) {
      throw new Error("No se pudo ejecutar el comando");
    }

    return (await response.json()) as CommandResult;
  }
}
