import { AgentRole, ModelRoute, ModelRouter, SessionMode } from './types'

export class DefaultModelRouter implements ModelRouter {
  route(role: AgentRole, mode: SessionMode, riskScore = 0): ModelRoute {
    if (mode === 'explore') {
      return { model: 'gpt-5.4-mini', reasoning: 'low' }
    }

    switch (role) {
      case 'builder':
        return {
          model: 'gpt-5.4',
          reasoning: riskScore >= 8 ? 'high' : 'medium',
        }
      case 'reviewer':
        return {
          model: 'gpt-5.4',
          reasoning: riskScore >= 6 ? 'high' : 'medium',
        }
      case 'stager':
      case 'organizer':
        return { model: 'gpt-5.4-mini', reasoning: 'none' }
      default:
        return { model: 'gpt-5.4-mini', reasoning: 'none' }
    }
  }
}
