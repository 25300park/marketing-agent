# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


class ExecutiveIntelligenceStore:
    def __init__(self):
        self._metric_definitions = {}
        self._observations = {}
        self._evidence_links = {}
        self._snapshots = {}
        self._readiness = {}
        self._ready = True

    def is_ready(self):
        return self._ready

    # ---------------------------------------------------------
    # Metric Definitions
    # ---------------------------------------------------------

    def save_metric_definition(self, definition):
        metric_id = definition["metric_id"]
        self._metric_definitions[metric_id] = deepcopy(definition)
        return deepcopy(self._metric_definitions[metric_id])

    def get_metric_definition(self, metric_id):
        definition = self._metric_definitions.get(str(metric_id))
        return deepcopy(definition) if definition is not None else None

    def list_metric_definitions(self):
        return [
            deepcopy(value)
            for value in self._metric_definitions.values()
        ]

    # ---------------------------------------------------------
    # Observations
    # ---------------------------------------------------------

    def save_observation(self, observation):
        observation_id = observation["observation_id"]
        self._observations[observation_id] = deepcopy(observation)
        return deepcopy(self._observations[observation_id])

    def get_observation(self, observation_id):
        observation = self._observations.get(str(observation_id))
        return deepcopy(observation) if observation is not None else None

    def list_observations(self, metric_id=None):
        values = list(self._observations.values())

        if metric_id is not None:
            values = [
                value
                for value in values
                if value.get("metric_id") == metric_id
            ]

        return [deepcopy(value) for value in values]

    # ---------------------------------------------------------
    # Evidence
    # ---------------------------------------------------------

    def save_evidence_link(self, evidence):
        evidence_id = evidence["evidence_id"]
        self._evidence_links[evidence_id] = deepcopy(evidence)
        return deepcopy(self._evidence_links[evidence_id])

    def get_evidence_link(self, evidence_id):
        evidence = self._evidence_links.get(str(evidence_id))
        return deepcopy(evidence) if evidence is not None else None

    # ---------------------------------------------------------
    # KPI Snapshots
    # ---------------------------------------------------------

    def save_snapshot(self, snapshot):
        snapshot_id = snapshot["snapshot_id"]
        self._snapshots[snapshot_id] = deepcopy(snapshot)
        return deepcopy(self._snapshots[snapshot_id])

    def get_snapshot(self, snapshot_id):
        snapshot = self._snapshots.get(str(snapshot_id))
        return deepcopy(snapshot) if snapshot is not None else None

    # ---------------------------------------------------------
    # Readiness
    # ---------------------------------------------------------

    def save_readiness(self, key, readiness):
        self._readiness[str(key)] = deepcopy(readiness)
        return deepcopy(self._readiness[str(key)])

    def get_readiness(self, key):
        readiness = self._readiness.get(str(key))
        return deepcopy(readiness) if readiness is not None else None
