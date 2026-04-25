import { ApprovalRequest } from './types'
import { FileSystemDexStore } from './persistence'

export interface ApprovalGate {
  request(request: ApprovalRequest): Promise<boolean>
}

export class InMemoryApprovalGate implements ApprovalGate {
  private readonly sessionApprovals = new Set<string>()

  async request(request: ApprovalRequest): Promise<boolean> {
    const sessionKey = this.buildSessionKey(request)
    if (this.sessionApprovals.has(sessionKey)) {
      return true
    }

    // Intentionally deny by default until a real transport is connected.
    return false
  }

  allowForSession(request: ApprovalRequest): void {
    this.sessionApprovals.add(this.buildSessionKey(request))
  }

  private buildSessionKey(request: ApprovalRequest): string {
    return [request.role, request.kind, request.command ?? '', ...(request.files ?? [])].join('|')
  }
}

function buildApprovalSignature(request: ApprovalRequest): string {
  return [request.role, request.kind, request.command ?? '', ...(request.files ?? [])].join('|')
}

export class PersistentApprovalGate implements ApprovalGate {
  constructor(private readonly store: FileSystemDexStore) {}

  async request(request: ApprovalRequest): Promise<boolean> {
    const signature = buildApprovalSignature(request)
    const record = {
      request,
      signature,
      resolutionStatus: 'pending' as const,
    }

    const approvals = await this.store.listApprovals(request.sessionId)
    const matchingSessionApproval = approvals.find(
      (candidate) =>
        candidate.signature === signature &&
        candidate.resolutionStatus === 'approved' &&
        candidate.resolutionMode === 'session',
    )

    if (matchingSessionApproval) {
      await this.store.saveApproval({
        ...record,
        resolutionStatus: 'approved',
        resolutionMode: 'session',
        resolvedAt: new Date().toISOString(),
      })
      return true
    }

    const matchingOnceApproval = approvals.find(
      (candidate) =>
        candidate.signature === signature &&
        candidate.resolutionStatus === 'approved' &&
        candidate.resolutionMode === 'once' &&
        !candidate.consumedAt,
    )

    if (matchingOnceApproval) {
      await this.store.saveApproval({
        ...matchingOnceApproval,
        consumedAt: new Date().toISOString(),
      })
      await this.store.saveApproval({
        ...record,
        resolutionStatus: 'approved',
        resolutionMode: 'once',
        resolvedAt: new Date().toISOString(),
      })
      return true
    }

    await this.store.saveApproval(record)
    return false
  }

  async approve(requestId: string, mode: 'once' | 'session'): Promise<void> {
    const approval = await this.store.loadApproval(requestId)
    await this.store.saveApproval({
      ...approval,
      resolutionStatus: 'approved',
      resolutionMode: mode,
      resolvedAt: new Date().toISOString(),
    })
  }

  async decline(requestId: string): Promise<void> {
    const approval = await this.store.loadApproval(requestId)
    await this.store.saveApproval({
      ...approval,
      resolutionStatus: 'declined',
      resolvedAt: new Date().toISOString(),
    })
  }
}
