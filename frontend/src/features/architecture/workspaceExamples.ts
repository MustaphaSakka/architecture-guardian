export interface WorkspaceExample {
  label: string
  path: string
}

/**
 * Paths are relative to GUARDIAN_WORKSPACE_ROOT (architecture/).
 * They match files actually present in the repository.
 */
export const NOMINAL_EXAMPLES: WorkspaceExample[] = [
  { label: 'Workspace de référence', path: 'workspace.dsl' },
  { label: 'Conforme', path: 'examples/interventions-compliant.dsl' },
  { label: 'Non conforme', path: 'examples/interventions-non-compliant.dsl' },
  { label: 'Incomplète', path: 'examples/interventions-incomplete.dsl' },
  { label: 'Minimale', path: 'examples/interventions-minimal.dsl' },
]

export const ERROR_EXAMPLE: WorkspaceExample = {
  label: 'DSL invalide',
  path: 'examples/invalid.dsl',
}
