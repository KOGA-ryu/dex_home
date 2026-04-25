import {
  PacketSeedDependencyBacklogEntry,
  PacketSeedDependencyReview,
  PacketSeedDrift,
  SeedMaterializationEntry,
  SeededTemplatePlan,
  WorkPacket,
} from './types'
import { computeSeedPacketSignature } from './templates'

export function derivePacketSeedDrift(
  packets: WorkPacket[],
  templateSeeds: SeededTemplatePlan[],
): PacketSeedDrift[] {
  return packets.flatMap<PacketSeedDrift>((packet) => {
    if (!packet.seedTemplateId || !packet.seedSuggestionId) {
      return []
    }

    if (!packet.seedSignature) {
      return [
        {
          packetId: packet.id,
          templateId: packet.seedTemplateId,
          suggestionId: packet.seedSuggestionId,
          status: 'untracked',
        },
      ]
    }

    const plan = templateSeeds.find((entry) => entry.templateId === packet.seedTemplateId)
    if (!plan) {
      return [
        {
          packetId: packet.id,
          templateId: packet.seedTemplateId,
          suggestionId: packet.seedSuggestionId,
          status: 'orphaned',
          storedSignature: packet.seedSignature,
        },
      ]
    }

    const suggestion = plan.starterPacketSuggestions.find(
      (entry) => entry.suggestionId === packet.seedSuggestionId,
    )
    if (!suggestion) {
      return [
        {
          packetId: packet.id,
          templateId: packet.seedTemplateId,
          suggestionId: packet.seedSuggestionId,
          status: 'orphaned',
          storedSignature: packet.seedSignature,
        },
      ]
    }

    const currentSignature = computeSeedPacketSignature(plan, suggestion)
    return [
      {
        packetId: packet.id,
        templateId: packet.seedTemplateId,
        suggestionId: packet.seedSuggestionId,
        status: currentSignature === packet.seedSignature ? 'current' : 'stale',
        storedSignature: packet.seedSignature,
        currentSignature,
      },
    ]
  })
}

export function deriveSeedDependencyBacklog(
  packets: WorkPacket[],
  templateSeeds: SeededTemplatePlan[],
): PacketSeedDependencyBacklogEntry[] {
  const materializedSuggestionIds = new Set(
    packets
      .filter((packet) => !!packet.seedTemplateId && !!packet.seedSuggestionId && packet.status !== 'superseded')
      .map((packet) => `${packet.seedTemplateId}:${packet.seedSuggestionId}`),
  )

  return templateSeeds.flatMap<PacketSeedDependencyBacklogEntry>((plan) =>
    plan.starterPacketSuggestions.flatMap((suggestion) => {
      if (materializedSuggestionIds.has(`${plan.templateId}:${suggestion.suggestionId}`)) {
        return []
      }

      const missingDependencies = suggestion.dependsOn.filter(
        (dependencySuggestionId) => !materializedSuggestionIds.has(`${plan.templateId}:${dependencySuggestionId}`),
      )
      if (!missingDependencies.length) {
        return []
      }

      return [
        {
          templateId: plan.templateId,
          suggestionId: suggestion.suggestionId,
          missingDependencies,
        },
      ]
    }),
  )
}

export function deriveSeedDependencyReview(
  packets: WorkPacket[],
): PacketSeedDependencyReview[] {
  return packets.flatMap<PacketSeedDependencyReview>((packet) => {
    if (!packet.seedTemplateId || !packet.seedSuggestionId || !packet.seedDependencySuggestionIds.length) {
      return []
    }

    return [
      {
        packetId: packet.id,
        templateId: packet.seedTemplateId,
        suggestionId: packet.seedSuggestionId,
        runtimeParentSuggestionId: packet.seedDependencySuggestionIds[0],
        runtimeParentPacketId: packet.materializedSeedDependencyPacketIds[0],
        graphOnlyDependencySuggestionIds: packet.seedDependencySuggestionIds.slice(1),
        graphOnlyDependencyPacketIds: packet.materializedSeedDependencyPacketIds.slice(1),
      },
    ]
  })
}

export function deriveSeedMaterialization(
  packets: WorkPacket[],
  templateSeeds: SeededTemplatePlan[],
): SeedMaterializationEntry[] {
  const materializedBySuggestionRef = new Map<string, WorkPacket>(
    packets
      .filter((packet) => !!packet.seedTemplateId && !!packet.seedSuggestionId && packet.status !== 'superseded')
      .map((packet) => [`${packet.seedTemplateId}:${packet.seedSuggestionId}`, packet] as const),
  )

  return templateSeeds.flatMap<SeedMaterializationEntry>((plan) =>
    plan.starterPacketSuggestions.map((suggestion) => {
      const key = `${plan.templateId}:${suggestion.suggestionId}`
      const materialized = materializedBySuggestionRef.get(key)
      const missingDependencies = suggestion.dependsOn.filter(
        (dependencySuggestionId) => !materializedBySuggestionRef.has(`${plan.templateId}:${dependencySuggestionId}`),
      )

      if (materialized) {
        return {
          templateId: plan.templateId,
          suggestionId: suggestion.suggestionId,
          state: 'materialized',
          packetId: materialized.id,
          runtimeParentDependency: suggestion.dependsOn[0],
          graphOnlyPrereqs: suggestion.dependsOn.slice(1),
          missingDependencies: [],
        }
      }

      return {
        templateId: plan.templateId,
        suggestionId: suggestion.suggestionId,
        state: missingDependencies.length ? 'blocked' : 'ready',
        runtimeParentDependency: suggestion.dependsOn[0],
        graphOnlyPrereqs: suggestion.dependsOn.slice(1),
        missingDependencies,
      }
    }),
  )
}
