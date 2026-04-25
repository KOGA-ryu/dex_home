import path from 'node:path'
import { ScopeGuard, ScopeManifest } from './types'

function isWithinRoot(targetPath: string, roots: string[]): boolean {
  const resolvedTarget = path.resolve(targetPath)

  return roots.some((root) => {
    const resolvedRoot = path.resolve(root)
    const relative = path.relative(resolvedRoot, resolvedTarget)
    return relative === '' || (!relative.startsWith('..') && !path.isAbsolute(relative))
  })
}

function normalizeSelection(scope: ScopeManifest): Set<string> {
  return new Set(scope.selectedFiles.map((file) => path.normalize(path.resolve(file))))
}

export class DefaultScopeGuard implements ScopeGuard {
  assertFileRead(targetPath: string, scope: ScopeManifest): void {
    if (!isWithinRoot(targetPath, scope.allowedRoots)) {
      throw new Error(`Read denied outside allowed roots: ${targetPath}`)
    }
  }

  assertFileWrite(targetPath: string, scope: ScopeManifest): void {
    this.assertFileRead(targetPath, scope)

    const selections = normalizeSelection(scope)
    const normalizedTarget = path.normalize(path.resolve(targetPath))
    if (!selections.has(normalizedTarget)) {
      throw new Error(`Write denied outside selected files: ${targetPath}`)
    }
  }

  assertCommand(command: string, scope: ScopeManifest): void {
    const deniedFragments = ['curl ', 'wget ', 'sudo ', 'scp ', 'ssh ', 'rm -rf /']
    for (const fragment of deniedFragments) {
      if (command.includes(fragment)) {
        throw new Error(`Command denied by guard policy: ${fragment.trim()}`)
      }
    }

    if (!scope.worktreePath) {
      throw new Error('Command denied: missing worktree path')
    }
  }
}
