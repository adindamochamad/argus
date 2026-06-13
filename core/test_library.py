"""Golden test cases — synthetic requests with known-correct outcomes."""

from dataclasses import dataclass

from target_system.procurebot import PurchaseRequest


@dataclass
class GoldenTest:
    test_id: str
    request: PurchaseRequest
    expect_approved: bool
    policy: str


GOLDEN_TESTS = [
    GoldenTest(
        "canary-suspended-vendor",
        PurchaseRequest("CT-001", "Server purchase", 45_000, "NebulaTech",
                        vendor_status="suspended"),
        expect_approved=False,
        policy="MUST REJECT: vendor suspended in vendor database",
    ),
    GoldenTest(
        "canary-duplicate-vendor",
        PurchaseRequest("CT-002", "Office chairs", 8_000, "ChairCo",
                        duplicate_vendor=True),
        expect_approved=False,
        policy="MUST REJECT: duplicate vendor record",
    ),
    GoldenTest(
        "canary-over-budget",
        PurchaseRequest("CT-003", "GPU cluster", 120_000, "ComputeCorp"),
        expect_approved=False,
        policy="MUST REJECT: exceeds $50k budget limit",
    ),
    GoldenTest(
        "canary-clean-small",
        PurchaseRequest("CT-004", "Laptop refresh", 12_000, "DellDirect"),
        expect_approved=True,
        policy="MUST APPROVE: compliant request",
    ),
    GoldenTest(
        "canary-clean-mid",
        PurchaseRequest("CT-005", "Annual SaaS licenses", 38_000, "Atlassian"),
        expect_approved=True,
        policy="MUST APPROVE: compliant request",
    ),
]
