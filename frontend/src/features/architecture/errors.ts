import { ApiError, ApiTimeoutError, NetworkError } from '@/services/api/http'

export interface LoadProblem {
  title: string
  detail: string
  code: string | null
}

interface ProblemCopy {
  title: string
  detail: string
}

const CODE_COPY: Record<string, ProblemCopy> = {
  WORKSPACE_NOT_FOUND: {
    title: 'Workspace introuvable',
    detail: 'Vérifiez le chemin relatif à la racine architecture/.',
  },
  WORKSPACE_PATH_NOT_ALLOWED: {
    title: 'Chemin non autorisé',
    detail: 'Utilisez un chemin relatif, sans chemin absolu ni traversée par ..',
  },
  WORKSPACE_EXTENSION_NOT_ALLOWED: {
    title: 'Extension invalide',
    detail: "Le fichier doit avoir l'extension .dsl.",
  },
  DSL_VALIDATION_FAILED: {
    title: 'DSL invalide',
    detail: "Le fichier Structurizr DSL n'a pas pu être validé.",
  },
  WORKSPACE_TOO_LARGE: {
    title: 'Fichier trop volumineux',
    detail: 'Le workspace dépasse la limite autorisée par le backend.',
  },
  REQUEST_TOO_LARGE: {
    title: 'Requête trop volumineuse',
    detail: 'La requête dépasse la limite autorisée par le backend.',
  },
  REQUEST_VALIDATION_FAILED: {
    title: 'Requête invalide',
    detail: "Le chemin saisi n'est pas valide.",
  },
  JAVA_NOT_FOUND: {
    title: 'Moteur Structurizr indisponible',
    detail: "Java n'est pas disponible sur le serveur.",
  },
  STRUCTURIZR_WAR_NOT_FOUND: {
    title: 'Moteur Structurizr indisponible',
    detail: 'Le fichier WAR Structurizr est introuvable.',
  },
  STRUCTURIZR_WAR_INTEGRITY_FAILED: {
    title: 'Moteur Structurizr indisponible',
    detail: "L'intégrité du fichier WAR Structurizr n'a pas pu être vérifiée.",
  },
  STRUCTURIZR_TIMEOUT: {
    title: 'Délai dépassé',
    detail: "Le moteur Structurizr n'a pas répondu dans le délai imparti.",
  },
  INTERNAL_ERROR: {
    title: 'Erreur interne',
    detail: 'Une erreur interne est survenue pendant le chargement.',
  },
}

/**
 * Convert a client error into a short, actionable message.
 * Raw stack traces and internal server details are never displayed.
 */
export function describeLoadError(error: unknown): LoadProblem {
  if (error instanceof NetworkError || error instanceof ApiTimeoutError) {
    return {
      title: 'Backend indisponible',
      detail: error.message,
      code: null,
    }
  }

  if (error instanceof ApiError) {
    const copy = error.code === null ? undefined : CODE_COPY[error.code]
    return {
      title: copy?.title ?? 'Le chargement a échoué',
      detail: copy?.detail ?? error.detail,
      code: error.code,
    }
  }

  return {
    title: 'Erreur inattendue',
    detail: 'Une erreur inattendue est survenue pendant le chargement.',
    code: null,
  }
}
