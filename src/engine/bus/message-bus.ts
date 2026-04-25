export interface BusMessage {
  id: string
  from: string
  to: string
  content: string
  createdAt: string
}

export class MessageBus {
  private readonly messagesByRecipient = new Map<string, BusMessage[]>()

  publish(from: string, to: string, content: string): BusMessage {
    const message: BusMessage = {
      id: `${from}-${to}-${Date.now()}`,
      from,
      to,
      content,
      createdAt: new Date().toISOString(),
    }
    const current = this.messagesByRecipient.get(to) ?? []
    current.push(message)
    this.messagesByRecipient.set(to, current)
    return message
  }

  drain(recipient: string): BusMessage[] {
    const messages = this.messagesByRecipient.get(recipient) ?? []
    this.messagesByRecipient.delete(recipient)
    return messages
  }

  peek(recipient: string): BusMessage[] {
    return [...(this.messagesByRecipient.get(recipient) ?? [])]
  }
}
