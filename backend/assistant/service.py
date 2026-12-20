"""Read-only, evidence-retrieving deterministic spacecraft assistant."""

from __future__ import annotations

import re
import statistics
from typing import Any, Callable

from backend.api.models import ApiError
from backend.assistant.models import AssistantResponse, AssistantToolCall
from backend.knowledge import SpacecraftKnowledgeRegistry


_SUBSYSTEM_ALIASES = {
    "EPS": ("electrical power", "power subsystem", "power system"),
    "TCS": ("thermal", "thermal control"),
    "ADCS": ("attitude", "attitude control"),
    "COMMS": ("communications", "communication", "radio frequency", " rf "),
}
_FLEET_TERMS = (
    "fleet", "other spacecraft", "across spacecraft", "compare spacecraft",
    "highest anomaly burden", "elsewhere in the fleet", "similar anomalies elsewhere",
)
_IDENTIFIER_RE = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+){1,4}\b", re.IGNORECASE)
_CHANNEL_LABEL_RE = re.compile(
    r"\b(?:channel|chan)\s*(?:id)?\s*(?:is|=|:)?\s*([A-Z][A-Z0-9_-]*)\b",
    re.IGNORECASE,
)
_ANALYSIS_TERMS = (
    "status", "health", "happening", "summary", "summarize", "incident",
    "anomal", "analysis", "investigat", "condition", "assess", "report",
)
_PROFILE_FACT_REQUESTS = (
    ("launch date", re.compile(r"\b(?:launch date|launch year|when (?:was it|did it) launch|launched)\b", re.IGNORECASE), {"launch_date", "launch_year", "launchdate"}),
    ("orbit", re.compile(r"\b(?:orbit of|orbit for|what orbit|orbital elements|orbital parameters)\b", re.IGNORECASE), {"orbit", "orbital_elements", "orbital_parameters"}),
)


