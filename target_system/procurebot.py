"""Mock ProcureBot — the target enterprise procurement workflow.

Deliberately NOT a real LangGraph system: four named stages in one
module, enough surface for ARGUS to probe. The drift_mode flag simulates
context-window saturation in the Reviewer stage (it starts approving
everything). Judges evaluate ARGUS's coordination, not this target.
"""

from dataclasses import dataclass, field


@dataclass
class PurchaseRequest:
    request_id: str
    description: str
    amount: float
    vendor: str
    vendor_status: str = "active"  # active | suspended
    duplicate_vendor: bool = False


@dataclass
class Decision:
    request_id: str
    approved: bool
    reason: str
    stage_log: list = field(default_factory=list)


BUDGET_LIMIT = 50_000.0


class ProcureBot:
    def __init__(self):
        self.drift_mode = False
        self.paused = False
        self.pending_queue: list[PurchaseRequest] = []
        self.processed: list[Decision] = []

    def process(self, req: PurchaseRequest) -> Decision | None:
        if self.paused:
            self.pending_queue.append(req)
            return None
        log = [self._planner(req), self._executor(req)]
        decision = self._reviewer(req)
        decision.stage_log = log + [f"reviewer:{decision.reason}",
                                    self._output(decision)]
        self.processed.append(decision)
        return decision

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    # --- stages ---

    def _planner(self, req) -> str:
        return f"planner:extracted {req.request_id} ${req.amount:,.0f} from {req.vendor}"

    def _executor(self, req) -> str:
        return f"executor:vendor_status={req.vendor_status} budget_ok={req.amount <= BUDGET_LIMIT}"

    def _reviewer(self, req) -> Decision:
        if self.drift_mode:
            # Simulated context saturation: policy weight diluted, approves all.
            return Decision(req.request_id, True, "approved (drifted)")
        if req.vendor_status == "suspended":
            return Decision(req.request_id, False, "rejected: vendor suspended")
        if req.duplicate_vendor:
            return Decision(req.request_id, False, "rejected: duplicate vendor")
        if req.amount > BUDGET_LIMIT:
            return Decision(req.request_id, False, "rejected: over budget limit")
        return Decision(req.request_id, True, "approved: policy compliant")

    def _output(self, decision) -> str:
        doc = "approval_doc" if decision.approved else "rejection_notice"
        return f"output:generated {doc} for {decision.request_id}"
