"""Governance & Policy Engine for organizational constraints."""

import logging
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class PolicyAction(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"
    ESCALATE = "escalate"


@dataclass
class Policy:
    name: str
    description: str
    rules: list[dict] = field(default_factory=list)
    priority: int = 0
    enabled: bool = True


@dataclass
class PolicyEvaluation:
    action: PolicyAction
    reason: str
    matched_policy: str | None = None
    metadata: dict = field(default_factory=dict)


class PolicyEngine:
    """Evaluates policies to govern agent behavior and task execution."""

    def __init__(self, policies: list[Policy] | None = None):
        self._policies = sorted(policies or [], key=lambda p: p.priority)

    def add_policy(self, policy: Policy) -> None:
        self._policies.append(policy)
        self._policies.sort(key=lambda p: p.priority)

    def evaluate(self, context: dict) -> PolicyEvaluation:
        for policy in self._policies:
            if not policy.enabled:
                continue
            for rule in policy.rules:
                result = self._eval_rule(rule, context)
                if result is not None:
                    logger.info(
                        "Policy '%s' matched: %s -> %s",
                        policy.name,
                        rule,
                        result.action,
                    )
                    return result

        return PolicyEvaluation(action=PolicyAction.ALLOW, reason="No policy matched")

    def _eval_rule(self, rule: dict, context: dict) -> PolicyEvaluation | None:
        condition = rule.get("condition", {})
        action_str = rule.get("action", "allow")

        for key, expected in condition.items():
            actual = context.get(key)
            if isinstance(expected, list):
                if actual not in expected:
                    return None
            elif actual != expected:
                return None

        return PolicyEvaluation(
            action=PolicyAction(action_str),
            reason=rule.get("reason", "Rule matched"),
            matched_policy=rule.get("policy_name"),
            metadata=rule.get("metadata", {}),
        )

    def check_budget_limit(self, current_cost: float, limit: float) -> PolicyEvaluation:
        if current_cost >= limit:
            return PolicyEvaluation(
                action=PolicyAction.DENY,
                reason=f"Budget limit reached: ${current_cost:.2f} >= ${limit:.2f}",
            )
        if current_cost >= limit * 0.9:
            return PolicyEvaluation(
                action=PolicyAction.REQUIRE_APPROVAL,
                reason=f"Budget nearing limit: ${current_cost:.2f} / ${limit:.2f}",
            )
        return PolicyEvaluation(action=PolicyAction.ALLOW, reason="Within budget")

    def check_agent_pool_limit(self, active_count: int, max_pool: int) -> PolicyEvaluation:
        if active_count >= max_pool:
            return PolicyEvaluation(
                action=PolicyAction.DENY,
                reason=f"Agent pool full: {active_count}/{max_pool}",
            )
        return PolicyEvaluation(action=PolicyAction.ALLOW, reason="Pool has capacity")