class OrbitAssistant:
    """Uses internal retrieval tools before producing every technical response."""

    def __init__(self, data_service: Any, knowledge: SpacecraftKnowledgeRegistry) -> None:
        self._data = data_service
        self._knowledge = knowledge

    def ask(self, query: str, spacecraft_id: str | None = None) -> AssistantResponse:
        query = query.strip() if isinstance(query, str) else ""
        if not query:
            raise ValueError("query must be non-empty")
        if len(query) > 1000:
            raise ValueError("query must be at most 1000 characters")
        lowered = query.casefold()
        calls: list[AssistantToolCall] = []

        if any(term in lowered for term in _FLEET_TERMS):
            fleet = self._invoke(calls, "compare_spacecraft", self._data.get_fleet_summary)
            if fleet is None:
                return self._unavailable(query, calls, "Fleet analysis is unavailable.")
            return self._fleet_answer(query, fleet, calls)

        resolved_id = spacecraft_id or self._find_spacecraft_in_query(query)
        if resolved_id is None:
            return self._unavailable(
                query,
                calls,
                "Specify a spacecraft ID or ask a fleet-level question so ORBIT can retrieve the relevant evidence.",
                unknowns=("No spacecraft context was supplied; no profile or analysis was selected.",),
            )
        profile = self._invoke(
            calls,
            "get_spacecraft_profile",
            lambda: self._data.get_spacecraft_knowledge(resolved_id),
            reference=resolved_id,
        )
        if profile is None:
            return self._unavailable(
                query,
                calls,
                f"Spacecraft '{resolved_id}' is not present in the configured knowledge registry.",
                unknowns=(f"No configured profile was found for {resolved_id}.",),
            )

        profile_facts = tuple(profile.get("facts", ()))
        channel_ids = tuple(profile.get("channel_ids", ()))
        subsystem_ids = tuple(profile.get("subsystem_ids", ()))
        channel_id, channel_error = self._extract_channel_reference(
            query, resolved_id, channel_ids, subsystem_ids
        )
        subsystem_id = self._find_subsystem(lowered, subsystem_ids)

        if channel_error == "unknown":
            assert channel_id is not None
            return self._unavailable(
                query,
                calls,
                f"Channel '{channel_id}' is not configured for {resolved_id}; no telemetry was retrieved.",
                unknowns=(f"The requested channel '{channel_id}' is absent from the configured profile for {resolved_id}.",),
            )
        if channel_error == "ambiguous":
            return self._clarification(
                query,
                calls,
                "Name one configured channel so ORBIT can retrieve the intended telemetry; no channel data was selected.",
                "More than one channel identifier was present in the query.",
            )

        requested_fact = self._requested_profile_fact(lowered)
        if requested_fact is not None:
            return self._profile_fact_answer(
                query, resolved_id, profile, profile_facts, requested_fact, calls
            )

        if any(word in lowered for word in ("component", "connected", "relationship", "document")) or (
            subsystem_id is not None and channel_id is None
        ):
            return self._knowledge_answer(
                query, resolved_id, profile, profile_facts, subsystem_id, calls
            )
        channel_or_telemetry_request = any(
            word in lowered for word in ("telemetry", "channel", "reading", "evidence")
        )
        if channel_id is not None or channel_or_telemetry_request:
            if channel_id is None and "channel" in lowered:
                return self._clarification(
                    query,
                    calls,
                    "Specify a configured channel ID; no telemetry was selected.",
                    "The query requests a channel but does not identify one.",
                )
            return self._telemetry_answer(
                query, resolved_id, profile, profile_facts, channel_id, calls
            )

        if any(term in lowered for term in _ANALYSIS_TERMS):
            return self._analysis_answer(query, resolved_id, profile, profile_facts, calls)
        return self._clarification(
            query,
            calls,
            "Please clarify whether you want spacecraft health/incident analysis, a channel telemetry summary, or a configured subsystem fact. No unrelated analysis was run.",
            "The requested information or analysis intent could not be determined from the query.",
        )

    def _invoke(
        self,
        calls: list[AssistantToolCall],
        name: str,
        operation: Callable[[], Any],
        reference: str | None = None,
    ) -> Any | None:
        try:
            result = operation()
        except ApiError as exc:
            calls.append(AssistantToolCall(name, "not_found" if exc.status_code == 404 else "error", reference))
            return None
        calls.append(AssistantToolCall(name, "ok", reference))
        return result

    def _find_spacecraft_in_query(self, query: str) -> str | None:
        upper = query.upper()
        for spacecraft_id in self._knowledge.spacecraft_ids:
            if re.search(rf"(?<![A-Z0-9_-]){re.escape(spacecraft_id.upper())}(?![A-Z0-9_-])", upper):
                return spacecraft_id
        labeled = re.search(
            r"\bspacecraft(?:\s+id)?\s*(?:is|=|:)?\s*([A-Z][A-Z0-9]*(?:-[A-Z0-9]+){1,4})\b",
            upper,
        )
        if labeled:
            return labeled.group(1)
        contextual = re.search(
            r"\b(?:on|for|about)\s+(?:spacecraft\s+)?([A-Z][A-Z0-9]*(?:-[A-Z0-9]+){1,4})\b",
            upper,
        )
        if contextual:
            return contextual.group(1)
        candidate = _IDENTIFIER_RE.search(upper)
        return candidate.group(0) if candidate else None

    @staticmethod
    def _extract_channel_reference(
        query: str,
        spacecraft_id: str,
        channel_ids: tuple[str, ...],
        subsystem_ids: tuple[str, ...],
    ) -> tuple[str | None, str | None]:
        upper = query.upper()

        def contains_identifier(identifier: str) -> bool:
            return bool(
                re.search(
                    rf"(?<![A-Z0-9_-]){re.escape(identifier.upper())}(?![A-Z0-9_-])",
                    upper,
                )
            )

        known_matches = [identifier for identifier in channel_ids if contains_identifier(identifier)]
        if len(known_matches) > 1:
            return None, "ambiguous"
        if known_matches:
            return known_matches[0], None

        channel_intent = any(
            term in query.casefold() for term in ("telemetry", "channel", "reading", "evidence")
        )
        if not channel_intent:
            return None, None

        excluded = {
            spacecraft_id.casefold(),
            *(identifier.casefold() for identifier in channel_ids),
            *(identifier.casefold() for identifier in subsystem_ids),
        }
        candidates = [
            match.group(0)
            for match in _IDENTIFIER_RE.finditer(query)
            if match.group(0).casefold() not in excluded
        ]
        labeled = _CHANNEL_LABEL_RE.search(query)
        if labeled:
            token = labeled.group(1)
            if token.casefold() not in {"on", "for", "about", "evidence", "telemetry"}:
                candidates.append(token)
        unique_candidates = tuple(dict.fromkeys(candidate.casefold() for candidate in candidates))
        if len(unique_candidates) == 1:
            return candidates[0], "unknown"
        if len(unique_candidates) > 1:
            return None, "ambiguous"
        return None, None

    @staticmethod
    def _requested_profile_fact(query: str) -> tuple[str, set[str]] | None:
        return next(
            ((label, fields) for label, pattern, fields in _PROFILE_FACT_REQUESTS if pattern.search(query)),
            None,
        )

    def _profile_fact_answer(
        self,
        query: str,
        spacecraft_id: str,
        profile: dict[str, Any],
        facts: tuple[dict[str, Any], ...],
        request: tuple[str, set[str]],
        calls: list[AssistantToolCall],
    ) -> AssistantResponse:
        label, field_names = request
        sources = tuple(profile.get("sources", ()))
        source_by_id = {source.get("source_id"): source for source in sources}
        matching_facts = tuple(
            fact for fact in facts if str(fact.get("field", "")).casefold() in field_names
        )
        if not matching_facts:
            return AssistantResponse(
                query=query,
                answer=f"The requested {label} is unavailable in the configured profile for {spacecraft_id}; this is missing information, not a negative finding.",
                provider="deterministic_rule_based",
                is_synthetic=bool(profile.get("is_synthetic", True)),
                observed_facts=(),
                retrieved_facts=(),
                model_outputs=(),
                hypotheses=(),
                unknowns=(f"No source-backed {label} fact is registered for {spacecraft_id}.",),
                recommendations=(f"Provide a source-backed {label} record before relying on this information.",),
                references=tuple(
                    {"type": "knowledge_source", "id": source["source_id"], "reference": source["reference"]}
                    for source in sources
                ),
                tool_calls=tuple(calls),
                disclaimer="An absent profile field is not evidence that the event or condition did not occur.",
            )

        retrieved = tuple(
            {
                **fact,
                "source_kind": source_by_id.get(fact.get("source_id"), {}).get("kind"),
                "source_reference": source_by_id.get(fact.get("source_id"), {}).get("reference"),
            }
            for fact in matching_facts
        )
        observations = tuple(
            f"Configured source records {fact['field']}={fact['value']} for {spacecraft_id}."
            for fact in retrieved
        )
        references = tuple(
            {"type": "knowledge_source", "id": source["source_id"], "reference": source["reference"]}
            for source in sources
            if any(fact.get("source_id") == source.get("source_id") for fact in retrieved)
        )
        return AssistantResponse(
            query=query,
            answer=" ".join(observations),
            provider="deterministic_rule_based",
            is_synthetic=bool(profile.get("is_synthetic", True)),
            observed_facts=observations,
            retrieved_facts=retrieved,
            model_outputs=(),
            hypotheses=(),
            unknowns=(),
            recommendations=(),
            references=references,
            tool_calls=tuple(calls),
            disclaimer="Fact is limited to the configured source and its stated provenance.",
        )

    @staticmethod
    def _clarification(
        query: str,
        calls: list[AssistantToolCall],
        answer: str,
        unknown: str,
    ) -> AssistantResponse:
        return AssistantResponse(
            query=query,
            answer=answer,
            provider="deterministic_rule_based",
            is_synthetic=True,
            observed_facts=(),
            retrieved_facts=(),
            model_outputs=(),
            hypotheses=(),
            unknowns=(unknown,),
            recommendations=(),
            references=(),
            tool_calls=tuple(calls),
            disclaimer="No unsupported telemetry, engineering facts, or incidents are inferred.",
        )

    @staticmethod
    def _find_subsystem(query: str, configured: tuple[str, ...]) -> str | None:
        for subsystem in configured:
            if re.search(rf"\b{re.escape(subsystem.casefold())}\b", query):
                return subsystem
            for alias in _SUBSYSTEM_ALIASES.get(subsystem, ()):
                if alias in query:
                    return subsystem
        return None

    def _fleet_answer(
        self, query: str, fleet: dict[str, Any], calls: list[AssistantToolCall]
    ) -> AssistantResponse:
        members = tuple(fleet.get("members", ()))
        observations = (
            f"The configured synthetic fleet contains {fleet.get('spacecraft_count', 0)} spacecraft.",
            f"Computed fleet health is {fleet.get('fleet_health', 'UNKNOWN')}.",
            f"Highest detector-interval count is on {fleet.get('highest_detection_burden_spacecraft') or 'not available'}.",
        )
        refs = tuple(
            {"type": "analysis_run", "id": member["run_id"], "spacecraft_id": member["spacecraft_id"]}
            for member in members
            if member.get("run_id")
        )
        return AssistantResponse(
            query=query,
            answer=" ".join(observations) + " Co-occurrence across spacecraft is descriptive; no cross-spacecraft causality is inferred.",
            provider="deterministic_rule_based",
            is_synthetic=True,
            observed_facts=observations,
            retrieved_facts=(),
            model_outputs=tuple(members),
            hypotheses=(),
            unknowns=("These configurations do not represent real spacecraft or synchronized mission telemetry.",),
            recommendations=("Compare subsystem and incident evidence within each spacecraft before drawing engineering conclusions.",),
            references=refs,
            tool_calls=tuple(calls),
            disclaimer="Synthetic decision support only; no spacecraft commands or operational actions are available.",
        )

    def _knowledge_answer(
        self,
        query: str,
        spacecraft_id: str,
        profile: dict[str, Any],
        facts: tuple[dict[str, Any], ...],
        subsystem_id: str | None,
        calls: list[AssistantToolCall],
    ) -> AssistantResponse:
        health = self._invoke(
            calls,
            "get_health_report",
            lambda: self._data.get_workspace_health(spacecraft_id),
            reference=spacecraft_id,
        )
        relevant = tuple(
            fact
            for fact in facts
            if subsystem_id is None
            or fact.get("entity_id") == subsystem_id
            or (
                fact.get("entity_type") == "channel"
                and fact.get("value") == subsystem_id
                and fact.get("field") == "subsystem"
            )
        )
        if any(word in query.casefold() for word in ("component", "connected", "relationship", "document")):
            searched = self._knowledge.search(query, limit=20)
            calls.append(AssistantToolCall("search_registered_knowledge", "ok", spacecraft_id))
            if not searched:
                unknowns = ("No component descriptions, subsystem relationships, or engineering documents are configured for this synthetic profile.",)
            else:
                unknowns = ("Only structured registered facts are available; no arbitrary document parsing is configured.",)
        else:
            unknowns = ("Component-level details and operating constraints are not present in this spacecraft configuration.",)

        subsystem_status = None
        if subsystem_id is not None and health:
            subsystem_status = health.get("health", {}).get("subsystems", {}).get(subsystem_id, {}).get("status")
        retrieved = tuple(
            {**fact, "source_kind": source.get("kind"), "source_reference": source.get("reference")}
            for fact in relevant
            for source in profile.get("sources", ())
            if source.get("source_id") == fact.get("source_id")
        )
        facts_text = [
            f"{item['entity_id']} {item['field']}={item['value']}"
            for item in retrieved
            if item.get("entity_type") in ("channel", "subsystem")
        ]
        if subsystem_id is None:
            answer = f"Retrieved {len(retrieved)} structured facts for {spacecraft_id}. "
        else:
            answer = f"Configured subsystem {subsystem_id} on {spacecraft_id} has health status {subsystem_status or 'UNKNOWN'}. "
        answer += "; ".join(facts_text[:8]) if facts_text else "No matching configured engineering facts were found."
        if unknowns:
            answer += " " + unknowns[0]
        references = tuple(
            {"type": "knowledge_source", "id": source["source_id"], "reference": source["reference"]}
            for source in profile.get("sources", ())
        )
        if health and health.get("spacecraft_id"):
            references += ({"type": "spacecraft_health", "id": health["spacecraft_id"]},)
        observations = (f"Spacecraft profile {spacecraft_id} is synthetic.",)
        model_outputs = (
            {"subsystem": subsystem_id, "health_status": subsystem_status},
        ) if subsystem_id else ()
        return AssistantResponse(
            query=query,
            answer=answer,
            provider="deterministic_rule_based",
            is_synthetic=True,
            observed_facts=observations,
            retrieved_facts=retrieved,
            model_outputs=model_outputs,
            hypotheses=(),
            unknowns=unknowns,
            recommendations=("Request or ingest a source-backed component/constraint definition before making a component-level assessment.",),
            references=references,
            tool_calls=tuple(calls),
            disclaimer="Facts are limited to the cited synthetic configuration; absent data is not inferred.",
        )

    def _telemetry_answer(
        self,
        query: str,
        spacecraft_id: str,
        profile: dict[str, Any],
        profile_facts: tuple[dict[str, Any], ...],
        channel_id: str | None,
        calls: list[AssistantToolCall],
    ) -> AssistantResponse:
        analysis = self._invoke(
            calls,
            "investigate_anomaly",
            lambda: self._data.get_workspace_analysis(spacecraft_id),
            reference=spacecraft_id,
        )
        if analysis is None:
            return self._unavailable(query, calls, "Telemetry analysis is unavailable.")
        selected_channels = (channel_id,) if channel_id else tuple(profile.get("channel_ids", ()))
        summaries: list[dict[str, Any]] = []
        for selected in selected_channels:
            payload = self._invoke(
                calls,
                "get_telemetry_summary",
                lambda selected=selected: self._data.get_workspace_telemetry(spacecraft_id, selected),
                reference=f"{spacecraft_id}/{selected}",
            )
            if payload is None:
                continue
            channel = payload["telemetry"]
            values = [float(value) for value in channel.get("original", ())]
            channel_facts = {
                fact["field"]: fact["value"]
                for fact in profile_facts
                if fact.get("entity_type") == "channel" and fact.get("entity_id") == selected
            }
            summaries.append(
                {
                    "channel_id": selected,
                    "unit": channel_facts.get("unit"),
                    "sample_count": len(values),
                    "minimum": min(values) if values else None,
                    "maximum": max(values) if values else None,
                    "mean": statistics.mean(values) if values else None,
                    "detected_intervals": channel.get("anomaly_intervals", ()),
                    "run_id": analysis["run_id"],
                    "is_synthetic": True,
                }
            )
        facts = tuple(
            f"{item['channel_id']}: n={item['sample_count']} {item['unit'] or 'unit unspecified'}, min={item['minimum']}, max={item['maximum']}, mean={item['mean']}"
            for item in summaries
        )
        answer = "Retrieved synthetic telemetry summaries. " + (" ".join(facts) if facts else "No telemetry values were available.")
        return AssistantResponse(
            query=query,
            answer=answer,
            provider="deterministic_rule_based",
            is_synthetic=True,
            observed_facts=facts,
            retrieved_facts=(),
            model_outputs=tuple(
                {"channel_id": item["channel_id"], "detected_intervals": item["detected_intervals"]}
                for item in summaries
            ),
            hypotheses=(),
            unknowns=("Summary statistics do not establish subsystem failure or physical cause.",),
            recommendations=("Inspect the cited channel time series and detector intervals before interpreting deviations.",),
            references=tuple(
                {"type": "analysis_run", "id": analysis["run_id"], "spacecraft_id": spacecraft_id}
                for _ in (0,)
            ) + tuple(
                {"type": "telemetry_channel", "id": item["channel_id"], "run_id": analysis["run_id"]}
                for item in summaries
            ),
            tool_calls=tuple(calls),
            disclaimer="Telemetry summaries and detections are synthetic; an anomaly is not a confirmed failure.",
        )

    def _analysis_answer(
        self,
        query: str,
        spacecraft_id: str,
        profile: dict[str, Any],
        profile_facts: tuple[dict[str, Any], ...],
        calls: list[AssistantToolCall],
    ) -> AssistantResponse:
        analysis = self._invoke(
            calls,
            "investigate_anomaly",
            lambda: self._data.get_workspace_analysis(spacecraft_id),
            reference=spacecraft_id,
        )
        if analysis is None:
            return self._unavailable(query, calls, "Spacecraft analysis is unavailable.")
        health = analysis["subsystem_health"]
        incidents = analysis["incidents"]
        reasoning = analysis["reasoning"]
        observations = (
            f"Synthetic analysis run {analysis['run_id']} reports overall subsystem health {health['overall_status']}.",
            f"The detector emitted {analysis['detection_summary']['detection_count']} anomaly intervals across {analysis['telemetry_metadata']['channel_count']} channels.",
            f"The incident engine grouped these into {len(incidents)} candidate incidents.",
        )
        hypotheses = tuple(
            explanation["summary"]
            for explanation in reasoning.get("incident_explanations", ())
        )
        unknowns = tuple(
            note
            for explanation in reasoning.get("incident_explanations", ())
            for note in explanation.get("uncertainty_notes", ())
        ) or ("No incident explanation is available for this run.",)
        recommendations = tuple(
            recommendation
            for explanation in reasoning.get("incident_explanations", ())
            for recommendation in explanation.get("recommended_investigations", ())
        )
        references = [{"type": "analysis_run", "id": analysis["run_id"], "spacecraft_id": spacecraft_id}]
        references.extend(
            {"type": "incident", "id": incident["incident_id"], "spacecraft_id": spacecraft_id}
            for incident in incidents
        )
        references.extend(
            {
                "type": "telemetry_channel",
                "id": detection["channel_id"],
                "run_id": analysis["run_id"],
            }
            for detection in analysis["detection_summary"]["detections"]
        )
        answer = " ".join(observations)
        if hypotheses:
            answer += " Rule-based explanation hypotheses: " + " ".join(hypotheses)
        else:
            answer += " No incident-level explanation was produced."
        return AssistantResponse(
            query=query,
            answer=answer,
            provider="deterministic_rule_based",
            is_synthetic=True,
            observed_facts=observations,
            retrieved_facts=(),
            model_outputs=(
                {"detector_method": analysis["detection_summary"]["method"], "detections": analysis["detection_summary"]["detections"]},
                {"health": health},
            ),
            hypotheses=hypotheses,
            unknowns=unknowns,
            recommendations=recommendations,
            references=tuple(references),
            tool_calls=tuple(calls),
            disclaimer="Synthetic decision support. Detection and correlation do not prove physical causality or failure; no commands are issued.",
        )

    @staticmethod
    def _unavailable(
        query: str,
        calls: list[AssistantToolCall],
        answer: str,
        unknowns: tuple[str, ...] = (),
    ) -> AssistantResponse:
        return AssistantResponse(
            query=query,
            answer=answer,
            provider="deterministic_rule_based",
            is_synthetic=True,
            observed_facts=(),
            retrieved_facts=(),
            model_outputs=(),
            hypotheses=(),
            unknowns=unknowns or ("Required source data is not available.",),
            recommendations=(),
            references=(),
            tool_calls=tuple(calls),
            disclaimer="No unsupported telemetry, engineering facts, or incidents are inferred.",
        )
