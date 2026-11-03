"""
Application Insights telemetry (STUB).
"""
import logging

logger = logging.getLogger("AgenticEnterprise")


def log_agent_execution(
    office_name: str,
    agent_id: str,
    status: str,
    execution_tokens: int = 0,
    error_message: str = None,
) -> None:
    """Log one agent run with custom dimensions.

    TODO: at import, attach opencensus AzureLogHandler when
          APPLICATION_INSIGHTS_CONNECTION_STRING is set, else a stdout StreamHandler;
          logger level INFO.
    TODO: custom_dimensions = {"Office": office_name, "AgentID": agent_id,
          "ExecutionStatus": status, "TokenCostEstimation": execution_tokens},
          passed as extra={"custom_dimensions": {...}}.
    TODO: status == "FAILED" or error_message -> logger.error("ALERT: {office} agent failure: ...")
          else logger.info("METRIC: {office} agent executed successfully.").
    NOTE: the dashboard's KQL query reads these Office / AgentID / ExecutionStatus keys.
    """
    raise NotImplementedError


def handle_runtime_agent_fault(agent_id: str, historical_logs: str) -> None:
    """Wake Office D when an office agent breaks its compliance rules or keeps erroring.

    TODO: POST {"target_agent_id": agent_id, "failure_logs": historical_logs} (JSON) to Office D's
          /api/retrain-agent endpoint. Read the URL from config (e.g. an OFFICE_D_RETRAIN_URL
          setting); the plan hardcodes a placeholder (https://azurewebsites.net).
    TODO: decide who calls this. The plan says "when your logger detects" a validation failure from
          Office C or a bounce-rule violation from Office B, but defines no detection logic or
          thresholds, and Office B has no QA Verifier in the code.
    TODO: add a timeout, error handling, and a rate limit so one failing agent can't trigger
          repeated rewrites of its own prompt.
    """
    raise NotImplementedError
