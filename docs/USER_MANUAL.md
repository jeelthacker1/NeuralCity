# User manual

1. Create the first account using the launch token. Later, administrators can create analyst, operator and viewer accounts in Administration.
2. City overview shows the latest seeded observations, trends and network. The synthetic badge is intentional.
3. Search by intersection name or ID; filter by district. Select an intersection on the map or dropdown.
4. Save view persists page, sensor, district and search. Restore it from Saved views.
5. Live traffic's Advance synthetic stream button creates another hour of observations. Polling refreshes stored data; it is not a connected real sensor feed.
6. Traffic prediction shows three horizons and contribution explanations. Before a model is promoted it uses persistence.
7. In Training center, train a traffic or PM2.5 candidate. Inspect test metrics versus the baseline. An administrator may approve/promote; selecting an archived model rolls back.
8. Scenarios runs fixed/adaptive queue comparisons with a repeatable seed. Change demand, closure, weather or emergency flags, then rerun.
9. Digital twin supports perspective/top-down mode, orbit and zoom. Vehicles are illustrative animation, not recovered video tracks. Use the intersection selector for keyboard access.
10. Cameras registers synthetic source metadata. Uploaded videos return aggregate motion statistics. Pause affects registry state; there is no continuous ingestion worker attached to these registrations.
11. Incidents and Infrastructure share an inspection register. Add an observation, severity and selected location, then resolve after review.
12. Reports downloads CSV, JSON or PDF. History provides observation tables.
13. Administration sets own alert preferences and manages users. The bell evaluates congestion thresholds; no email/SMS is sent.
14. Audit logs lists recorded server actions. System health confirms the local store and registry; optional services are not falsely marked connected.

Charts have accessible labels and corresponding data available from Historical analytics/reports. Keyboard focus is visible. The map is supplemented by a native intersection selector. Layout adapts to narrow screens via the navigation menu.

## Demonstration recording

Start a fresh database, create an account, show the synthetic badge, inspect one intersection, train and promote a candidate, run a scenario comparison, report/resolve an incident and download a CSV. Record with your OS recorder. Do not capture setup tokens or passwords. Screenshot examples are in docs/screenshots.
