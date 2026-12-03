import { ApiError, ApiTimeoutError, NetworkError } from '@/services/api/http'

export interface LoadProblem {
  title: string
  detail: string
  code: string | null
}

/** Shared alias for problem presentations outside workspace loading. */
export type ApiProblem = LoadProblem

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
  PROCESS_START_FAILED: {
    title: 'Moteur Structurizr indisponible',
    detail: "Le moteur Structurizr n'a pas pu démarrer.",
  },
  STRUCTURIZR_EXECUTION_FAILED: {
    title: 'Moteur Structurizr indisponible',
    detail: "L'exécution de Structurizr a échoué.",
  },
  EXPORT_FAILED: {
    title: 'Export Structurizr échoué',
    detail: "L'export JSON de Structurizr a échoué.",
  },
  EXPORT_OUTPUT_MISSING: {
    title: 'Export Structurizr incomplet',
    detail: "L'export Structurizr n'a produit aucun fichier JSON.",
  },
  EXPORT_OUTPUT_AMBIGUOUS: {
    title: 'Export Structurizr ambigu',
    detail: "L'export Structurizr a produit plusieurs fichiers JSON.",
  },
  EXPORT_TOO_LARGE: {
    title: 'Export Structurizr trop volumineux',
    detail: "L'export JSON dépasse la limite autorisée.",
  },
  PROCESS_OUTPUT_TOO_LARGE: {
    title: 'Sortie Structurizr trop volumineuse',
    detail: 'La sortie du moteur Structurizr dépasse la limite autorisée.',
  },
  JSON_INVALID: {
    title: 'Export Structurizr invalide',
    detail: "Le JSON exporté par Structurizr n'est pas lisible.",
  },
  JSON_STRUCTURE_INVALID: {
    title: 'Export Structurizr incompatible',
    detail: "La structure du JSON exporté n'est pas compatible.",
  },
  MODEL_INVARIANT_VIOLATION: {
    title: 'Modèle C4 invalide',
    detail: 'Le modèle C4 ne respecte pas les invariants attendus.',
  },
  RULE_CATALOG_NOT_FOUND: {
    title: 'Catalogue de règles introuvable',
    detail: 'Le catalogue YAML de règles est introuvable.',
  },
  RULE_CATALOG_INVALID: {
    title: 'Catalogue de règles invalide',
    detail: 'Le catalogue YAML de règles est invalide.',
  },
  YAML_INVALID: {
    title: 'Catalogue YAML invalide',
    detail: "Le fichier YAML du catalogue n'est pas valide.",
  },
  DUPLICATE_RULE_ID: {
    title: 'Catalogue de règles invalide',
    detail: 'Le catalogue contient des identifiants de règle en double.',
  },
  UNKNOWN_RULE_TYPE: {
    title: 'Catalogue de règles invalide',
    detail: 'Le catalogue contient un type de règle inconnu.',
  },
  INVALID_RULE_PARAMETERS: {
    title: 'Catalogue de règles invalide',
    detail: "Les paramètres d'une règle sont invalides.",
  },
  INVALID_QUALITY_GATE: {
    title: 'Quality Gate invalide',
    detail: 'La politique du Quality Gate est invalide.',
  },
  EMPTY_RULE_CATALOG: {
    title: 'Catalogue de règles vide',
    detail: 'Le catalogue ne contient aucune règle.',
  },
  NO_ENABLED_RULES: {
    title: 'Aucune règle activée',
    detail: 'Le catalogue ne contient aucune règle activée.',
  },
  INTERNAL_ERROR: {
    title: 'Erreur interne',
    detail: 'Une erreur interne est survenue.',
  },
}

/**
 * Convert a client error into a short, actionable message.
 * Raw stack traces and internal server details are never displayed.
 */
export function describeLoadError(
  error: unknown,
  fallbackTitle = 'Le chargement a échoué',
): LoadProblem {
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
      title: copy?.title ?? fallbackTitle,
      detail: copy?.detail ?? error.detail,
      code: error.code,
    }
  }

  return {
    title: 'Erreur inattendue',
    detail: 'Une erreur inattendue est survenue pendant le traitement.',
    code: null,
  }
}
