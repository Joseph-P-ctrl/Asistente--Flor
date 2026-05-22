export type MessageHandler = (msg: string) => void;

export class WsClient {
  private socket: WebSocket | null = null;

  connect(url: string, onMessage: MessageHandler): void {
    this.socket = new WebSocket(url);
    this.socket.onmessage = (event) => onMessage(String(event.data));
  }

  send(text: string): void {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(text);
    }
  }
}
