from __future__ import annotations

from datetime import datetime, timezone

from .models import FNOLReport, State, Transition, TriageResult


TERMINAL_STATES = {State.MERGED, State.ACK_SENT, State.COVERAGE_DENIED, State.QUARANTINED}
HOLD_STATES = {
    State.INTAKE_HELD,
    State.POLICY_FAILED,
    State.CLASSIFICATION_HELD,
    State.COVERAGE_AMBIGUOUS,
    State.ESCALATED_SEVERITY,
    State.DUPLICATE_HELD,
    State.ROUTING_HELD,
    State.ROUTING_FAILED,
    State.ACK_HELD,
}


class FNOLStateMachine:
    def transition(
        self,
        report: FNOLReport,
        to_state: State,
        reason: str,
        actor: str = "agent",
    ) -> Transition:
        if report.state in TERMINAL_STATES:
            raise ValueError(f"cannot transition terminal state {report.state.value}")
        now = datetime.now(timezone.utc)
        transition = Transition(report.state, to_state, actor, reason, now)
        report.last_committed_state = report.state
        report.state = to_state
        report.updated_at = now
        return transition

    def enter_normalisation_holds(self, report: FNOLReport) -> TriageResult:
        transitions: list[Transition] = []
        low_fields = [
            name for name, score in report.confidence_scores.items()
            if name in {"policy_number", "claimant_name", "incident_date", "damage_category"}
            and score < 0.85
        ]

        if report.damage_category == "UNCLASSIFIED" or report.confidence_scores.get("damage_category", 1.0) < 0.85:
            report.flags.append("CLASSIFICATION_UNCERTAIN")
            report.triggers_crossed.append("REQUIRED_FIELD_MISSING")
            report.failure_reason = "MISSING_REQUIRED_FIELD"
            transitions.append(self.transition(report, State.CLASSIFICATION_HELD, "damage category missing or below threshold"))
        elif report.policy_id is None or report.confidence_scores.get("policy_number", 1.0) < 0.85:
            report.flags.append("CONFIDENCE_LOW")
            report.flags.append("REQUIRED_FIELDS_MISSING")
            report.triggers_crossed.append("REQUIRED_FIELD_MISSING")
            report.failure_reason = "MISSING_REQUIRED_FIELD"
            transitions.append(self.transition(report, State.POLICY_FAILED, "policy number missing or below threshold"))
        elif low_fields:
            report.flags.append("CONFIDENCE_LOW")
            report.flags.append("REQUIRED_FIELDS_MISSING")
            report.triggers_crossed.append("REQUIRED_FIELD_MISSING")
            report.failure_reason = "MISSING_REQUIRED_FIELD"
            transitions.append(self.transition(report, State.INTAKE_HELD, "required field missing or below threshold"))

        return TriageResult(report=report, state=report.state, transitions=transitions, escalated=bool(transitions))

    def resume_from_hold(self, report: FNOLReport, resolved_state: State) -> Transition:
        if report.state not in HOLD_STATES:
            raise ValueError(f"{report.state.value} is not a hold state")
        return self.transition(report, resolved_state, "specialist resolution recorded")
