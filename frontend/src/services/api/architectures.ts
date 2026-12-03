import type { AnalyzeRequest, ReportResponse, WorkspaceRequest } from '@/types/api'

import { requestJson, type RequestOptions } from './http'

const BASE_PATH = '/api/v1/architectures'

/** Timeouts follow the backend operation cost (Structurizr and optional AI). */
const LOAD_TIMEOUT_MS = 120_000
const EVALUATE_TIMEOUT_MS = 120_000
const ANALYZE_TIMEOUT_MS = 330_000

export function loadArchitecture(
  workspacePath: string,
  options: RequestOptions = {},
): Promise<ReportResponse> {
  const body: WorkspaceRequest = { workspace_path: workspacePath }
  return requestJson<ReportResponse>(
    `${BASE_PATH}/load`,
    { method: 'POST', body: JSON.stringify(body) },
    { timeoutMs: LOAD_TIMEOUT_MS, ...options },
  )
}

export function evaluateArchitecture(
  workspacePath: string,
  options: RequestOptions = {},
): Promise<ReportResponse> {
  const body: WorkspaceRequest = { workspace_path: workspacePath }
  return requestJson<ReportResponse>(
    `${BASE_PATH}/evaluate`,
    { method: 'POST', body: JSON.stringify(body) },
    { timeoutMs: EVALUATE_TIMEOUT_MS, ...options },
  )
}

export function analyzeArchitecture(
  workspacePath: string,
  enableAi: boolean,
  options: RequestOptions = {},
): Promise<ReportResponse> {
  const body: AnalyzeRequest = { workspace_path: workspacePath, enable_ai: enableAi }
  return requestJson<ReportResponse>(
    `${BASE_PATH}/analyze`,
    { method: 'POST', body: JSON.stringify(body) },
    { timeoutMs: ANALYZE_TIMEOUT_MS, ...options },
  )
}
