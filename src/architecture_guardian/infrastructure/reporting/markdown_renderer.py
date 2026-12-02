"""Markdown renderer for human-readable Architecture Guardian reports."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC

from architecture_guardian.application.reporting.document import ReportDocument, ReportKind
from architecture_guardian.application.reporting.exceptions import ReportError
from architecture_guardian.domain.analysis import ArchitectureAnalysisReport
from architecture_guardian.domain.diagnostics import Diagnostic
from architecture_guardian.domain.model import Workspace
from architecture_guardian.domain.rules.report import EvaluationReport

_KIND_TITLES = {
    ReportKind.LOAD: "Rapport de chargement",
    ReportKind.EVALUATE: "Rapport d'évaluation",
    ReportKind.ANALYZE: "Rapport d'analyse",
}


def _escape(value: object) -> str:
    """Escape untrusted text so it cannot inject Markdown structure or HTML."""
    text = "" if value is None else str(value)
    text = text.replace("\\", "\\\\")
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    text = text.replace("|", "\\|")
    text = text.replace("`", "\\`")
    return " ".join(text.splitlines())


def _table(headers: tuple[str, ...], rows: Iterable[tuple[object, ...]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_escape(cell) for cell in row) + " |")
    return "\n".join(lines)


def _boolean(value: bool) -> str:
    return "oui" if value else "non"


def _workspace_and_diagnostics(
    document: ReportDocument,
) -> tuple[Workspace, tuple[Diagnostic, ...], str | None]:
    if document.loaded is not None:
        return (
            document.loaded.workspace,
            document.loaded.diagnostics,
            document.loaded.structurizr_version,
        )
    if document.evaluation is not None:
        return (
            document.evaluation.workspace,
            document.evaluation.diagnostics,
            document.evaluation.structurizr_version,
        )
    raise ReportError("A report document must contain loaded or evaluated results.")


def _metadata_section(document: ReportDocument, structurizr_version: str | None) -> str:
    application = document.application
    generated_at = (
        document.generated_at.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    )
    rows = [
        ("Application", f"{application.name} {application.version}"),
        ("Environnement", application.environment),
        ("Type de rapport", _KIND_TITLES[document.kind]),
        ("Généré le", generated_at),
        ("Structurizr", structurizr_version or "non disponible"),
        ("Workspace", document.source_path),
    ]
    return "## Métadonnées\n\n" + _table(("Champ", "Valeur"), rows)


def _architecture_section(workspace: Workspace) -> str:
    model = workspace.model
    elements_by_type: dict[str, int] = {
        element_type.value: sum(1 for element in model.elements if element.type is element_type)
        for element_type in {element.type for element in model.elements}
    }
    blocks = [
        "## Architecture",
        _table(
            ("Identifiant", "Nom", "Description"),
            [(workspace.id, workspace.name, workspace.description)],
        ),
        "### Volumétrie",
        _table(
            ("Éléments", "Relations", "Vues"),
            [(len(model.elements), len(model.relationships), len(model.views))],
        ),
    ]
    if elements_by_type:
        blocks.append("### Éléments par type")
        type_rows = sorted(elements_by_type.items())
        blocks.append(_table(("Type", "Nombre"), type_rows))
    if model.views:
        blocks.append("### Vues")
        blocks.append(
            _table(
                ("Clé", "Nom", "Type", "Environnement"),
                [
                    (view.key, view.name, view.type.value, view.environment)
                    for view in sorted(model.views, key=lambda item: item.key)
                ],
            )
        )
    return "\n\n".join(blocks)


def _diagnostics_section(diagnostics: tuple[Diagnostic, ...]) -> str:
    if not diagnostics:
        return "## Diagnostics de mapping\n\n_Aucun diagnostic._"
    rows = [
        (diagnostic.code.value, diagnostic.severity.value, diagnostic.message, diagnostic.path)
        for diagnostic in diagnostics
    ]
    return "## Diagnostics de mapping\n\n" + _table(
        ("Code", "Sévérité", "Message", "Chemin"),
        rows,
    )


def _deterministic_section(report: EvaluationReport) -> str:
    summary = report.summary
    gate = report.quality_gate
    blocks = [
        "## Validation déterministe (M3)",
        f"**Statut global :** {_escape(report.global_status.value)}",
        f"**Quality Gate :** {_escape(gate.status.value)} — {_escape(gate.reason)}",
        "### Synthèse",
        _table(
            ("Règles évaluées", "PASS", "FAIL", "INCONCLUSIVE", "NOT_APPLICABLE", "ERROR"),
            [
                (
                    summary.rules_evaluated,
                    summary.passed,
                    summary.failed,
                    summary.inconclusive,
                    summary.not_applicable,
                    summary.errors,
                )
            ],
        ),
    ]
    if summary.violations_by_severity:
        blocks.append("### Violations par sévérité")
        blocks.append(
            _table(
                ("Sévérité", "Nombre"),
                [
                    (severity.value, count)
                    for severity, count in summary.violations_by_severity.items()
                ],
            )
        )

    blocks.append("### Résultats des règles")
    blocks.append(
        _table(
            ("Règle", "Nom", "Sévérité", "Statut", "Message", "Recommandation"),
            [
                (
                    result.rule_id,
                    result.rule_name,
                    result.severity.value,
                    result.status.value,
                    result.message,
                    result.recommendation,
                )
                for result in report.results
            ],
        )
    )

    findings = [
        (result.rule_id, finding.subject.value, finding.subject_id, finding.message)
        for result in report.results
        for finding in result.findings
    ]
    blocks.append("### Findings")
    blocks.append(
        _table(("Règle", "Sujet", "Identifiant", "Message"), findings)
        if findings
        else "_Aucun finding._"
    )

    if report.disabled_rule_ids:
        disabled = ", ".join(_escape(rule_id) for rule_id in report.disabled_rule_ids)
        blocks.append(f"**Règles désactivées :** {disabled}")
    return "\n\n".join(blocks)


def _analysis_section(report: ArchitectureAnalysisReport) -> str:
    metadata = report.metadata
    blocks = [
        "## Analyse qualitative (M4) — consultative",
        "> Cette section ne remplace pas les résultats M3, le statut global ni le Quality Gate.",
        f"**Statut :** {_escape(report.status.value)}",
    ]
    if report.overall_assessment is not None:
        blocks.append(f"**Évaluation globale :** {_escape(report.overall_assessment.value)}")
    if report.error_code is not None:
        blocks.append(f"**Code d'erreur :** {_escape(report.error_code.value)}")
    if report.error_message is not None:
        blocks.append(f"**Message d'erreur :** {_escape(report.error_message)}")

    blocks.append("### Métadonnées de l'analyse")
    blocks.append(
        _table(
            ("Fournisseur", "Modèle", "Prompt", "Durée", "Contexte", "Tronqué"),
            [
                (
                    metadata.provider,
                    metadata.model,
                    metadata.prompt_version,
                    f"{metadata.duration_ms} ms",
                    f"{metadata.context_characters} caractères",
                    _boolean(metadata.context_truncated),
                )
            ],
        )
    )

    if report.risks:
        blocks.append("### Risques")
        blocks.append(
            _table(
                ("ID", "Sévérité", "Confiance", "Ancré", "Titre"),
                [
                    (
                        risk.id,
                        risk.severity.value,
                        f"{risk.confidence:.2f}",
                        _boolean(risk.grounded),
                        risk.title,
                    )
                    for risk in report.risks
                ],
            )
        )
        blocks.append(
            "\n".join(
                f"- **{_escape(risk.id)} — {_escape(risk.title)}** : "
                f"{_escape(risk.description)} "
                f"Recommandation : {_escape(risk.recommendation)}"
                for risk in report.risks
            )
        )

    if report.recommendations:
        blocks.append("### Recommandations")
        blocks.append(
            _table(
                ("ID", "Priorité", "Ancré", "Titre"),
                [
                    (
                        recommendation.id,
                        recommendation.priority.value,
                        _boolean(recommendation.grounded),
                        recommendation.title,
                    )
                    for recommendation in report.recommendations
                ],
            )
        )
        blocks.append(
            "\n".join(
                f"- **{_escape(recommendation.id)} — {_escape(recommendation.title)}** : "
                f"{_escape(recommendation.description)}"
                for recommendation in report.recommendations
            )
        )

    if report.observations:
        blocks.append("### Observations")
        blocks.append(
            "\n".join(
                f"- **{_escape(observation.id)}** ({_escape(observation.source.value)}) : "
                f"{_escape(observation.text)}"
                for observation in report.observations
            )
        )

    if report.hypotheses:
        blocks.append("### Hypothèses")
        blocks.append(
            "\n".join(
                f"- **{_escape(hypothesis.id)}** : {_escape(hypothesis.text)} "
                f"(justification : {_escape(hypothesis.rationale)})"
                for hypothesis in report.hypotheses
            )
        )

    if report.missing_information:
        blocks.append("### Informations manquantes")
        blocks.append(
            "\n".join(
                f"- **{_escape(item.id)}** : {_escape(item.description)} "
                f"(impact : {_escape(item.impact)})"
                for item in report.missing_information
            )
        )

    if report.grounding_warnings:
        blocks.append("### Avertissements de grounding")
        blocks.append(
            _table(
                ("Code", "Message", "Référence"),
                [
                    (warning.code, warning.message, warning.reference)
                    for warning in report.grounding_warnings
                ],
            )
        )

    if report.context_warnings:
        blocks.append("### Avertissements de contexte")
        blocks.append("\n".join(f"- {_escape(warning)}" for warning in report.context_warnings))

    if report.status.value != "COMPLETED":
        blocks.append("_Analyse non complétée : aucun risque ni recommandation produit._")

    return "\n\n".join(blocks)


class MarkdownReportRenderer:
    """Render a report document as human-readable Markdown."""

    def render(self, document: ReportDocument) -> str:
        workspace, diagnostics, structurizr_version = _workspace_and_diagnostics(document)
        blocks = [
            f"# Architecture Guardian — {_KIND_TITLES[document.kind]}",
            _metadata_section(document, structurizr_version),
            _architecture_section(workspace),
            _diagnostics_section(diagnostics),
        ]
        if document.evaluation is not None:
            blocks.append(_deterministic_section(document.evaluation))
        if document.analysis is not None:
            blocks.append(_analysis_section(document.analysis))
        return "\n\n".join(blocks) + "\n"
